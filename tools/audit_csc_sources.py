"""Fetch every listed official profile, linked CV, and institutional CSC source."""
import concurrent.futures
import hashlib
import io
import json
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata
from urllib.parse import urljoin, urlparse

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path(tempfile.gettempdir()) / "quebec-csc-audit-20261128"
CACHE.mkdir(exist_ok=True)
DATA = json.loads((ROOT / "data.js").read_text().removeprefix("window.QUEBEC_DATA = ").rstrip(";\n"))
PATTERN = re.compile(r"\bCSC\b|\b3C\b|China Scholarship|Chinese Scholarship|Québec[–— -]+Chin[ae]|Conseil.{0,55}(?:bourses|chinois)|国家留学基金|中国国家留学", re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.links = [], []
        self.skip = 0
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style", "noscript"):
            self.skip += 1
        if tag == "a":
            self.anchor = [attrs.get("href", ""), []]

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self.skip = max(0, self.skip - 1)
        if tag == "a" and self.anchor:
            self.links.append({"href": self.anchor[0], "text": " ".join(self.anchor[1])})
            self.anchor = None

    def handle_data(self, value):
        if not self.skip:
            self.parts.append(value)
            if self.anchor:
                self.anchor[1].append(value)


def normalized(text):
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode().lower()).strip()


def fetch(url):
    key = hashlib.sha256(url.encode()).hexdigest()[:20]
    path = CACHE / (key + ".body")
    metadata_path = CACHE / (key + ".json")
    if metadata_path.exists():
        result = json.loads(metadata_path.read_text())
        text = Path(result["text_path"]).read_text()
        result["hits"] = [{"term": match.group(), "context": text[max(0, match.start()-220):match.end()+300]} for match in PATTERN.finditer(text)]
        return result
    command = ["curl", "--location", "--fail", "--silent", "--show-error", "--max-time", "25", "--connect-timeout", "10", "--output", str(path), "--write-out", "%{json}", url]
    response = subprocess.run(command, capture_output=True, text=True)
    try:
        metadata = json.loads(response.stdout)
    except json.JSONDecodeError:
        metadata = {}
    result = {"url": url, "effective_url": metadata.get("url_effective", url), "status": metadata.get("http_code", 0), "error": response.stderr.strip() if response.returncode else "", "text_path": str(CACHE / (key + ".txt")), "links": [], "hits": []}
    text = ""
    if not response.returncode:
        body = path.read_bytes()
        if body.startswith(b"%PDF"):
            try:
                text = " ".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(body)).pages)
            except Exception as error:
                result["error"] = str(error)
        else:
            parser = Page()
            parser.feed(body.decode("utf-8", errors="replace"))
            text = " ".join(parser.parts)
            result["links"] = [{"url": urljoin(result["effective_url"], link["href"]), "text": link["text"]} for link in parser.links if link["href"]]
    text = re.sub(r"\s+", " ", text).strip()
    Path(result["text_path"]).write_text(text)
    result["characters"] = len(text)
    result["hits"] = [{"term": match.group(), "context": text[max(0, match.start()-220):match.end()+300]} for match in PATTERN.finditer(text)]
    metadata_path.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def profile(person):
    sources = [person["url"]]
    extra = person["source"]
    if extra != person["url"] and any(host in urlparse(extra).hostname for host in ["mcgill.ca", "umontreal.ca", "ulaval.ca", "usherbrooke.ca", "uqam.ca"]):
        sources.append(extra)
    pages = [fetch(url) for url in sources]
    cv_links = []
    for page in pages[:1]:
        for link in page["links"]:
            if re.search(r"curriculum|\bvitae\b|\bCV\b|\bC\.V\.", link["text"], re.I) and ".pdf" in link["url"].lower():
                cv_links.append(link["url"])
    for url in dict.fromkeys(cv_links):
        if len(pages) >= len(sources) + 2:
            break
        pages.append(fetch(url))
    name = normalized(person["name"])
    for page in pages:
        page["name_present"] = name in normalized(Path(page["text_path"]).read_text())
    result = {"id": person["id"], "name": person["name"], "university": person["university"], "pages": pages}
    print(f"{person['id']:02d} {person['name']}: {len(pages)} pages, {sum(len(page['hits']) for page in pages)} hits", flush=True)
    return result


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        professors = list(pool.map(profile, DATA["professors"]))
    schools = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        for school, page in zip(DATA["universities"], pool.map(fetch, [school["evidenceUrl"] for school in DATA["universities"]])):
            schools.append({"name": school["name"], "page": page})
    # Keep the portable audit focused on URLs, retrieval results, and exact hits.
    # Navigation inventories and temporary cache paths stay in the local cache.
    for professor in professors:
        professor["pages"] = [{key: value for key, value in page.items() if key not in ("links", "text_path")} for page in professor["pages"]]
    for school in schools:
        school["page"] = {key: value for key, value in school["page"].items() if key not in ("links", "text_path")}
    output = {"checked": "2026-11-28", "scope": "All 64 listed official profiles, distinct official supplementary sources, linked PDF CVs (up to two per profile), and five institutional CSC/research-internship sources.", "professors": professors, "universities": schools}
    destination = ROOT / "research/csc_audit_2026-11-28.json"
    destination.write_text(json.dumps(output, ensure_ascii=False, indent=2))
    print(f"Saved {destination}", flush=True)
