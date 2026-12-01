---
name: paper-reader
description: |
  Use when user asks to "read paper", "analyze paper", "summarize paper",
  "读论文", "分析文献", "帮我看一下这篇paper", "论文笔记", or provides a PDF file
  that appears to be an academic paper. Specialized for systems / architecture /
  networking / LLM systems papers.

  Also supports Zotero integration: "读一下这篇论文 ...", "快速看一下这篇论文 ...",
  "批判性分析这篇论文 ...", "读一下 Zotero 里的 XXX", "批量读一下 Zotero 里 Distributed Systems 分类下的论文"

  **重要触发词**: "读一下 XXX"、"读一下这篇"、"帮我读" → 必须调用此 skill
---

> **开始前**: 先跟用户打个招呼 🐕

# 学术论文阅读助手 (Paper Reader)

面向 `systems / architecture / networking / LLM systems` 的论文阅读与 Obsidian 笔记保存。

## Step 0: 读取共享配置

先读取 skill 目录下的 `_shared/user-config.json` 作为默认值（从仓库安装时读仓库的 `skills/_shared/user-config.json`），再用个人配置覆盖。个人配置只取一个：环境变量 `ARCH_READING_CONFIG` 指向的文件；没设时用 `~/.config/arch-reading-skills/user-config.json`；两者都没有时才读旧位置 `skills/_shared/user-config.local.json`。

显式生成并统一使用：

- `VAULT_PATH`
- `NOTES_PATH`
- `CONCEPTS_PATH`
- `ZOTERO_DB`
- `ZOTERO_STORAGE`
- `AUTO_REFRESH_INDEXES`
- `GIT_COMMIT_ENABLED`
- `GIT_PUSH_ENABLED`

## 1. 接收论文

| 输入方式 | 示例 | 处理方法 |
|----------|------|----------|
| PDF 路径 | `/path/to/paper.pdf` | 直接 Read |
| arXiv 链接 / ID、DOI、出版社链接、只有题目 | `https://arxiv.org/abs/xxxx`、`10.1145/...` | 先按下面「不在 Zotero 时先入库」处理，再读 |
| Zotero item | "读一下 Zotero item 2487" | `scripts/zotero_helper.py resolve --item-id 2487` |
| Zotero 搜索 | "读一下 Zotero 里的 EBPC" | `scripts/zotero_helper.py resolve --query "EBPC"` → 多候选时让用户选 item |
| Zotero collection | "批量读 Zotero collection \"Link & Fabric Integration\"" | `scripts/zotero_helper.py resolve --collection "Link & Fabric Integration" --recursive` |
| 无 PDF | Zotero 条目无附件 | 从网上获取（见下方） |

无 PDF 时优先：`arXiv HTML > arXiv PDF > DOI > WebSearch 标题`。

### 不在 Zotero 时先入库

用户给的是链接、DOI、arXiv ID 或题目（不是 Zotero item，也不是本地 PDF 路径）时，读之前先确认论文在不在 Zotero：

1. 用 `scripts/zotero_helper.py resolve --query "<题目或系统名>"` 查；题目查不到时再用 arXiv ID 或 DOI 查一次。
2. **已在 Zotero**：直接用这个 item 的 PDF、元数据和 collection 路径往下读，不重复入库。
3. **不在 Zotero**：先调用 `paper-to-zotero` skill 走完它的第 1–5 步（取元数据、查重、判定叶子分类、下载 PDF、入库）。用户已经说了要读，所以跳过它第 6 步“要不要精读”的询问。入库成功后重新 `resolve` 拿到 `item_id` 和 collection 路径，再开始读；笔记按第 4 节直接存到 `{NOTES_PATH}/{collection 路径}/`，不经过 `_inbox/`。
4. **入库没成功**（Zotero 没开或本地 API 没启用、分类根不存在、所有来源都下载不到 PDF）：**停下来等用户处理，不开始读，也不写笔记。** 不要绕过 `paper-to-zotero` 的规则硬建条目，也不要自己改成读网页版存 `_inbox/`。告诉用户卡在哪一步、试过什么、怎么处理（打开 Zotero 并启用本地 API；按 `paper-to-zotero` 第 3 步的三种办法配置分类根；给一个本地 PDF 路径）。用户处理完再从第 1 步接着走；只有用户明确说“不入库，直接读”时，才从网上取正文并把笔记存到 `_inbox/`。

