"""Concise website copy, applied on every workbook import."""

import re
import json
from pathlib import Path

TEXT_REPLACEMENTS = {
    "导师本人 CSC / 3C 接收记录待确认。": "",
    "Professor（职级未明）": "Professor",
    "；具体导师确认": "",
    "见晋升公告（证据页）。": "2026-06 晋升 Associate Professor。",
    "（官网明确）": "",
    "已查官网未见具体在读/毕业生名单；不等于未指导。": "",
    "未查到可核实导师级 CSC / 3C 记录": "",
    "未见中国学生或 CSC 的导师级证据。": "",
    "未见导师级 CSC。": "",
    "未见导师级 CSC；": "",
    "无已确认导师级 CSC；": "",
    "无导师级 CSC 记录；": "",
    "；资助来源未披露": "",
    "；个体资助未披露": "",
    "；未披露 CSC": "",
    "；导师级 CSC 未核实": "",
    "，非 CSC 学生案例": "",
    "；无已确认 CSC": "",
    "有明确指导兴趣，但行政工作可能影响时间；不推断接收率。": "官网表达了指导研究生的兴趣。",
    "，非 CSC 证明": "",
    "；非 CSC 证明": "",
    "；导师个人资助未知": "",
    "；非 3C": "",
    "；非个人证明": "",
    "；未核实 3C 个案": "",
    "（官网列名，状态以官网为准）": "",
    "；未列可核实 CSC 学生": "",
    "；无可核实 CSC 名单": "",
    "；未核实学生 CSC": "",
    "（未核实近期论文题名）": "",
    "；未核实最新论文": "",
    "（不是论文；近期论文题名待核实）": "",
    "；最新论文未核实": "",
    "；研究指导安排须确认": "",
    "（非论文；近期论文待核实）": "",
    "；未核实近期论文题名": "",
    "近期论文题名尚未可靠核实；以官网研究主题为准。": "",
    "（不是导师论文）": "",
    "（代表作，非最新）": "（代表作）",
    "（在研资助项目；近期论文待补）": "（在研资助项目）",
    "（非论文）": "",
    "（非论文，历史证据）": "",
    "（代表作；最新待补）": "（代表作）",
    "（研究动态，非论文）": "（研究动态）",
    "（代表作；较新论文待补）": "（代表作）",
    "官网有进一步著作清单；需针对拟选题核实近期论文。": "官网提供完整著作清单。",
    "（审稿中，非已发表）": "（审稿中）",
    "（代表作；最新论文待补）": "（代表作）",
    "；最新论文题名待核": "",
    "；法学院普通 visiting student 不适用，先确认 GRT 获准": "；向法学院申请 GRT 访问身份及邀请函",
    "，但不专注实体商法": "",
}

UNIVERSITY_COPY = {
    "McGill University": {
        "path": "通过 GRT（Graduate Research Trainee）路径安排研究访问，向法学院咨询申请资格与邀请函。",
        "note": "适合优先使用英文开展研究；联系法学院安排 GRT 访问。",
    },
    "Université de Montréal": {
        "source": "https://esp.umontreal.ca/fileadmin/esp/documents/International/CSC_Documents_requis_FR_Avril2026_VF.pdf",
        "contact": "法学院研究生项目办公室",
        "note": "通过法学院研究生项目办公室咨询 Visiting Student Researchers 的注册与接收手续。",
    },
    "Université Laval": {
        "note": "按计划起止日期计算访问天数，向国际事务办公室咨询研究实习与移民手续。",
    },
    "Université de Sherbrooke": {
        "note": "独立研究实习可先联系教授，商议研究计划与访问时间。",
    },
    "UQAM": {
        "contact": "dechamplain.olivier@uqam.ca",
    },
}

