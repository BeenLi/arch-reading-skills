#!/usr/bin/env python3
"""产品线（chip-product-doc）系列封面：小红书 3:4 竖版，画布 1080×1440，导出 1242×1656。

沿用知识线的配色、字体和“不放数字统计”的规定，在此之上加系列识别：
  顶栏 = 系列名 + 期号；中部 = 两条线：
    示意图区（INSIDE）：芯片“原本的样子”，用 ①②③④ 标出这期要讲的结构，右侧逐条一句问题；
    时间轴区（LINEAGE，可省略）：一到两条产品时间轴，本期主角那一代用 accent，未出货的用虚线圈。
  底部 = 这期要讲的 3 个问题 + 页脚。

用法（在 skill 目录下）：
  python3 scripts/make_cover.py <slug>/figs/cover/cover.json <slug>/figs/cover    # 生成 cover.html
  python3 _shared/scripts/export_cover.py <slug>/figs/cover/cover.html             # 导出 1242×1656 PNG
字段说明见 references/COVER-STYLE.md，样例在 assets/cover-example/。
"""
import json
import sys
from html import escape
from pathlib import Path

PAPER = "#f5f5f5"
INK, MUTED, SOFT = "#2d3142", "#4f5d75", "#5a6580"
RULE = "rgba(45,49,66,0.14)"
ACCENT, ACCENT_TINT = "#bf4520", "rgba(191,69,32,0.10)"
SERIF = "'Instrument Serif', 'Noto Serif SC', serif"
SANS = "'Geist', 'Noto Sans SC', 'WenQuanYi Zen Hei', sans-serif"
MONO = "'Geist Mono', ui-monospace, monospace"
FONTS = ("https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1"
         "&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600"
         "&family=Noto+Serif+SC:wght@500;700;900&family=Noto+Sans+SC:wght@400;500;600;700&display=swap")
W, H, M = 1080, 1440, 96
CIRCLED = "①②③④⑤⑥"


def t(x, y, s, size, fill=INK, family=SANS, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-family="{family}" '
            f'font-weight="{weight}" text-anchor="{anchor}"{extra}>{escape(str(s))}</text>')