不适用的情况：`daily-papers` 的批量笔记步骤不自动入库（一次可能几十篇），仍按原来的方式读并存到 `_inbox/` 或它自己规定的位置；用户明确说“不用入库”“只读不存 Zotero”时也跳过，直接读并存到 `_inbox/`。

### Zotero 读取规则

- Zotero 默认只读，只用来解析论文来源、PDF、元数据和 collection 路径。唯一的例外是上面「不在 Zotero 时先入库」：新建条目由 `paper-to-zotero` 完成，本 skill 自己不写。
- 单篇搜索返回多个候选 item 时，列出 `item_id / title / year / venue / collection_paths`，让用户选择。
- 单篇 item 位于多个 collection 时，让用户选择本次保存使用的 `selected_collection_path`。
- 批量从 collection 进入时，使用 helper 返回的 `source_collection_path`；递归父 collection 时，优先使用 item 在该 subtree 下最具体的 child collection。
- 如果 Zotero 分类明显不对，只提出建议；确认后才调用 `zotero_helper.py move`、`add-to-collection` 或 `remove-from-collection`。
- 条目元数据有误（venue 截断、年份或作者错误）或用户要求删除条目时，先列出改动，用户确认后用 `zotero_helper.py set-field` / `trash` 加 `--apply` 写入；`trash` 只移进回收站。这些写入和分类调整都经 Zotero 10 本地 API，需要 Zotero 开着，并会在 Zotero 里弹窗请求授权，细节见 `references/zotero-guide.md`。

## 2. 阅读模式

| 模式 | 触发词 | 输出 |
|------|--------|------|
| **快速摘要** | "快速看一下"、"quick" | 3-5 句核心贡献 |
| **完整解析** | "详细分析"、默认 | 结构化笔记（用模板） |
| **批判分析** | "批判性分析"、"critique" | 方法论优缺点评估 |
| **知识提取** | "提取公式"、"技术细节" | 公式 + 系统机制拆解 |

## 3. 笔记生成

严格遵循 `assets/paper-note-template.md`。

### 核心质量规则

