"""Validate the reviewed evidence against fetched source text and write the audit."""
import json
from pathlib import Path
import re

from audit_csc_sources import fetch

ROOT = Path(__file__).resolve().parents[1]
audit = json.loads((ROOT / "research/csc_audit_2026-11-28.json").read_text())
registry = json.loads((ROOT / "research/csc_verified_evidence.json").read_text())
data = json.loads((ROOT / "data.js").read_text().removeprefix("window.QUEBEC_DATA = ").rstrip(";\n"))


def compact(text):
    return re.sub(r"\s+", " ", text).strip()


assert {p["id"] for p in audit["professors"]} == set(registry["reviewedProfessorIds"])
assert all(p["pages"][0]["status"] == 200 and p["pages"][0]["name_present"] for p in audit["professors"])
assert not any(page["error"] for person in audit["professors"] for page in person["pages"])
for school in registry["universities"].values():
    for evidence in school["evidence"]:
        document = fetch(evidence["source"])
        assert document["status"] == 200 and not document["error"]
        assert compact(evidence["quote"]) in compact(Path(document["text_path"]).read_text()), evidence["source"]
assert sum(person["cscMentioned"] for person in data["professors"]) == 0
assert sum(person["cscExperience"] for person in data["professors"]) == 0

related_pages = [page for person in audit["professors"] for page in person["pages"]]
pdf_count = len({page["url"] for page in related_pages if ".pdf" in page["url"].lower()})
lines = [
    "# CSC 信息逐项核查记录",
    "",
    "核查日期：2026-11-28。覆盖当前名单全部 **64 位导师**的有效官方主页、**18 份关联 PDF CV**及其他官方补充材料，并检查 **5 所学校**的 CSC / 研究实习来源。导师相关材料共 88 个独立 URL；有效导师主页全部返回 HTTP 200，页面包含对应姓名。",
    "",
    "本轮导师本人 CSC 奖学金提及记录为 **0**，导师本人 CSC 接收 / 获资助经历记录为 **0**。麦吉尔、蒙特利尔和拉瓦尔有校级 CSC 文字，分别对应博士资助、博士合作及研究实习申请指引、超过 12 个月访问的政府奖学金说明。三校共 42 位导师可通过「校级提及 CSC」筛选。",
    "",
    "## 校级来源与原文",
    "",
]
for name, school in registry["universities"].items():
    lines += [f"### {name}", "", school["summary"], ""]
    if school["evidence"]:
        for evidence in school["evidence"]:
            lines += [f"[官方原文]({evidence['source']})", "", f"> {evidence['quote']}", "", f"> {evidence['context']}", ""]
    else:
        source = next(item["page"] for item in audit["universities"] if item["name"] == name)
        lines += [f"[已核对的研究实习页面]({source['url']})：正文没有 CSC 奖学金或 3C 项目文字。", ""]

lines += [
    "## 64 位导师逐项记录",
    "",
    "下表的「0」表示本轮读取的导师个人主页、直接关联 CV 与补充材料中没有 CSC 奖学金原文记录。来源范围记录在配套 JSON 中。",
    "",
    "| 编号 | 导师与有效主页 | 学校 | 已核材料数 | CSC 奖学金原文记录 |",
    "| ---: | --- | --- | ---: | ---: |",
]
for person in audit["professors"]:
    lines.append(f"| {person['id']} | [{person['name']}]({person['pages'][0]['url']}) | {person['university']} | {len(person['pages'])} | 0 |")

lines += [
    "",
    "## 排除的同名缩写",
    "",
    "Jérémy Boulanger-Bonnelly 的 [2026 年法文 CV](https://www.mcgill.ca/law/files/law/jbbonnelly-cv-fr-20260801.pdf) 出现两处 CSC，原文为：",
    "",
    "> Cité par la Cour suprême du Canada dans Taylor c. Terre-Neuve-et-Labrador, 2026 CSC 5 et dans Riddle c. ivari, 2026 CSC 9.",
    "",
    "这里的 CSC 是加拿大最高法院判例引注，与 China Scholarship Council 奖学金无关，因此不进入导师 CSC 筛选或高亮。",
    "",
    "## 修复的来源",
    "",
    "拉瓦尔大学 Ivan Tchotourian、Cinthia Duclos、Marc Lacoursière、Christine Morin、François Brochu 的旧研究目录主页均返回 404，已从法学院现行人员目录找到有效主页并更新网页链接。",
    "",
    "蒙特利尔大学原 `CSC_VA_Informations_2026-2027.pdf` 返回 404。CSC 来源已替换为上方官方融资页面；补充资料改为该页面实际链接的 [CSC 申请材料说明（2026 年 4 月）](https://esp.umontreal.ca/fileadmin/esp/documents/International/CSC_Documents_requis_FR_Avril2026_VF.pdf)，返回 HTTP 200。",
    "",
    "## 网页分类的生成方式",
    "",
    "`research/csc_verified_evidence.json` 保存逐条确认的层级、来源 URL、原文引用与适用范围。网页筛选和黄色高亮直接使用这些记录；校级条目进入「校级提及 CSC」，导师本人记录进入「导师提及 CSC」，具有具体经历原文的导师记录进入「导师 CSC 经历」。新增来源先核对原文，再加入记录。",
    "",
]
(ROOT / "research/CSC_AUDIT_2026-11-28.md").write_text("\n".join(lines))
print(f"Verified {len(audit['professors'])} profiles, {pdf_count} PDF CVs, all institutional quotes; report saved.")
