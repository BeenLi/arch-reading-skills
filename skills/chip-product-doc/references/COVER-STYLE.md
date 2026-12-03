# 产品线系列封面

样板是 `assets/cover-example/cover.png`（第一期：GPU 计算卡，2026-12-03），它的 `cover.json` 在同目录。本文路径都相对 skill 目录 `chip-product-doc/`。

配色、字体、安全边距和“不放数字统计”都和知识线一致。产品线在此之上加了**系列识别**：每期版式、位置、字号都不变，只换内容。

## 生成方式

```bash
python3 scripts/make_cover.py <slug>/figs/cover/cover.json <slug>/figs/cover
python3 _shared/scripts/export_cover.py <slug>/figs/cover/cover.html   # 1242×1656 PNG
```

`export_cover.py` 只依赖 Playwright（`python3 -m pip install --user playwright && python3 -m playwright install chromium`；要用别的浏览器时设 `CHROMIUM=/path/to/chromium`）。

## 版式（自上而下）

1. **顶栏**：左边黑色竖条 + 系列名（粗衬线）+ 英文副标（如 `ARCH × PRODUCT`），右边 `ISSUE` 小字和期号 `No.NN`，下面一条粗黑线。
2. **标题区**：eyebrow（本期英文关键词）→ 1–2 行标题 → 橙色短横 → 1–2 行副标题。
3. **LINE A 体系结构线**：点阵纸上的示意版图，用 ①–④ 标出本期要讲的结构，右侧每处一句问题。
4. **LINE B 产品线**：一到两条产品时间轴。本期主角是 accent 实心点，未出货的是虚线圈。演进型用两条泳道（每家一条）；单芯片型只用一条，画这款芯片前后各一两代，它自己是主角，型号标签上下交错排开。
5. **这期要讲什么**：ARCH / PRODUCT / WHY 三行问题。
6. **页脚**：左边“系列 · 第 NN 期 · 主题”，右边账号。

## cover.json 字段

| 字段 | 内容 |
|---|---|
| series | {name, tagline, handle}：系列名、英文副标、账号；系列定下后每期不改 |
| issue | 期号（整数），显示为 No.01 |
| eyebrow | 本期英文大写关键词，用 · 分隔 |
| title | 1–2 行，每行 ≤7 个汉字 |
| subtitle | 1–2 行，每行 ≤14 个汉字 |
| line_a / line_b | 两条线的小标题，如“体系结构线 · 一块计算卡原本的样子” |
| die | 版图：kind（目前只有 gpu）、hbm_per_side、sm_cols、sm_rows、focal_tile [0 上半 / 1 下半, 序号]、caption、notes |
| die.notes | 2–4 条 {at, tag, text, focal?}：at 取 compute / l2 / hbm / io / frontend；text 一行 ≤15 个汉字；只一条 focal |
| timeline | years [起, 止]、ticks、lanes（1–2 条，每条 {name, items}）；item 是 [年, 型号] 或 [年, 型号, "hero" / "tbd"]，hero 只一个 |
| topics | 3 行 [标签, 问题]，标签用 ARCH / PRODUCT / WHY |
| meta | 页脚左侧文字 |
| desc | 无障碍描述，一句话 |

## 视觉规定

- 画幅：画布 1080×1440，导出 ×1.15 得 1242×1656；四周留 96px 安全边距。
- 色板：paper `#f5f5f5`、ink `#2d3142`、muted `#4f5d75`、soft `#5a6580`、rule `rgba(45,49,66,0.12)`、accent `#bf4520`。
- accent 只表示“本期焦点”：标题下短横、`LINE A / LINE B` 标签、版图里的焦点小块和它的编号、时间轴主角。不给厂商配品牌色。
- 字体：系列名和标题用 Noto Serif SC（拉丁字母用 Instrument Serif），正文 Geist + Noto Sans SC，期号、标签、型号、页脚用 Geist Mono。
- 不要渐变、阴影、>6px 圆角、emoji、真实 die shot 照片（版图一律示意，并在 caption 写“示意版图，非实拍”）。

## 新增芯片种类

CPU、TPU、DPU、手机 SoC 的版图长得不一样：在 `scripts/make_cover.py` 里加一个 `die_xxx(x0, y0, w, h, d)`，返回 SVG 片段和 {区域名: 编号锚点}，登记进 `DIES`，`cover.json` 里写 `"kind": "xxx"`。版式其余部分不动。