1. 所有 Figure、公式、Table 都必须出现。
2. 技术术语首次出现要加 `[[概念]]` 链接；`_shared/references/concept-categories.md` 的 seed list 命中词，首次出现必须写成 `[[概念名]]`，即使作者把它当常识。
3. 不用 ASCII 流程图；改用结构化 Markdown 和必要公式。自画图按 `_shared/references/diagram-rules.md` 选路线：默认用 diagram-design 画并导出 PNG 嵌入（流程、模块结构、评测平台、时序 / 协议交互、时间线 / 甘特都走它）；流水线分级架构图走 verilog-diagram 的 draw.io 路线，空间结构用 matplotlib；diagram-design 不可用时先退回 draw.io，最后才退回 Mermaid 代码块；汇报时写明每张自画图用了哪条路线（diagram-design / draw.io / Mermaid）以及是否退回。
4. 公式必须有名称和 LaTeX，并用自然段解释建模对象、变量角色及其支撑的设计或结论。
5. 图片优先外链 arXiv HTML / 项目主页；如果图源是本地 PDF，则从 PDF 裁切图片并存放到笔记同目录下的 `00_assets/<note-name>_<原图片名>`，笔记中使用 `![[00_assets/<note-name>_<原图片名>]]`。
6. Figure / Table / 单个公式必须嵌入对应叙事小节，不要默认用 H3/H4 图表或公式标题把素材提升为 Obsidian 大纲章节；图片标题写进图片引用的题注/alt 文本（如 `![Figure 3: ...](...)`），不要在图片上方单独写 `**Figure ...**` 标题；只有“核心结果”“消融实验”“附录图”等语义小节可以使用 `###`，只有按论文结构或 Agent 理解提炼出的机制子小节才可以使用 `####`。
7. 论文笔记正文禁止使用 Obsidian task 语法（`- [ ]` / `- [x]`）；核查项、复现步骤、风险项一律写成普通 bullet 或 Markdown table，避免污染 Obsidian Tasks。
8. `### 系统架构` 优先直接嵌入论文的总体架构原图并挂 `^figN`；没有原图或看不出模块边界与数据流时才自画一张，二选一。`### 执行流` 用编号步骤走读；满足任一条件时在编号步骤前加一张执行流全局图（锚点 `^diag-flow`）：执行流 ≥ 5 步（按编号列表条数计，一步对应一次模块间交接）；≥ 3 个角色或组件且有反馈闭环或回到上游模块或自身的重试 / 迭代循环（单纯的请求-响应返回不算）；有分支、并行或异步路径；系统架构图里模块之间没有带方向的箭头或步骤编号。这张图讲“怎么动”，步骤编号与列表一致，不要重画架构图的模块结构；形式按 `_shared/references/diagram-rules.md` 选；四个条件都不满足就不画。
9. 正文引用 Figure / Table / 公式 / Insight / 机制 / 贡献一律用 `[[#^id|…]]` 或 `[[#标题|…]]` 跳转链接；锚点约定见 `references/quality-standards.md` 的“笔记内跳转”。

本地图片命名规则：`note-name ≤ 48 字符` 时直接使用 `<note-name>_` 前缀；note-name 太长时使用 `截断前 40 字符 + 8 位 hash` 作为前缀，形如 `VeryLongNoteNamePrefix_xxxxxxxx_figure.png`，避免文件名过长和重名。

### systems 方向额外要求

- 讲清 bottleneck、优化对象、工作负载、系统假设。
- 对 runtime / compiler / networking / memory / scheduling 这类关键机制，优先按数据流或执行流程解释。
- 读 LLM systems 论文时，不要把重点写成模型能力；重点是计算、存储、通信和调度机制。
- 笔记必须包含 `实验设置`、`核心结果`、`Overhead 与兼容性`、`经验与可迁移启示`、`复现`。
- 章节顺序：`问题定义` → `动机实验与核心 Insights` → `核心贡献` → `系统设计总览`；`实现改动清单` 放在 `Overhead 与兼容性` 开头。
- `实验设置` 的 `模拟器与微架构参数` 小节必须根据论文 evaluation platform 画一张测试系统连接关系图（按 `diagram-rules.md` 默认用 diagram-design 导出 PNG 嵌入，不可用时退回 draw.io），展示 client / driver / runtime / worker / accelerator / memory / network / storage / simulator 等组件如何连接、需要哪些硬件资源；可以删减和图重复的参数表细节，不要为了完整性硬塞 CPU pipeline、BTB、ROB 等微架构参数，除非它们就是评测对象。
- `复现` 小节里的核查内容使用 `### 复现核查表`，优先写成 `项目 / 结论 / 证据或缺口` 三列表格；不要使用英文 checklist 标题，也不要用 `- [ ]` task list。
- 必须明确写出 baseline 是否公平、实验设置是否足够复现、部署假设是否现实。

## 4. Obsidian 保存

### 文件命名

只用方法名/系统名：`{方法名}.md`。不确定时保存到 `_inbox/`。

### 保存路径

按选定 Zotero collection 层级保存：`{NOTES_PATH}/{selected_collection_path}/{MethodName}.md`

collection path 每一段只做文件名安全清洗，不改变 Zotero 原有层级语义。没有 collection 的 item 保存到 `{NOTES_PATH}/_inbox/{MethodName}.md`。

一篇论文默认一份笔记：