STEP_COPY = {
    "01": {
        "detail": "全日制在读硕士可申请，法学属优先领域。准备学籍、年龄、导师同意及院内推荐等资格材料，并向北师大法学院咨询校内提交时间。CSC 网报截止：2027-03-01 14:00（北京时间）。",
        "basis": "北师大本轮项目通知",
        "note": "校内咨询：北师大法学院 / 教务部研究生院。CSC：md4@csc.edu.cn / 010-66093916。",
    },
    "02": {
        "detail": "研修期 4 个月，资助 CAD 3,000/月，包含签证费及一次往返机票。项目各类别合计全国约 15 人。查阅当年度 CSC 项目指南与材料要求。",
    },
    "03": {
        "detail": "PBEEE 2027–28 的 3C 类别面向 Québec–China 短期研究，由 CSC 预选。向 CSC / FRQ 咨询 3C 提名流程与后续材料提交时间。",
        "note": "在 FRQ 项目规则中查阅中国专项 3C 的申请流程。",
    },
    "04": {
        "note": "先读导师至少一项相关成果，围绕具体研究问题撰写邮件，并介绍在读硕士身份和外部奖学金申请计划。",
    },
    "05": {
        "basis": "套磁建议与官方访学流程",
        "note": "说明奖学金正在申请中，并询问英文指导与接收安排。",
    },
    "06": {
        "basis": "邮件跟进建议",
        "note": "留存邮件记录，收到积极回复后明确主导师，并推进邀请函与研究计划。",
    },
    "07": {
        "detail": "正式邀请函写明访问身份、研究主题、起止日期、指导安排、资金来源及学费情况。按当年度 CSC 材料要求准备外文研修计划，并安排中外导师签署。",
        "basis": "CSC 官方材料说明",
        "note": "使用校方邀请函模板，按北师大材料清单整理申请文件。",
    },
    "08": {
        "note": "联系学校办理统一推荐与提交手续。",
    },
    "09": {
        "detail": "CSC 预选后向 FRQ 提名。关注 FRQ 系统通知，完成后续材料提交与评审流程。",
        "note": "收到提名通知后，按 FRQ 系统安排准备后续材料。",
    },
    "10": {
        "detail": "与外方国际事务办公室按实际访问日期办理护照、签证 / 许可及保险，并咨询研究员短期工作许可豁免的适用条件。",
        "note": "可与导师商议 2027 年秋季访问，确定双方院校与奖学金批准的起止日期。",
    },
    "11": {
        "detail": "查阅人大、山东大学等同年度项目公告，整理申请材料与资助安排。",
    },
    "12": {
        "time": "资料整理",
        "title": "建立申请资料清单",
        "detail": "按资格条件、导师联系方式、邀请函、研修计划和提交节点整理资料，集中保存官网链接与邮件回复。",
        "note": "为每位意向导师记录研究匹配点、联系进度和下一步任务。",
    },
}


def prepare_website_data(data):
    registry = json.loads((Path(__file__).resolve().parents[1] / "research/csc_verified_evidence.json").read_text())
    for person in data["professors"]:
        for key, value in person.items():
            if isinstance(value, str):
                for original, replacement in TEXT_REPLACEMENTS.items():
                    value = value.replace(original, replacement)
                person[key] = value
        # Filters and highlights use reviewed source records, never keyword matches.
        reviewed = registry["professors"].get(str(person["id"]), {})
        old_url = person["url"]
        if reviewed.get("profileUrl"):
            person["url"] = reviewed["profileUrl"]
            if person["source"] == old_url:
                person["source"] = person["url"]
        personal = reviewed.get("evidence", [])
        school = registry["universities"][person["university"]]
        institutional = school["evidence"]
        person["cscEvidence"] = personal + institutional
        person["schoolCscMentioned"] = bool(institutional)
        person["cscMentioned"] = bool(personal)
        person["cscExperience"] = any(item["kind"] == "mentor_experience" for item in personal)
        person["csc"] = "；".join(item["text"] for item in personal)
        person["schoolEvidence"] = "；".join(item["text"] for item in institutional) if institutional else school["summary"]
        if re.search(r"^(校级|学校).*CSC", person["china"], re.I):
            person["china"] = ""
    for school in data["universities"]:
        school.update(UNIVERSITY_COPY.get(school["name"], {}))
        reviewed = registry["universities"][school["name"]]
        school["evidence"] = reviewed["summary"]
        school["cscEvidence"] = reviewed["evidence"]
        if reviewed["evidence"]:
            school["evidenceUrl"] = reviewed["evidence"][0]["source"]
    for step in data["steps"]:
        step.update(STEP_COPY.get(step["id"], {}))
    # Workbook usage notes guide the source document, rather than the website.
    data.pop("notes", None)
    return data