def rect(x, y, w, h, fill="none", stroke=INK, sw=1.4, extra=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{sw}"{extra}/>')


def marker(x, y, n, focal=False):
    """版图上的编号圆点。"""
    c = ACCENT if focal else INK
    return (f'<circle cx="{x}" cy="{y}" r="15" fill="{c}"/>'
            + t(x, y + 6, n, 17, PAPER, MONO, 600, "middle"))


# ───────────────────────── 示意版图 ─────────────────────────
def die_gpu(x0, y0, w, h, d):
    """GPU 计算卡的通用示意版图：左右 HBM 堆叠，中间计算 die（前端/SM 阵列/L2/SM 阵列/片间互联 PHY）。
    返回 (svg 片段, {区域名: 编号锚点})。"""
    o, anchors = [], {}
    stacks = d.get("hbm_per_side", 3)
    hw = 62                                   # HBM 列宽
    o.append(rect(x0, y0, w, h, "rgba(45,49,66,0.03)", MUTED, 1.2, ' stroke-dasharray="6,5"'))  # 封装基板
    o.append(t(x0 + 10, y0 + h - 10, d.get("package_label", "PACKAGE · 2.5D 中介层"), 12, SOFT, MONO, 500,
               extra=' letter-spacing="0.08em"'))
    pad = 16
    gh = (h - 2 * pad - 24 - (stacks - 1) * 12) / stacks
    for side, sx in (("L", x0 + pad), ("R", x0 + w - pad - hw)):
        for i in range(stacks):
            sy = y0 + pad + i * (gh + 12)
            o.append(rect(sx, sy, hw, gh, "rgba(45,49,66,0.07)", INK, 1.2))
            for k in range(1, 4):                 # DRAM 层叠的细线
                o.append(f'<line x1="{sx + 8}" y1="{sy + k * gh / 4}" x2="{sx + hw - 8}" '
                         f'y2="{sy + k * gh / 4}" stroke="{RULE}"/>')
            if (side, i) != ("L", 0):          # 左上那块留给编号
                o.append(t(sx + hw / 2, sy + gh / 2 + 5, "HBM", 13, MUTED, MONO, 500, "middle"))
    anchors["hbm"] = (x0 + pad + hw / 2, y0 + pad + gh / 2)

    # 计算 die
    cx0, cx1 = x0 + pad + hw + 14, x0 + w - pad - hw - 14
    cy0, cy1 = y0 + pad, y0 + h - pad - 24
    o.append(rect(cx0, cy0, cx1 - cx0, cy1 - cy0, "#ffffff", INK, 1.8))
    iw = cx1 - cx0 - 20
    # 前端：调度 / 指令分发
    fy = cy0 + 10
    o.append(rect(cx0 + 10, fy, iw, 26, "rgba(45,49,66,0.05)", MUTED, 1))
    o.append(t(cx0 + 10 + iw / 2, fy + 18, d.get("frontend_label", "前端 · 调度 / 分发"), 13, MUTED, SANS, 500, "middle"))
    anchors["frontend"] = (cx0 + 10 + iw - 18, fy + 13)
    # 片间互联 PHY
    py = cy1 - 34
    o.append(rect(cx0 + 10, py, iw, 24, "rgba(45,49,66,0.05)", MUTED, 1))
    o.append(t(cx0 + 10 + iw / 2, py + 17, d.get("io_label", "片间互联 PHY · NVLink / IF"), 13, MUTED, SANS, 500, "middle"))
    anchors["io"] = (cx0 + 10 + iw - 18, py + 12)
    # L2 横带
    gy0, gy1 = fy + 26 + 10, py - 10
    l2h = 34
    ly = (gy0 + gy1) / 2 - l2h / 2
    o.append(rect(cx0 + 10, ly, iw, l2h, "rgba(45,49,66,0.10)", INK, 1.2))
    o.append(t(cx0 + 10 + iw / 2, ly + 22, d.get("l2_label", "L2 / 片上缓存"), 14, INK, SANS, 600, "middle"))
    anchors["l2"] = (cx0 + 10 + iw - 18, ly + l2h / 2)
    # SM 阵列（上下两半）
    cols, rows = d.get("sm_cols", 8), d.get("sm_rows", 3)
    focal_tile = d.get("focal_tile", [0, 1])     # [半区(0上/1下), 序号]：版图里唯一用 accent 的小块
    gap = 5
    for half, (hy0, hy1) in enumerate(((gy0, ly - 8), (ly + l2h + 8, gy1))):
        tw = (iw - (cols - 1) * gap) / cols
        th = (hy1 - hy0 - (rows - 1) * gap) / rows
        for r in range(rows):
            for c in range(cols):
                tx, ty = cx0 + 10 + c * (tw + gap), hy0 + r * (th + gap)
                focal = [half, r * cols + c] == focal_tile
                o.append(rect(tx, ty, tw, th, ACCENT_TINT if focal else "rgba(45,49,66,0.04)",
                              ACCENT if focal else RULE.replace("0.14", "0.35"), 1.6 if focal else 1))
                # 每个 SM 里画一块“矩阵单元”的小方格，暗示 SIMT 通道 + 矩阵单元两种计算
                o.append(rect(tx + tw * 0.55, ty + th * 0.5, tw * 0.33, th * 0.36,
                              ACCENT if focal else "rgba(45,49,66,0.16)", "none", 0))
                if focal:
                    anchors["compute"] = (tx + tw / 2, ty - 2)
    return o, anchors


STYLES = {  # 方块样式：填充, 描边, 描边宽, 文字色
    "compute": ("#ffffff", INK, 1.6, INK),
    "memory": ("rgba(45,49,66,0.10)", INK, 1.2, INK),
    "store": ("rgba(45,49,66,0.05)", MUTED, 1.0, MUTED),
    "io": ("rgba(45,49,66,0.05)", MUTED, 1.0, MUTED),
    "optional": ("none", MUTED, 1.2, MUTED),
    "focal": (ACCENT_TINT, ACCENT, 1.8, ACCENT),
}


def die_blocks(x0, y0, w, h, d):
    """通用示意图：任何芯片、编程模型的抽象层、数据流的各级存储都能画。
    d["blocks"] 每项 {id, x, y, w, h, label, style?, dashed?}；x/y/w/h 是 0–1 的相对坐标（相对示意图画区）。
    d["links"]（可选）每项 [from_id, to_id]，画成直角连线，表示数据流向。
    返回的锚点 = 每个方块右上角内侧，供 notes 的 at 引用。"""
    o, anchors, box = [], {}, {}
    if d.get("frame", True):
        o.append(rect(x0, y0, w, h, "rgba(45,49,66,0.03)", MUTED, 1.2, ' stroke-dasharray="6,5"'))
        if d.get("frame_label"):
            o.append(t(x0 + 10, y0 + h - 10, d["frame_label"], 12, SOFT, MONO, 500, extra=' letter-spacing="0.08em"'))
    pad = 14
    ix, iy, iw, ih = x0 + pad, y0 + pad, w - 2 * pad, h - 2 * pad - (18 if d.get("frame_label") else 0)
    for b in d["blocks"]:
        bx, by, bw, bh = ix + b["x"] * iw, iy + b["y"] * ih, b["w"] * iw, b["h"] * ih
        box[b["id"]] = (bx, by, bw, bh)
    for a, b in d.get("links", []):
        # 直角连线，从边到边：上下错开就走竖线，左右并排就走横线
        ax, ay, aw, ah = box[a]
        bx, by, bw, bh = box[b]
        if ay >= by + bh or by >= ay + ah:
            x1, x2 = ax + aw / 2, bx + bw / 2
            y1, y2 = (ay, by + bh) if ay >= by + bh else (ay + ah, by)
            path = f"M{x1:.1f},{y1:.1f} V{(y1 + y2) / 2:.1f} H{x2:.1f} V{y2:.1f}"
        else:
            y1, y2 = ay + ah / 2, by + bh / 2
            x1, x2 = (ax, bx + bw) if ax >= bx + bw else (ax + aw, bx)
            path = f"M{x1:.1f},{y1:.1f} H{(x1 + x2) / 2:.1f} V{y2:.1f} H{x2:.1f}"
        o.append(f'<path d="{path}" fill="none" stroke="{MUTED}" stroke-width="1.4" stroke-dasharray="4,4"/>')
    for b in d["blocks"]:
        bx, by, bw, bh = box[b["id"]]
        fill, stroke, sw, tc = STYLES[b.get("style", "compute")]
        dash = ' stroke-dasharray="6,4"' if b.get("dashed") else ""
        o.append(rect(bx, by, bw, bh, PAPER, "none", 0))      # 不透明底，避免连线透出来
        o.append(rect(bx, by, bw, bh, fill, stroke, sw, dash))
        lines = b["label"] if isinstance(b["label"], list) else [b["label"]]
        fs = b.get("size", 14)
        for k, line in enumerate(lines):
            yy = by + bh / 2 + 5 + (k - (len(lines) - 1) / 2) * (fs + 4)
            o.append(t(bx + bw / 2, yy, line, fs, tc, SANS, 600 if b.get("style") in ("memory", "focal") else 500, "middle"))
        anchors[b["id"]] = (bx + bw - 18, by + 18)
    return o, anchors


DIES = {"gpu": die_gpu, "blocks": die_blocks}


# ───────────────────────── 产品时间轴 ─────────────────────────
def timeline(y0, c):
    o = []
    tl = c["timeline"]
    y_start, y_end = tl["years"]
    lx0, lx1 = M + 116, W - M - 36
    span = lambda yr: lx0 + (yr - y_start) / (y_end - y_start) * (lx1 - lx0)
    lanes = tl["lanes"]
    lane_gap = 78
    axis_y = y0 + 40 + (lane_gap if len(lanes) > 1 else 0) / 2
    for li, lane in enumerate(lanes):
        ly = y0 + 40 + li * lane_gap
        o.append(t(M, ly + 6, lane["name"], 17, INK, MONO, 600, extra=' letter-spacing="0.06em"'))
        o.append(f'<line x1="{lx0 - 10}" y1="{ly}" x2="{lx1 + 10}" y2="{ly}" stroke="{MUTED}" stroke-width="1.4"/>')
        for k, it in enumerate(lane["items"]):
            yr, name = it[0], it[1]
            flag = it[2] if len(it) > 2 else ""
            x = span(yr)
            hero = flag == "hero"
            tbd = flag == "tbd"
            if hero:
                o.append(f'<circle cx="{x}" cy="{ly}" r="9" fill="{ACCENT}"/>')
            elif tbd:
                o.append(f'<circle cx="{x}" cy="{ly}" r="6" fill="{PAPER}" stroke="{MUTED}" '
                         f'stroke-width="1.6" stroke-dasharray="3,2"/>')
            else:
                o.append(f'<circle cx="{x}" cy="{ly}" r="6" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>')
            # 标签：上一条 lane 写在上方，下一条写在下方；同 lane 相邻过近时上下交错
            up = (li == 0) if len(lanes) > 1 else (k % 2 == 0)
            ty = ly - 16 if up else ly + 30
            o.append(t(x, ty, name, 18 if hero else 16, ACCENT if hero else (SOFT if tbd else INK),
                       MONO, 600 if hero else 500, "middle"))
    # 年份刻度（两条 lane 中间）
    if len(lanes) > 1:
        for yr in tl.get("ticks", [y_start, y_end]):
            o.append(t(span(yr), axis_y + 5, f"’{str(yr)[2:]}", 13, SOFT, MONO, 400, "middle"))
    return o


# ───────────────────────── 整页 ─────────────────────────
def build(c):
    o = [f'<rect width="{W}" height="{H}" fill="{PAPER}"/>']
    s = c["series"]
    # 顶栏：系列名 + 期号（系列识别：每期位置、字号都不变）
    o.append(f'<rect x="{M}" y="{M - 4}" width="10" height="40" fill="{INK}"/>')
    o.append(t(M + 24, M + 30, s["name"], 34, INK, SERIF, 900, extra=' letter-spacing="0.04em"'))
    o.append(t(M + 24 + 36 * len(s["name"]) + 14, M + 29, s["tagline"], 15, MUTED, MONO, 500,
               extra=' letter-spacing="0.16em"'))
    o.append(t(W - M, M + 8, "ISSUE", 13, SOFT, MONO, 500, "end", ' letter-spacing="0.2em"'))
    o.append(t(W - M, M + 50, f'No.{int(c["issue"]):02d}', 44, INK, MONO, 600, "end", ' letter-spacing="-0.02em"'))
    o.append(f'<line x1="{M}" y1="{M + 76}" x2="{W - M}" y2="{M + 76}" stroke="{INK}" stroke-width="1.6"/>')
    o.append(t(M, M + 104, c["eyebrow"], 15, MUTED, MONO, 500, extra=' letter-spacing="0.16em"'))

    # 标题
    y = 292
    for i, line in enumerate(c["title"]):
        o.append(t(M, y + i * 84, line, 72, INK, SERIF, 700, extra=' letter-spacing="-0.01em"'))
    y += 84 * (len(c["title"]) - 1) + 46
    o.append(f'<rect x="{M}" y="{y}" width="56" height="4" fill="{ACCENT}"/>')
    for i, line in enumerate(c["subtitle"]):
        o.append(t(M, y + 46 + i * 36, line, 26, MUTED, SANS, 400))
    y += 46 + 36 * (len(c["subtitle"]) - 1) + 40

    # 示意图区：点阵纸 + 示意图 + 编号说明
    a0 = y
    a1 = a0 + (400 if c.get("timeline") else 560)
    o.append(f'<rect x="0" y="{a0}" width="{W}" height="{a1 - a0}" fill="url(#dots)"/>')
    o.append(f'<line x1="{M}" y1="{a0}" x2="{W - M}" y2="{a0}" stroke="{RULE}"/>')
    o.append(t(M, a0 + 36, "INSIDE", 14, ACCENT, MONO, 600, extra=' letter-spacing="0.18em"'))
    o.append(t(M + 84, a0 + 36, c.get("diagram_title", c.get("line_a", "")), 18, INK, SANS, 600))
    die = c["die"]
    dx, dy, dw, dh = M, a0 + 56, 500, a1 - a0 - 112
    frag, anchors = DIES[die.get("kind", "gpu")](dx, dy, dw, dh, die)
    o += frag
    o.append(t(dx + dw / 2, a1 - 22, die["caption"], 19, MUTED, SERIF, 400, "middle", ' font-style="italic"'))
    # 右侧编号说明
    lx = dx + dw + 40
    ly = a0 + 104
    step = (a1 - 56 - ly) / max(len(die["notes"]) - 1, 1)
    for i, n in enumerate(die["notes"]):
        num = CIRCLED[i]
        focal = n.get("focal", False)
        at = n["at"]  # 区域名 / 方块 id，或 [x, y] 相对坐标（0–1，相对示意图画区）
        ax, ay = (dx + at[0] * dw, dy + at[1] * dh) if isinstance(at, list) else anchors[at]
        o.append(marker(ax, ay, num, focal))
        yy = ly + i * step
        o.append(t(lx, yy, f'{num} {n["tag"]}', 14, ACCENT if focal else SOFT, MONO, 600,
                   extra=' letter-spacing="0.1em"'))
        o.append(t(lx, yy + 32, n["text"], 22, INK, SANS, 500))   # 一行，≤14 个汉字
    o.append(f'<line x1="{M}" y1="{a1}" x2="{W - M}" y2="{a1}" stroke="{RULE}"/>')

    # 时间轴区（可省略：不写 timeline 时整段不画，示意图区变高）
    b1 = a1
    if c.get("timeline"):
        b0 = a1 + 36
        o.append(t(M, b0 + 6, "LINEAGE", 14, ACCENT, MONO, 600, extra=' letter-spacing="0.18em"'))
        o.append(t(M + 84, b0 + 6, c.get("timeline_title", c.get("line_b", "")), 18, INK, SANS, 600))
        o += timeline(b0 + 26, c)
        b1 = b0 + 26 + 40 + 78 * (len(c["timeline"]["lanes"]) - 1) + 46

    # 这期要讲什么（不放数字统计）
    ty = b1 + 34
    o.append(f'<line x1="{M}" y1="{b1}" x2="{W - M}" y2="{b1}" stroke="{RULE}"/>')
    for i, (tag, text) in enumerate(c["topics"]):
        yy = ty + i * 36
        o.append(t(M, yy, tag, 14, SOFT, MONO, 600, extra=' letter-spacing="0.12em"'))
        o.append(t(M + 128, yy, text, 22, INK, SANS, 500))
    # 页脚落在底部 96px 安全边距线上
    o.append(t(M, H - M, c["meta"], 14, SOFT, MONO, 400, extra=' letter-spacing="0.08em"'))
    o.append(t(W - M, H - M, s.get("handle", ""), 14, SOFT, MONO, 400, "end", ' letter-spacing="0.08em"'))
    return "\n".join(o)


PAGE = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<link href="{fonts}" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{paper}}}
svg{{width:{w}px;height:{h}px;display:block}}
</style></head><body>
<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="ct cd">
<title id="ct">{title}</title><desc id="cd">{desc}</desc>
<defs>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="0.9" fill="rgba(45,49,66,0.10)"/></pattern>
</defs>
{body}
</svg></body></html>
"""

if __name__ == "__main__":
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    html = PAGE.format(title=escape(cfg["series"]["name"] + " No." + str(cfg["issue"]) + " " + "".join(cfg["title"])),
                       desc=escape(cfg["desc"]), fonts=FONTS, paper=PAPER, w=W, h=H, body=build(cfg))
    (out / "cover.html").write_text(html, encoding="utf-8")
    print(out / "cover.html")