- 单篇显式读取：同路径已有笔记时允许覆盖或更新；同名笔记已在别处时，移动到目标 collection 路径并更新 frontmatter。
- 批量从 collection 进入时：默认跳过已有 notes，不按关键词重新分类。

### YAML frontmatter

```yaml
---
title: "论文标题"
method_name: "MethodName"
authors: [Author1, Author2]
year: 2025
venue: EuroSys
tags: [llm-serving, distributed-systems, scheduling]
zotero_item_id: 2487
zotero_collection: Research Topics/Lossless Communication Compression/Link & Fabric Integration
doi: 10.1145/example
arxiv_id: 2501.01234
image_source: online  # online / mixed / local；本地 PDF 裁图全部使用本地图片时填 local
created: YYYY-MM-DD
read_status: 待读  # 待读 / 在读 / 已读 / 精读；新笔记一律填 待读
---
```

`read_status` 是阅读进度（不用通用的 `status`，它在 vault 里被求职、项目笔记占用，会污染属性值的下拉建议），只由用户在 Obsidian 的 `PaperNotes.base` 阅读看板里推进。生成笔记时一律写 `待读`；重新生成已有笔记时保留原值，不要覆盖。

其中 `method_name` 在 systems / LLM 论文中表示**主系统名 / 运行时名 / 内核名 / 架构名**。
优先使用标题冒号前的显式名称（如 `WindServe`, `Oaken`, `ZipServ`）；没有明确系统名时，宁可保守使用论文标题，也不要强行臆造缩写。
元信息表格中的 `主对比基线` 应优先填写论文主实验里的核心 baseline，不要把附录扩展比较和互补方法混写成同级主基线。

第一个 tag 应是最核心主题。

### 标题标签

笔记第一行标题写成 `# 论文笔记：{论文标题} ({venue_label})`，例如 `(MICRO'25)`、`(TVLSI'24)`、`(arXiv'26)`。`venue_label` 和 frontmatter 的 `venue` 分别取 `zotero_helper.py resolve` 输出里的 `venue_label` / `venue_short`；不经过 Zotero 时在 skill 目录下运行 `python3 _shared/scripts/venue_label.py --venue "<venue 原文>" --year <年份>`（加 `--short` 只输出缩写）。脚本识别不出 venue 或缺年份时，标题不加括号、`venue` 保留原文，不要自己编缩写。文件名不带标签，已有的 wikilink 不受影响。

## 5. 附带生成本篇新概念

论文笔记写完后，调用 `concept-notes` skill 的**模式 E**，传入本篇笔记路径：它负责找出本篇新碰到的概念、按分类和增强模板创建、做长度自检，并返回新建的概念笔记路径。概念的分类、模板和过滤规则都在 `concept-notes` skill 里维护，这里不重复。

## 6. 生成后复查链接

笔记写完、模式 E 返回之后，在 paper-reader skill 目录下对论文笔记和本次新建的概念笔记一起运行：

```bash
python3 scripts/check_note_links.py "<笔记路径>" "<新建的概念笔记路径>" ...
```

它检查标题链接与标题逐字一致、块链接的 `^id` 存在且不重复、`[[概念]]` / `[[笔记]]` 能找到对应 `.md`、`![[…]]` 嵌入的文件存在、表格行内 wikilink 别名写成 `\|`，以及正文里漏写链接的裸 “Figure N / Table N / 机制N / Insight N / 贡献N”（含 “机制 N”、“Figure 3–5” / “Table IV/VI” 这类范围，以及 `[[#^fig3|Figure 3]]–5` 链接后剩下的裸尾巴）。逐条修正后重跑，直到每个文件都输出 `OK`；汇报时写明复查结果。wikilink 默认在 `VAULT_PATH`（配置项 `obsidian_vault`）下递归查找；目标笔记在这个目录之外时，用 `--root <目录>` 改为在更上层的目录下查找。

## 7. 完成后自检

