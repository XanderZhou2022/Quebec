"""Refresh the website data from the original workbook. Requires openpyxl."""
import json
from pathlib import Path

import openpyxl
from website_copy import prepare_website_data

ROOT = Path(__file__).resolve().parents[1]
workbook = openpyxl.load_workbook(ROOT / "Quebec_CSC_Law_2027.xlsx", data_only=True)


def records(sheet, keys):
    return [dict(zip(keys, ["" if v is None else v for v in row]))
            for row in list(workbook[sheet].values)[4:] if row[0] is not None]


professors = records("导师总名单", ["id", "priority", "university", "name", "position", "field", "match", "language", "email", "url", "work1", "work2", "students", "china", "csc", "schoolEvidence", "proposal", "source", "path"])
for person in professors:
    person["rank"] = next((rank for rank in ["Assistant Professor", "Associate Professor", "Full Professor"] if person["position"].startswith(rank)), "Professor（职级未明）")
    person["directions"] = [part.strip() for part in person["field"].split("/")]

data = {
    "updated": "2026-11-28",
    "professors": professors,
    "universities": records("学校与CSC证据", ["name", "city", "path", "evidence", "evidenceUrl", "url", "contact", "source", "note"]),
    "steps": records("申请攻略", ["id", "time", "title", "detail", "basis", "url", "note"]),
    "tracking": records("套磁进度", ["id", "priority", "name", "university", "email", "status", "sent", "followup", "reply", "cscReply", "notes"]),
    "notes": records("使用说明", ["label", "value", "detail"]),
}
data = prepare_website_data(data)
(ROOT / "data.js").write_text("window.QUEBEC_DATA = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")
print(f"Imported {len(professors)} professors, {len(data['universities'])} universities, {len(data['steps'])} application steps.")
