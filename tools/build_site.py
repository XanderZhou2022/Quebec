"""Validate and stage the static website for the gh-pages branch."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_FILES = ["index.html", "styles.css", "app.js", "data.js", "Quebec_CSC_Law_2027.xlsx"]


class LocalReferences(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("src", "href") and value:
                url = urlsplit(value)
                if not url.scheme and not url.netloc and url.path:
                    self.paths.append(unquote(url.path))


def build(destination):
    destination = destination.resolve()
    if destination == ROOT or ROOT.is_relative_to(destination):
        raise ValueError("Choose a separate output directory.")
    parser = LocalReferences()
    parser.feed((ROOT / "index.html").read_text())
    for relative in PUBLIC_FILES + parser.paths:
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(f"Missing website asset: {relative}")
    data = json.loads((ROOT / "data.js").read_text().removeprefix("window.QUEBEC_DATA = ").rstrip(";\n"))
    ids = [person["id"] for person in data["professors"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Professor IDs must be unique.")
    schools = {school["name"] for school in data["universities"]}
    for person in data["professors"]:
        if person["university"] not in schools:
            raise ValueError(f"Unknown university: {person['university']}")
        for evidence in person["cscEvidence"]:
            if not evidence.get("source", "").startswith("https://") or not evidence.get("quote"):
                raise ValueError(f"CSC evidence needs a source and quotation: {person['name']}")
    for name in ["mcgill", "montreal", "laval", "sherbrooke", "uqam"]:
        if not (ROOT / "assets/schools" / f"{name}.webp").is_file():
            raise FileNotFoundError(f"Missing school logo: {name}")
    destination.mkdir(parents=True, exist_ok=True)
    for name in PUBLIC_FILES:
        shutil.copy2(ROOT / name, destination / name)
    shutil.copytree(ROOT / "assets", destination / "assets", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
    (destination / ".nojekyll").write_text("")
    print(f"Staged {len(ids)} professors and {len(schools)} universities in {destination}")


if __name__ == "__main__":
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--destination", type=Path, default=ROOT / "_site")
    build(arguments.parse_args().destination)