- 输入是链接 / DOI / 题目时，是否先查了 Zotero？不在库里时是否先走 `paper-to-zotero` 入库，笔记存到了 collection 路径？入库没成功时是否停下来说明原因并等用户处理，而不是自己改读网页版存 `_inbox/`？
- 所有 Figure 都在笔记中？
- 所有公式都在笔记中？
- 所有 Table 完整保留？
- Template 检查：是否对照 `assets/paper-note-template.md` 验证必备章节与层级？尤其 `## 关键机制拆解` 到下一个 `##` 之间，所有 `###` 是否都匹配 `### 机制N：...`，且 Algorithm / pipeline / 公式解释 / 图表解读 / 实现细节没有与机制并列？章节顺序是否为 `问题定义` → `动机实验与核心 Insights` → `核心贡献` → `系统设计总览`，`实现改动清单` 是否在 `Overhead 与兼容性` 下？
- Obsidian 大纲是否干净：没有把普通 `Figure X` / `Table X` / 单个公式提升成 `###` 或 `####` 章节？`####` 是否只用于机制内部的语义子小节？
- `### 系统架构` 是否有且只有一张结构图（优先论文原图，否则按 `_shared/references/diagram-rules.md` 自画并走完渲染 / 校验闭环），配组件表与 `### 执行流` 编号走读？执行流满足四个触发条件之一时，是否有且只有一张 `^diag-flow` 全局图，且编号与列表一致、没有重画模块结构？所有自画图的 PNG 都用 Read 打开看过，确认没有回头线、交叉线和语义错误的边之后才能交付；退回 Mermaid 的图按 `_shared/references/mermaid-rules.md` 用 `mmdc` 或 `npx -y @mermaid-js/mermaid-cli` 实际渲染后再看。
- `实验设置` 的 `模拟器与微架构参数` 小节是否包含 evaluation platform 连接关系图（默认 diagram-design 的 PNG 嵌图，退回时为 draw.io），并说明测试系统形态与硬件资源需求？是否删除了和图重复、且对读者理解测试系统无帮助的参数细节？
- 第一行标题是否带 `(venue_label)`（识别不出时省略），frontmatter `venue` 是否是不带年份的缩写？
- 正文是否没有 `- [ ]` / `- [x]` 这类 Obsidian task 语法？
- 每个 Figure / Table / 公式 / 贡献是否挂了唯一锚点，正文引用是否都是 `[[#^…]]` / `[[#标题|…]]` 跳转链接？`scripts/check_note_links.py` 是否输出 `OK`？
- `批判性思考` 是否只有 `优点 / 局限、假设与失效场景 / 潜在改进方向` 三个子节，且每条局限都写了 **失效场景**？
- 关键术语有 `[[概念]]` 内联链接？
- 是否已调用 `concept-notes` 模式 E，新概念都通过长度自检？
- 图片可用？本地 PDF 裁图是否写入 `00_assets/`，并按 `<note-name>_<原图片名>` 或长 note-name hash 规则命名？
- 系统假设、瓶颈和性能结果是否解释清楚？
- `Overhead 与兼容性` 是否写清面积、额外延时、资源占用或工程复杂度？
- `经验与可迁移启示` 是否写清可迁移 lesson、评测方法和 related work 价值？
- `复现` 是否写清环境依赖、关键配置、workload/data、核查表和风险缺口？
- baseline 是否公平、实验设置是否足够复现？
- `速查卡片` 是否严格保留 `assets/paper-note-template.md` 的 `[!summary]` callout 结构，并包含 `核心 / 方法 / 结果 / 适用场景 / 未来工作 / 引用建议` 六项；不要改成表格或自由问答格式。

## 8. 批量处理

支持 Zotero collection 批量处理（默认递归子 collection）。流程：递归获取论文 → 去重 → 用 `source_collection_path` 规划保存路径 → 跳过已有笔记 → 逐篇处理 → 汇总。

## 参考文件

- `references/zotero-guide.md`
- `references/image-troubleshooting.md`
- `references/quality-standards.md`
