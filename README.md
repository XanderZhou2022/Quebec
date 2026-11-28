# Québec · CSC 法学研修指南

[在线访问](https://xanderzhou2022.github.io/Quebec/) · [GitHub 仓库](https://github.com/XanderZhou2022/Quebec)

以 `Quebec_CSC_Law_2027.xlsx` 为内容来源的独立静态网页。配色与字体沿用 XanderZhou2022 网站：米白 `#fbfdf8`、深蓝 `#184e77`、浅绿 `#d9ed92`、青绿 `#34a0a4`，英文使用 Outfit，标题使用 Palatino / 中文宋体回退。

2026-11-28 补充检索后共 **64 位导师、5 所高校**，本轮新增 **37 位**（编号 28–64），覆盖合同、债法、侵权、物权、信托、继承、保险、企业法、数字交易与商事仲裁。Excel 总名单和套磁进度表已同步扩展。新增人选、筛选依据和任职状态说明见 [本轮检索说明](research/SEARCH_NOTES_2026-11-28.md)；逐人结构化来源见 `research/professors_added_2026-11-28.json`。

## 预览

可直接双击 `index.html`。推荐在当前目录启动静态服务：

```sh
python3 -m http.server 4173 --bind 127.0.0.1
```

访问 http://127.0.0.1:4173 。不需要 npm 安装或构建步骤。

## 功能

- 按学校、教授职级、具体研究方向、A/B/C 初筛优先级组合筛选。
- CSC 选项分别筛选校级提及 CSC、导师本人提及 CSC 和导师 CSC 经历。分类与高亮由 `research/csc_verified_evidence.json` 中逐条核实的原文记录生成，包含来源 URL、引用和信息层级；来源链接定位至对应原文。

- 搜索姓名、学校、职级、方向、研究内容、语言与邮箱；英文姓名搜索忽略变音符号。
- 按优先级、姓名或学校排序。
- 查看完整导师资料、研究成果、联系邮箱与原始来源。
- 院校行政路径、CSC 合作项目及完整 12 步申请路线。
- 收藏及导师联系状态、日期、备注，保存在当前浏览器 localStorage，不跨设备同步。
- 支持手机、键盘操作；按 `/` 聚焦搜索，按 Escape 关闭详情。

完整的 64 位导师及五校 CSC 来源核查见 [CSC 核查记录](research/CSC_AUDIT_2026-11-28.md)。

## 更新资料

更新工作簿后运行：

```sh
python3 tools/import_workbook.py
```

导入需要 `openpyxl`，可用 `python3 -m pip install -r tools/requirements.txt` 安装维护工具依赖，生成网页使用的 `data.js`。保持原表工作表名称、列顺序和第 5 行开始的数据结构。导入统一教授职级用于筛选，并将原方向按 `/` 分开。网页文案在 `tools/website_copy.py` 中整理，去除重复说明，保留具体项目、研究信息与来源；导入不会改写工作簿。新增导师时先同步工作簿总名单和套磁进度，再执行导入。

`data.js` 与页面一起加载，所以直接打开本地 HTML 也能筛选。网页不联网获取新招生信息；显示的是原表 2026-11-28 的资料快照。

## 发布

源码保存在 `main` 分支。推送到 `main` 后，GitHub Actions 会校验 JavaScript 和静态资源，通过 `python3 tools/build_site.py` 生成 `_site/`，再自动发布到 `gh-pages` 分支。GitHub Pages 从 `gh-pages` 的根目录提供网页。

网页发布地址：https://xanderzhou2022.github.io/Quebec/ 。页面采用相对资源路径，支持仓库子路径部署。

`gh-pages` 只包含网页、字体和校徽等资源，以及页面提供下载的工作簿；维护脚本、核查资料与部署配置保存在 `main`。

Outfit 字体许可见 `assets/Outfit-OFL.txt`。
