#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_svg.py —— 视觉辅助模块 spec(JSON) → 轻量 SVG / 单文件 HTML（科技感图文版式）

硬约束：
  * 仅用 Python 标准库，无第三方依赖，无构建步骤、无网络。
  * 所有颜色取自 50 色卡（浅底色 + 深前景色成对使用），允许「同标签浅底 → 纯白」极淡渐变；
    画布/留白为纯白 #FFFFFF。存在用于科技感的浅蓝网格底纹与矢量小图（全部用色卡色）。
  * 输出 SVG 不含脚本、不含外链字体，可直接嵌入文章 / 插入 docx / 打印为 PDF。

版式取向：层次分明（编号徽章、栏目标题、分组卡片）/ 色彩丰富（≤5 色系、同系深浅层级）/ 
科技感（网格底纹、渐变顶条、圆角描边卡片）/ 图文并茂（每行可配矢量示意图 glyph）。

用法：
  python render_svg.py spec.json --out fig.svg
  python render_svg.py spec.json --out fig.html --html      # 单文件 HTML，按阅读顺序渐进显现
  python render_svg.py --list-types                         # 列出支持的模块类型
  python render_svg.py --demo timeline                      # 打印某类型的示例 spec
"""
import argparse
import html
import json
import math
import sys

# ---------------------------------------------------------------- 色卡（硬约束，唯一颜色来源）
PALETTE = {
    1: ("#E5EDF5", "#24476B"), 2: ("#E3EDF7", "#1D4772"), 3: ("#E2EDF9", "#154779"),
    4: ("#E0EDFB", "#0E4781"), 5: ("#DEEDFC", "#0B4784"),
    6: ("#E5F1F5", "#24596B"), 7: ("#E3F2F7", "#1D5D72"), 8: ("#E2F3F9", "#156079"),
    9: ("#E0F4FB", "#0E6481"), 10: ("#DEF5FC", "#0B6684"),
    11: ("#E5F5F4", "#246B65"), 12: ("#E3F7F5", "#1D726B"), 13: ("#E2F9F7", "#157971"),
    14: ("#E0FBF8", "#0E8177"), 15: ("#DEFCFA", "#0B847A"),
    16: ("#E5F5ED", "#246B47"), 17: ("#E3F7ED", "#1D7247"), 18: ("#E2F9ED", "#157947"),
    19: ("#E0FBED", "#0E8147"), 20: ("#DEFCED", "#0B8447"),
    21: ("#E5F5E6", "#246B2A"), 22: ("#E3F7E5", "#1D7224"), 23: ("#E2F9E3", "#15791E"),
    24: ("#E0FBE2", "#0E8118"), 25: ("#DEFCE1", "#0B8415"),
    26: ("#ECF5E5", "#416B24"), 27: ("#ECF7E3", "#40721D"), 28: ("#EBF9E2", "#3F7915"),
    29: ("#EBFBE0", "#3E810E"), 30: ("#EBFCDE", "#3D840B"),
    31: ("#F4F5E5", "#656B24"), 32: ("#F5F7E3", "#6B721D"), 33: ("#F7F9E2", "#717915"),
    34: ("#F8FBE0", "#77810E"), 35: ("#FAFCDE", "#7A840B"),
    36: ("#F5F1E5", "#6B5924"), 37: ("#F7F2E3", "#725D1D"), 38: ("#F9F3E2", "#796015"),
    39: ("#FBF4E0", "#81640E"), 40: ("#FCF5DE", "#84660B"),
    41: ("#F5ECE5", "#6B4124"), 42: ("#F7ECE3", "#72401D"), 43: ("#F9EBE2", "#793F15"),
    44: ("#FBEBE0", "#813E0E"), 45: ("#FCEBDE", "#843D0B"),
    46: ("#F5E5E8", "#6B2430"), 47: ("#F7E3E7", "#721D2B"), 48: ("#F9E2E5", "#791526"),
    49: ("#FBE0E4", "#810E21"), 50: ("#FCDEE3", "#840B1F"),
}
FAMILY = {1: "蓝色系", 6: "青色系", 11: "青绿色系", 16: "绿色系", 21: "黄绿色系",
          26: "橄榄绿系", 31: "黄色系", 36: "橙色系", 41: "棕红色系", 46: "粉红色系"}
# 语义槽位 → 色系起始标签；同色系内 1..5 级表示强弱（1 最弱，5 最强）
TONES = {"frame": 1, "input": 36, "process": 6, "result": 16, "growth": 21,
         "alt": 11, "note": 31, "cost": 26, "obstacle": 41, "focus": 46}
WHITE = "#FFFFFF"
FONT = "'PingFang SC','Microsoft YaHei','Noto Sans CJK SC','Source Han Sans SC',sans-serif"
CN_NUM = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]

# 各类语义槽位默认的矢量示意图（spec 中可用 items[].glyph 覆盖）
GLYPH_DEFAULT = {"input": "trend", "obstacle": "network", "process": "flask",
                 "result": "target", "growth": "bars", "alt": "cycle",
                 "note": "bars", "cost": "bars", "focus": "target", "frame": "layers"}
GLYPH_CYCLE = ["layers", "network", "target", "flask", "bars", "cycle"]
EYEBROW_DEFAULT = {
    "layers": "结构解析 · 层次递进", "evidence": "证据核查 · 可信度", "compare": "二元对照 · 结构解析",
    "timeline": "历程梳理 · 关键节点", "mapping": "创新逻辑 · 对应关系", "causal-cards": "双链对照 · 因果解析",
    "causal-flow": "因果推演 · 完整链路", "dims": "多维评价 · 证据支撑", "metric-cards": "指标解析 · 约束关系",
    "method-table": "方法对照 · 取舍依据",
}


def resolve_tag(tone=None, tag=None, shift=0):
    if tag is not None:
        t = int(tag)
    elif tone is None:
        t = 1
    else:
        name, _, lv = str(tone).partition(":")
        if name in TONES:
            t = TONES[name] + (int(lv) - 1 if lv else 0)
        elif name.isdigit():
            t = int(name)
        else:
            raise SystemExit("未知 tone: %s（可用: %s）" % (tone, ", ".join(TONES)))
    t += shift
    if t not in PALETTE:
        raise SystemExit("色卡无此标签: %s" % t)
    return t


def resolve(tone=None, tag=None, shift=0):
    return PALETTE[resolve_tag(tone, tag, shift)]


def shift_tag(tag, delta):
    """同色系内平移层级（1..5 内截断），不跨色系。"""
    base = ((tag - 1) // 5) * 5
    lv = (tag - 1) % 5 + delta
    return base + max(0, min(4, lv)) + 1


def ordinal(i):
    return CN_NUM[i] if i < len(CN_NUM) else str(i + 1)


# ---------------------------------------------------------------- 文本与图元
def tw(s, fs):
    return sum(fs if ord(ch) > 0x2E7F else fs * 0.56 for ch in str(s))


def wrap(s, maxw, fs):
    out = []
    for para in str(s).split("\n"):
        cur = ""
        for ch in para:
            if cur and tw(cur + ch, fs) > maxw and ch not in "，。、；：！？）》」』】%":
                out.append(cur)
                cur = ch
            else:
                cur += ch
        out.append(cur)
    return out or [""]


def esc(s):
    return html.escape(str(s), quote=True)


def txt(x, y, s, fs, fill, anchor="start", weight="400", opacity=None, ls=None):
    extra = ""
    if opacity is not None:
        extra += ' fill-opacity="%s"' % opacity
    if ls is not None:
        extra += ' letter-spacing="%s"' % ls
    return ('<text x="%.1f" y="%.1f" font-size="%s" fill="%s" text-anchor="%s" '
            'font-weight="%s"%s>%s</text>' % (x, y, fs, fill, anchor, weight, extra, esc(s)))


def block_h(lines, fs, lh=1.45):
    return len(lines) * fs * lh


def tblock(x, y, lines, fs, fill, anchor="start", weight="400", lh=1.45):
    return "".join(txt(x, y + fs * 0.92 + i * fs * lh, l, fs, fill, anchor, weight)
                   for i, l in enumerate(lines))


def rect(x, y, w, h, fill, r=12, stroke=None, sw=1.5, dash=None, stroke_op=None, opacity=None):
    s = '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%s" fill="%s"' % (x, y, w, h, r, fill)
    if stroke:
        s += ' stroke="%s" stroke-width="%s"' % (stroke, sw)
        if stroke_op is not None:
            s += ' stroke-opacity="%s"' % stroke_op
        if dash:
            s += ' stroke-dasharray="%s"' % dash
    if opacity is not None:
        s += ' fill-opacity="%s"' % opacity
    return s + "/>"


def gradient(tag):
    return "url(#g%d)" % tag


def panel(x, y, w, h, tag, r=16, accent=True, fill=None, stroke_op=0.24, sw=1.1):
    """渐变圆角卡片 + 同色系描边 + 左侧色条。"""
    bg, fg = PALETTE[tag]
    f = fill or gradient(tag)
    s = rect(x, y, w, h, f, r, stroke=fg, sw=sw, stroke_op=stroke_op)
    if accent and h >= 26:
        s += rect(x, y + 11, 5, h - 22, fg, 2.5)
    return s


def chip(x, y, w, h, bg, fg, text, fs=19, weight="700", r=10, pad=10):
    lines = wrap(text, w - 2 * pad, fs)
    return rect(x, y, w, h, bg, r) + tblock(x + w / 2, y + (h - block_h(lines, fs)) / 2,
                                            lines, fs, fg, anchor="middle", weight=weight)


def pill(x, y, text, fs=14, tag=1, filled=False, h=None, pad=11, weight="700"):
    """药丸标签，返回 (svg, 宽度)。"""
    h = h or int(fs * 2.0)
    w = tw(text, fs) + 2 * pad
    bg, fg = PALETTE[tag]
    if filled:
        s = rect(x, y, w, h, fg, h / 2) + txt(x + w / 2, y + h / 2 + fs * 0.36, text, fs, WHITE,
                                              anchor="middle", weight=weight)
    else:
        s = rect(x, y, w, h, gradient(tag), h / 2, stroke=fg, sw=1.0, stroke_op=0.35)
        s += '<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s"/>' % (x + pad * 0.85, y + h / 2, fg)
        s += txt(x + pad + 5, y + h / 2 + fs * 0.36, text, fs, fg, weight=weight)
        w += 5
    return s, w


def badge(cx, cy, r, label, tag, fs=None):
    fg = PALETTE[tag][1]
    fs = fs or max(11, int(round(r * 0.86)))
    s = '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#FFFFFF" stroke-width="2"/>' % (cx, cy, r, fg)
    s += txt(cx, cy + fs * 0.36, label, fs, WHITE, anchor="middle", weight="700")
    return s


def node_h(lab, tx, fs_l=19, fs_t=16, pad=16):
    return pad * 2 + block_h(lab, fs_l) + ((8 + block_h(tx, fs_t)) if tx else 0)


def node_card(x, y, w, lab, tx, tag, fs_l=19, fs_t=16, pad=16, r=14, center=True):
    """渐变节点卡：左侧色条 + 标签 + 说明。返回 (svg, h)。"""
    fg = PALETTE[tag][1]
    h = node_h(lab, tx, fs_l, fs_t, pad)
    ax = x + w / 2 if center else x + pad + 6
    anchor = "middle" if center else "start"
    s = panel(x, y, w, h, tag, r=r)
    s += tblock(ax, y + pad, lab, fs_l, fg, anchor=anchor, weight="700")
    if tx:
        s += tblock(ax, y + pad + block_h(lab, fs_l) + 8, tx, fs_t, fg, anchor=anchor)
    return s, h


def arrow(x1, y1, x2, y2, color, sw=2.6, head=11):
    ang = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - head * math.cos(ang), y2 - head * math.sin(ang)
    a1, a2 = ang + math.radians(152), ang - math.radians(152)
    p1 = (x2 + head * math.cos(a1), y2 + head * math.sin(a1))
    p2 = (x2 + head * math.cos(a2), y2 + head * math.sin(a2))
    return ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round"/><polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>'
            % (x1, y1, bx, by, color, sw, x2, y2, p1[0], p1[1], p2[0], p2[1], color))


def path_line(x1, y1, x2, y2, color, sw=2.4, dash=None, op=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    o = ' stroke-opacity="%s"' % op if op is not None else ""
    return ('<path d="M %.1f %.1f L %.1f %.1f" fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linecap="round"%s%s/>' % (x1, y1, x2, y2, color, sw, d, o))


def hline(x1, y, x2, color, sw=2.5, dash=None):
    return path_line(x1, y, x2, y, color, sw, dash)


def vline(x, y1, y2, color, sw=2.5, dash=None):
    return path_line(x, y1, x, y2, color, sw, dash)


# ---------------------------------------------------------------- 矢量示意小图（图文并茂，全用色卡色）
def glyph(kind, x, y, w, h, tag):
    """在 (x, y, w, h) 框内画一幅极简矢量示意图；只用当前色系（深浅）与纯白。"""
    if w < 40 or h < 28:
        return ""
    fg = PALETTE[tag][1]
    bg = PALETTE[tag][0]
    bg2 = PALETTE[shift_tag(tag, 2)][0]
    fg2 = PALETTE[shift_tag(tag, 2)][1]
    P = lambda px, py: (x + px * w, y + py * h)
    s = ""

    if kind == "trend":
        ax, ay = P(0.12, 0.84)
        tx, ty = P(0.90, 0.18)
        s += '<path d="M %.1f %.1f L %.1f %.1f M %.1f %.1f L %.1f %.1f" stroke="%s" stroke-width="1.6" stroke-linecap="round" fill="none" stroke-opacity="0.4"/>' % (ax, ty, ax, ay, ax, ay, tx, ay, fg)
        pts = [P(0.20, 0.46), P(0.38, 0.40), P(0.54, 0.56), P(0.70, 0.64), P(0.86, 0.76)]
        d = "M " + " L ".join("%.1f %.1f" % p for p in pts)
        s += '<path d="%s L %.1f %.1f L %.1f %.1f Z" fill="%s" fill-opacity="0.85"/>' % (d, pts[-1][0], ay, pts[0][0], ay, bg2)
        s += '<path d="%s" fill="none" stroke="%s" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>' % (d, fg)
        s += '<circle cx="%.1f" cy="%.1f" r="8" fill="#FFFFFF" stroke="%s" stroke-width="2"/>' % (pts[-1][0], pts[-1][1], fg)
        s += '<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (pts[-1][0], pts[-1][1], fg)
        return s

    if kind == "bars":
        base_y = P(0, 0.84)[1]
        hs = [0.46, 0.36, 0.27, 0.18]
        ops = [1.0, 0.78, 0.58, 0.42]
        tops = []
        for i, (hh, op) in enumerate(zip(hs, ops)):
            bx = x + (0.18 + i * 0.17) * w
            bw = 0.11 * w
            ty = base_y - hh * h
            tops.append((bx + bw / 2, ty))
            s += rect(bx, ty, bw, base_y - ty, fg, 3, opacity=op)
        d = "M " + " L ".join("%.1f %.1f" % p for p in tops)
        s += '<path d="%s" fill="none" stroke="%s" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="4 3"/>' % (d, fg2)
        s += path_line(P(0.12, 0.84)[0], base_y, P(0.90, 0.84)[0], base_y, fg, 1.6, op=0.4)
        return s

    if kind == "network":
        cx, cy = P(0.22, 0.50)
        r = min(w, h) * 0.17
        hexp = [(cx + r * math.cos(math.radians(60 * k - 30)), cy + r * math.sin(math.radians(60 * k - 30))) for k in range(6)]
        s += '<polygon points="%s" fill="%s" stroke="%s" stroke-width="2.2" stroke-linejoin="round"/>' % (" ".join("%.1f,%.1f" % p for p in hexp), bg2, fg)
        ex, ey = P(0.78, 0.50)
        rx, ry = 0.20 * w, 0.22 * h
        s += '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" stroke="%s" stroke-width="2"/>' % (ex, ey, rx, ry, bg, fg)
        s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (ex, ey, min(rx, ry) * 0.28, fg)
        s += '<path d="M %.1f %.1f C %.1f %.1f, %.1f %.1f, %.1f %.1f" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="5 4"/>' % (cx + r + 4, cy, P(0.45, 0.30)[0], P(0.45, 0.30)[1], P(0.50, 0.66)[0], P(0.50, 0.66)[1], ex - rx - 4, ey, fg2)
        s += '<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>' % (ex - rx, ey, ex - rx - 9, ey - 4.5, ex - rx - 9, ey + 4.5, fg2)
        for a in (-0.5, 0.5):
            sx, sy = cx + r * 1.35 * math.cos(a), cy + r * 1.1 * math.sin(a)
            s += '<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s" fill-opacity="0.65"/>' % (sx, sy, fg)
        return s

    if kind == "target":
        sx, sy = P(0.18, 0.50)
        s += rect(sx - 0.08 * w, sy - 0.09 * h, 0.16 * w, 0.18 * h, bg2, 4, stroke=fg, sw=1.8)
        tx, ty = P(0.78, 0.50)
        r = min(w * 0.16, h * 0.30)
        s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="1.8" stroke-dasharray="5 3"/>' % (tx, ty, r, bg, fg)
        s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="1.6" stroke-opacity="0.55"/>' % (tx, ty, r * 0.55, fg)
        s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (tx, ty, max(2.6, r * 0.22), fg)
        s += '<path d="M %.1f %.1f C %.1f %.1f, %.1f %.1f, %.1f %.1f" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="5 4"/>' % (sx + 0.09 * w, sy, P(0.42, 0.25)[0], P(0.42, 0.25)[1], P(0.52, 0.75)[0], P(0.52, 0.75)[1], tx - r - 4, ty, fg2)
        return s

    if kind == "flask":
        cx = x + 0.42 * w
        top_y = y + 0.16 * h
        bot_y = y + 0.82 * h
        neck = 0.075 * w
        body = 0.20 * w
        s += '<path d="M %.1f %.1f L %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Z" fill="#FFFFFF" stroke="%s" stroke-width="2.2" stroke-linejoin="round"/>' % (
            cx - neck, top_y, cx + neck, top_y, cx + neck, y + 0.40 * h,
            cx + neck + 6, y + 0.48 * h, cx + body, bot_y,
            cx - body, bot_y, cx - neck - 6, y + 0.48 * h, cx - neck, y + 0.40 * h,
            cx - neck, top_y, fg)
        s += '<path d="M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" fill="%s" fill-opacity="0.9"/>' % (
            cx - body * 0.86, y + 0.62 * h, cx, y + 0.56 * h, cx + body * 0.86, y + 0.62 * h,
            cx + body * 0.72, bot_y - 4, cx, bot_y - 1, cx - body * 0.72, bot_y - 4, bg2)
        s += '<circle cx="%.1f" cy="%.1f" r="3" fill="%s"/>' % (cx + 0.03 * w, y + 0.52 * h, fg)
        s += '<circle cx="%.1f" cy="%.1f" r="2.2" fill="%s" fill-opacity="0.7"/>' % (cx - 0.03 * w, y + 0.44 * h, fg)
        s += path_line(cx + 0.04 * w, y + 0.30 * h, cx + 0.28 * w, y + 0.30 * h, fg2, 2, dash="4 3")
        s += '<circle cx="%.1f" cy="%.1f" r="4" fill="%s"/>' % (x + 0.82 * w, y + 0.30 * h, fg2)
        return s

    if kind == "cycle":
        cx, cy = P(0.5, 0.5)
        r = min(w * 0.26, h * 0.32)
        s += '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="2" stroke-dasharray="6 5"/>' % (cx, cy, r, fg2)
        a1, a2 = math.radians(-60), math.radians(210)
        sx, sy = cx + r * math.cos(a1), cy + r * math.sin(a1)
        ex, ey = cx + r * math.cos(a2), cy + r * math.sin(a2)
        s += '<path d="M %.1f %.1f A %.1f %.1f 0 1 1 %.1f %.1f" fill="none" stroke="%s" stroke-width="2.4" stroke-linecap="round"/>' % (sx, sy, r, r, ex, ey, fg)
        s += '<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="%s"/>' % (ex + 8, ey + 2, ex - 4, ey - 6, ex - 1, ey + 7, fg)
        for a in (-60, 60, 180):
            px, py = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
            s += '<circle cx="%.1f" cy="%.1f" r="4.2" fill="#FFFFFF" stroke="%s" stroke-width="2"/>' % (px, py, fg)
        return s

    if kind == "book":
        s += '<path d="M %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f L %.1f %.1f Q %.1f %.1f %.1f %.1f Z" fill="%s" stroke="%s" stroke-width="2" stroke-linejoin="round"/>' % (
            P(0.10, 0.30)[0], P(0.10, 0.30)[1], P(0.26, 0.24)[0], P(0.26, 0.24)[1], P(0.50, 0.34)[0], P(0.50, 0.34)[1],
            P(0.50, 0.80)[0], P(0.50, 0.80)[1], P(0.26, 0.70)[0], P(0.26, 0.70)[1], P(0.10, 0.78)[0], P(0.10, 0.78)[1],
            P(0.90, 0.78)[0], P(0.90, 0.78)[1], P(0.74, 0.70)[0], P(0.74, 0.70)[1], P(0.50, 0.80)[0], P(0.50, 0.80)[1],
            P(0.50, 0.34)[0], P(0.50, 0.34)[1], P(0.74, 0.24)[0], P(0.74, 0.24)[1], P(0.90, 0.30)[0], P(0.90, 0.30)[1],
            bg, fg)
        s += path_line(P(0.50, 0.36)[0], P(0.50, 0.36)[1], P(0.50, 0.78)[0], P(0.50, 0.78)[1], fg, 1.8)
        s += path_line(P(0.18, 0.42)[0], P(0.18, 0.42)[1], P(0.40, 0.46)[0], P(0.40, 0.46)[1], fg2, 1.8)
        s += path_line(P(0.18, 0.54)[0], P(0.18, 0.54)[1], P(0.40, 0.58)[0], P(0.40, 0.58)[1], fg2, 1.8)
        return s

    # 默认 layers：三层叠放的菱形层面
    cx = x + w * 0.5
    for k, op in enumerate((0.35, 0.65, 1.0)):
        cy = y + (0.34 + k * 0.17) * h
        pts = [(cx, cy - 0.13 * h), (cx + 0.28 * w, cy), (cx, cy + 0.13 * h), (cx - 0.28 * w, cy)]
        s += '<polygon points="%s" fill="%s" fill-opacity="%.2f" stroke="%s" stroke-width="1.8" stroke-linejoin="round"/>' % (
            " ".join("%.1f,%.1f" % p for p in pts), bg2 if k < 2 else fg, op, fg)
    return s


# ---------------------------------------------------------------- 画布
class Ctx:
    def __init__(self, spec):
        self.W = int(spec.get("width", 1200))
        self.M = int(spec.get("margin", 44))
        self.CW = self.W - 2 * self.M
        self.out = []
        self.n = 0
        self.y = self.M

    def add(self, frag, kind="node"):
        self.n += 1
        self.out.append('<g class="k-%s" style="--i:%d">%s</g>' % (kind, self.n, frag))

    def _legend_items(self, spec):
        if "legend" in spec:
            return spec["legend"] or []
        t = spec.get("type")
        if t in ("layers", "evidence", "dims") and spec.get("items"):
            return [{"label": it.get("label", ""), "tone": it.get("tone"), "tag": it.get("tag")}
                    for it in spec["items"]]
        return []

    def header(self, spec):
        y = self.M + 8
        eyebrow = spec.get("eyebrow")
        if eyebrow is None:
            eyebrow = EYEBROW_DEFAULT.get(spec.get("type"), "视觉辅助 · 结构解析")
        if eyebrow:
            self.add('<circle cx="%.1f" cy="%.1f" r="3.6" fill="%s"/>' % (self.M + 4, y + 9, PALETTE[6][1])
                     + txt(self.M + 16, y + 14, eyebrow, 13, PALETTE[6][1], weight="700", ls=1), "label")
            y += 26
        title = spec.get("title")
        legend = self._legend_items(spec)
        pills = []
        if legend and len(legend) <= 6:
            for li in legend:
                tag = resolve_tag(li.get("tone"), li.get("tag"))
                w_ = tw(li.get("label", ""), 13) + 34
                pills.append((li.get("label", ""), tag, w_))
        total = sum(p[2] for p in pills) + 8 * max(0, len(pills) - 1)
        if title:
            tfs = 34
            ty = y + tfs
            tw_title = tw(title, tfs)
            if pills and tw_title + 28 + total <= self.CW:
                self.add(txt(self.M, ty, title, tfs, PALETTE[1][1], weight="700"), "label")
                lx = self.M + self.CW - total
                for lab, tag, w_ in pills:
                    s, _ = pill(lx, ty - tfs + 3, lab, 13, tag, h=27, pad=10)
                    self.add(s, "label")
                    lx += w_ + 8
                y = ty + 10
            else:
                self.add(txt(self.M, ty, title, tfs, PALETTE[1][1], weight="700"), "label")
                y = ty + 10
                if pills:
                    lx = self.M + self.CW - total
                    for lab, tag, w_ in pills:
                        s, _ = pill(lx, y + 2, lab, 13, tag, h=27, pad=10)
                        self.add(s, "label")
                        lx += w_ + 8
                    y += 34
        elif pills:
            lx = self.M + self.CW - total
            for lab, tag, w_ in pills:
                s, _ = pill(lx, y, lab, 13, tag, h=27, pad=10)
                self.add(s, "label")
                lx += w_ + 8
            y += 32
        if spec.get("subtitle"):
            y += 6
            sl = wrap(spec["subtitle"], self.CW, 17)
            self.add(tblock(self.M, y, sl, 17, PALETTE[3][1]), "label")
            y += block_h(sl, 17)
        # 细分隔线（浅蓝）
        self.add(rect(self.M, y + 6, self.CW, 1.5, PALETTE[1][0]), "edge")
        self.y = y + 24
        return self.y

    def footer(self, spec, y):
        if spec.get("footnote"):
            y += 12
            fl = wrap(spec["footnote"], self.CW - 18, 14)
            s = '<circle cx="%.1f" cy="%.1f" r="3" fill="%s"/>' % (self.M + 3, y + 10, PALETTE[3][1])
            s += tblock(self.M + 16, y, fl, 14, PALETTE[3][1])
            self.add(s, "label")
            y += block_h(fl, 14) + 4
        return y

    def svg(self, spec):
        bottom = self.footer(spec, self.y)
        H = int(bottom + self.M)
        body = "".join(self.out)
        defs = ['<pattern id="grid" width="26" height="26" patternUnits="userSpaceOnUse">'
                '<path d="M 26 0 L 0 0 0 26" fill="none" stroke="%s" stroke-width="1"/></pattern>' % PALETTE[1][0]]
        for t in range(1, 51):
            defs.append('<linearGradient id="g%d" x1="0" y1="0" x2="0" y2="1">'
                        '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="#FFFFFF"/>'
                        '</linearGradient>' % (t, PALETTE[t][0]))
        defs.append('<linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">'
                    '<stop offset="0" stop-color="%s"/><stop offset="0.35" stop-color="%s"/>'
                    '<stop offset="0.7" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
                    '</linearGradient>' % (PALETTE[5][1], PALETTE[10][1], PALETTE[15][1], PALETTE[20][1]))
        top = spec.get("title", "视觉辅助模块")
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
                'font-family="%s" role="img" aria-label="%s">\n<title>%s</title>\n<defs>%s</defs>\n'
                '<rect width="%d" height="%d" fill="%s"/>\n<rect width="%d" height="%d" fill="url(#grid)"/>\n'
                '<rect x="0" y="0" width="%d" height="6" fill="url(#accent)"/>\n%s\n</svg>\n'
                % (self.W, H, self.W, H, FONT, esc(top), esc(top), "".join(defs),
                   self.W, H, WHITE, self.W, H, self.W, body)), H


# ---------------------------------------------------------------- 模块渲染器
def r_layers(c, spec):
    """三层结构对照表 / 证据卡：进度轨 + 层级卡片 + 右侧矢量图示 / 依据栏。"""
    items = spec["items"]
    arrows = spec.get("arrows", [])
    note_title = spec.get("note_title")
    if spec.get("type") == "evidence" and note_title is None:
        note_title = "依据来源"
    has_note = bool(note_title) or any(i.get("note") for i in items)
    dashed = spec.get("note_dashed", True)
    note_w = spec.get("note_width", 248) if has_note else 0
    rail_w = 56
    x0 = c.M + rail_w
    card_w = c.CW - rail_w - ((note_w + 14) if has_note else 0)
    show_glyph = (not has_note) and spec.get("glyphs", True)
    glyph_w = 0
    if show_glyph:
        glyph_w = min(212, max(176, int(card_w * 0.215)))
    label_w = int(spec.get("label_width", 128))
    pad = 20
    body_w = card_w - pad * 2 - label_w - (glyph_w + 18 if show_glyph else 0)

    pre = []
    row_h = 116
    for i, it in enumerate(items):
        tag = resolve_tag(it.get("tone"), it.get("tag"))
        fg = PALETTE[tag][1]
        lines = wrap(it["text"], max(120, body_w), 21)
        lab_lines = wrap(it["label"], label_w - 6, 25)
        note_lines = wrap(it.get("note", ""), note_w - 26, 15) if has_note and it.get("note") else []
        tone = str(it.get("tone", "")).split(":")[0]
        gkind = it.get("glyph") or GLYPH_DEFAULT.get(tone) or GLYPH_CYCLE[i % len(GLYPH_CYCLE)]
        kicker = it.get("kicker") or (
            (ordinal(i) + "层") if spec.get("type") == "layers" else (ordinal(i) + "项"))
        h = max(116, block_h(lines, 21) + 44, block_h(lab_lines, 25) + 24 + 34 + 20,
                (block_h(note_lines, 15) + 26) if has_note else 0)
        row_h = max(row_h, h)
        pre.append({"tag": tag, "fg": fg, "lines": lines, "lab_lines": lab_lines,
                    "note_lines": note_lines, "glyph": gkind, "kicker": kicker,
                    "cap": it.get("figure_label") or ""})

    y = c.y + 2
    if spec.get("column_headers", True):
        hfs = 13
        s = txt(x0 + pad, y + 13, spec.get("label_header", "层级维度"), hfs, PALETTE[1][1], weight="700", ls=1)
        s += txt(x0 + pad + label_w, y + 13, spec.get("body_header", "核心对照内容"), hfs, PALETTE[1][1], weight="700", ls=1)
        if show_glyph:
            s += txt(x0 + card_w - pad - glyph_w, y + 13, spec.get("figure_header", "关联图示"), hfs,
                     PALETTE[1][1], weight="700", ls=1)
        if has_note:
            s += txt(x0 + card_w + 14 + pad, y + 13, note_title or "依据来源", hfs, PALETTE[31][1], weight="700", ls=1)
        c.add(s, "label")
        y += 26

    rc_x = c.M + 26
    gap = int(spec.get("row_gap", 46))
    centers = []
    for i, it in enumerate(items):
        p = pre[i]
        tag, fg = p["tag"], p["fg"]
        cy = y + row_h / 2
        centers.append(cy)

        # 左侧进度轨编号徽章
        c.add('<circle cx="%.1f" cy="%.1f" r="17" fill="%s" stroke="#FFFFFF" stroke-width="2.5"/>' % (rc_x, cy, fg)
              + txt(rc_x, cy + 4.6, "%02d" % (i + 1), 13, WHITE, anchor="middle", weight="700"), "node")

        s = panel(x0, y, card_w, row_h, tag, r=18, accent=True)
        # 层/项 kicker chip + 大字标签
        kw = tw(p["kicker"], 13) + 20
        total_lab_h = 24 + 10 + block_h(p["lab_lines"], 25)
        ly = y + (row_h - total_lab_h) / 2
        s += rect(x0 + pad, ly, kw, 24, PALETTE[shift_tag(tag, 2)][0], 6)
        s += txt(x0 + pad + kw / 2, ly + 16.6, p["kicker"], 13, fg, anchor="middle", weight="700")
        s += tblock(x0 + pad, ly + 34, p["lab_lines"], 25, fg, weight="700")
        # 竖分隔
        bx = x0 + pad + label_w
        s += rect(bx - 14, y + 24, 1.4, row_h - 48, PALETTE[tag][0], 0.7)
        # 核心说明
        s += tblock(bx, y + (row_h - block_h(p["lines"], 21)) / 2, p["lines"], 21, fg, weight="600")
        # 关联图示
        if show_glyph:
            gx = x0 + card_w - pad - glyph_w
            gy = y + 14
            gh = row_h - 28
            s += rect(gx, gy, glyph_w, gh, WHITE, 12, stroke=fg, sw=1, stroke_op=0.18)
            if p["cap"]:
                s += txt(gx + 12, gy + 20, p["cap"], 12, fg, weight="700")
                box = (gx + 10, gy + 26, glyph_w - 20, gh - 34)
            else:
                box = (gx + 12, gy + 10, glyph_w - 24, gh - 20)
            s += glyph(p["glyph"], box[0], box[1], box[2], box[3], tag)
        c.add(s, "node")

        # 依据来源栏
        if has_note:
            nx = x0 + card_w + 14
            nl = p["note_lines"]
            ns = rect(nx, y, note_w, row_h, gradient(31), 14, stroke=PALETTE[31][1], sw=1.3,
                      dash="6 4" if dashed else None, stroke_op=0.6)
            ns += rect(nx, y + 11, 4, row_h - 22, PALETTE[31][1], 2)
            if nl:
                ns += tblock(nx + 18, y + (row_h - block_h(nl, 15)) / 2, nl, 15, PALETTE[31][1])
            else:
                ns += txt(nx + note_w / 2 + 4, y + row_h / 2 + 5, "（待填）", 15, PALETTE[31][1], anchor="middle")
            c.add(ns, "node")

        y += row_h
        if i < len(items) - 1:
            nfg = pre[i + 1]["fg"]
            ncy = y + gap + row_h / 2
            # 进度轨连线
            c.add(path_line(rc_x, cy + 18, rc_x, ncy - 19, nfg, 2.4), "edge")
            # 中央向下箭头 + 旁注药丸
            ax = bx + max(0, body_w * 0.32)
            es = arrow(ax, y + 6, ax, y + gap - 9, nfg, sw=2.6, head=9)
            if i < len(arrows) and arrows[i]:
                ps, pw = pill(ax + 18, y + (gap - 25) / 2, arrows[i], 13, pre[i + 1]["tag"], h=25, pad=10)
                es += ps
            c.add(es, "edge")
            y += gap
    return y


def r_compare(c, spec):
    """左右两栏对比表。"""
    rows = spec["rows"]
    lt, rt = spec.get("left_title"), spec.get("right_title")
    gut = 28
    colw = (c.CW - gut) / 2
    pre = []
    for r in rows:
        ltag = resolve_tag(r.get("left_tone"), r.get("left_tag"))
        rtag = resolve_tag(r.get("right_tone"), r.get("right_tag"))
        ll = wrap(r.get("left", ""), colw - 68, 18)
        rl = wrap(r.get("right", ""), colw - 68, 18)
        pre.append((ltag, rtag, ll, rl, max(58, block_h(ll, 18) + 30, block_h(rl, 18) + 30)))
    y = c.y
    if lt or rt:
        hh = 50
        s = ""
        for k, ttl, col in ((0, lt, colw), (1, rt, colw)):
            if not ttl:
                continue
            x = c.M + k * (colw + gut)
            s += rect(x, y, col, hh, gradient(1), 12, stroke=PALETTE[1][1], sw=1, stroke_op=0.25)
            s += rect(x + 16, y + 16, 5, hh - 32, PALETTE[1][1], 2.5)
            s += txt(x + 30, y + hh / 2 + 6.5, ttl, 20, PALETTE[1][1], weight="700")
        c.add(s, "node")
        y += hh + 16
    total = sum(p[4] for p in pre) + 14 * (len(pre) - 1)
    c.add(path_line(c.M + colw + gut / 2, y, c.M + colw + gut / 2, y + total, PALETTE[1][1], 2, dash="5 5", op=0.55), "edge")
    for i, (ltag, rtag, ll, rl, h) in enumerate(pre):
        lfg, rfg = PALETTE[ltag][1], PALETTE[rtag][1]
        s = panel(c.M, y, colw, h, ltag, r=14)
        s += badge(c.M + 24, y + h / 2, 12, "%02d" % (i + 1), ltag, fs=11)
        s += tblock(c.M + 46, y + (h - block_h(ll, 18)) / 2, ll, 18, lfg, weight="600")
        s += panel(c.M + colw + gut, y, colw, h, rtag, r=14)
        s += badge(c.M + colw + gut + 24, y + h / 2, 12, "%02d" % (i + 1), rtag, fs=11)
        s += tblock(c.M + colw + gut + 46, y + (h - block_h(rl, 18)) / 2, rl, 18, rfg, weight="600")
        c.add(s, "node")
        y += h + 14
    return y - 14


def timeline_h(c, spec):
    items = spec["items"]
    n = len(items)
    slot = c.CW / n
    cw = slot - 22
    ax = c.M + int(spec.get("axis_x", 0))
    pre = []
    for it in items:
        tag = resolve_tag(it.get("tone"), it.get("tag"))
        lab = wrap(it.get("label", ""), cw - 32, 19)
        tx = wrap(it.get("text", ""), cw - 32, 15)
        h = 30 + block_h(lab, 19) + 6 + block_h(tx, 15)
        pre.append((tag, lab, tx, h))
    ups = [p[3] for i, p in enumerate(pre) if i % 2 == 0] or [0]
    dns = [p[3] for i, p in enumerate(pre) if i % 2 == 1] or [0]
    y = c.y
    y_axis = y + max(ups) + 40
    bottom = y_axis + 40 + max(dns)
    # 轴线（浅底 + 逐段语义色）
    cxs = [c.M + slot * (i + 0.5) for i in range(n)]
    axs = path_line(c.M, y_axis, c.M + c.CW, y_axis, PALETTE[1][0], 4)
    for i in range(n - 1):
        axs += path_line(cxs[i], y_axis, cxs[i + 1], y_axis, PALETTE[pre[i + 1][0]][1], 2.6, op=0.75)
    c.add(axs, "edge")
    for i, (tag, lab, tx, h) in enumerate(pre):
        fg = PALETTE[tag][1]
        cx = cxs[i]
        x = cx - cw / 2
        if i % 2 == 0:
            cy = y_axis - 34 - h
            stem = path_line(cx, y_axis - 14, cx, cy + h, fg, 2)
        else:
            cy = y_axis + 34
            stem = path_line(cx, y_axis + 14, cx, cy, fg, 2)
        s = panel(x, cy, cw, h, tag, r=14)
        s += tblock(x + 16, cy + 15, lab, 19, fg, weight="700")
        s += tblock(x + 16, cy + 15 + block_h(lab, 19) + 6, tx, 15, fg, weight="400")
        c.add(s, "node")
        c.add(stem + badge(cx, y_axis, 14, "%02d" % (i + 1), tag, fs=11), "edge")
    return bottom


def timeline_v(c, spec):
    items = spec["items"]
    ax = c.M + int(spec.get("axis_x", 150))
    tw_ = c.CW - (ax - c.M) - 34
    y = c.y
    pre = []
    for it in items:
        tag = resolve_tag(it.get("tone"), it.get("tag"))
        lab = wrap(it.get("label", ""), ax - c.M - 34, 20)
        tx = wrap(it.get("text", ""), tw_ - 32, 17)
        h = max(58, block_h(tx, 17) + 30, block_h(lab, 20) + 26)
        pre.append((tag, lab, tx, h))
    total_h = sum(p[3] for p in pre)
    # 进度线分段着色
    yy = y
    for i, (tag, lab, tx, h) in enumerate(pre):
        cy = yy + h / 2
        fg = PALETTE[tag][1]
        if i > 0:
            pcy = cy - h / 2 - pre[i - 1][3] / 2
            c.add(path_line(ax, pcy + 17, ax, cy - 17, fg, 2.6), "edge")
        c.add(badge(ax, cy, 16, "%02d" % (i + 1), tag, fs=12)
              + tblock(ax - 28, cy - block_h(lab, 20) / 2, lab, 20, fg, anchor="end", weight="700"), "label")
        s = panel(ax + 32, yy, tw_ - 32, h, tag, r=14)
        s += tblock(ax + 52, cy - block_h(tx, 17) / 2, tx, 17, fg, weight="500")
        c.add(s, "node")
        yy += h
    return yy


def r_timeline(c, spec):
    n = len(spec["items"])
    d = spec.get("direction") or ("h" if n <= 5 else "v")
    return timeline_h(c, spec) if d == "h" else timeline_v(c, spec)


def metric_row(c, y, metrics, constraint=None):
    n = len(metrics)
    gap = 20
    w = (c.CW - gap * (n - 1)) / n
    pre = []
    for m in metrics:
        tag = resolve_tag(m.get("tone"), m.get("tag"))
        lab = wrap(m["label"], w - 36, 19)
        val = wrap(m["value"], w - 36, 26) if m.get("value") else []
        note = wrap(m["note"], w - 36, 15) if m.get("note") else []
        h = 30 + block_h(lab, 19) + (6 + block_h(val, 26) if val else 0) + (6 + block_h(note, 15) if note else 0)
        pre.append((tag, lab, val, note, h))
    h = max(p[4] for p in pre)
    xs = []
    for i, (tag, lab, val, note, _) in enumerate(pre):
        fg = PALETTE[tag][1]
        x = c.M + i * (w + gap)
        xs.append(x + w / 2)
        s = panel(x, y, w, h, tag, r=14)
        # 顶部小圆点 + 标签
        s += '<circle cx="%.1f" cy="%.1f" r="4" fill="%s"/>' % (x + 20, y + 24, fg)
        yy = y + 14
        s += tblock(x + 30, yy, lab, 19, fg, weight="700")
        yy += block_h(lab, 19)
        if val:
            yy += 6
            s += tblock(x + 18, yy, val, 26, fg, weight="700")
            yy += block_h(val, 26)
        if note:
            yy += 6
            s += tblock(x + 18, yy, note, 15, fg)
        c.add(s, "node")
    y += h
    if constraint:
        y += 22
        yc = y + 10
        line = path_line(xs[0], yc, xs[-1], yc, PALETTE[31][1], 1.6, dash="6 5", op=0.7)
        pw = tw(constraint, 15) + 32
        px = (xs[0] + xs[-1]) / 2 - pw / 2
        pill_s = rect(px, yc - 14, pw, 28, WHITE, 14, stroke=PALETTE[31][1], sw=1.1, stroke_op=0.5)
        pill_s += txt((xs[0] + xs[-1]) / 2, yc + 5.4, constraint, 15, PALETTE[31][1], anchor="middle", weight="600")
        c.add(line + pill_s, "label")
        y += 38
    return y


def r_mapping(c, spec):
    """对应关系图：多条并列链路，箭头标注语义；可附指标卡。"""
    chains = spec["chains"]
    gap = spec.get("gap", 100)
    y = c.y
    for ci, ch in enumerate(chains):
        nodes = ch["nodes"]
        n = len(nodes)
        edges = ch.get("edges", [])
        nw = (c.CW - (n - 1) * gap) / n
        pre = []
        for nd in nodes:
            tag = resolve_tag(nd.get("tone"), nd.get("tag"))
            pre.append((tag, wrap(nd["label"], nw - 34, 18), wrap(nd.get("text", ""), nw - 34, 15)))
        lab_lines = [wrap(e, gap + 16, 14) for e in edges]
        lab_h = max([block_h(l, 14) for l in lab_lines] or [0])
        nh = max(node_h(p[1], p[2], 18, 15, 15) for p in pre)
        if ch.get("title"):
            ps, pw = pill(c.M, y, ch["title"], 15, 1, filled=True, h=30)
            c.add(ps, "label")
            y += 40
        cy = y + nh / 2
        for i, (tag, lab, tx) in enumerate(pre):
            x = c.M + i * (nw + gap)
            card_y = y + (nh - node_h(lab, tx, 18, 15, 15)) / 2
            s, _ = node_card(x, card_y, nw, lab, tx, tag, fs_l=18, fs_t=15, pad=15)
            c.add(s, "node")
            if i < n - 1:
                ax1, ax2 = x + nw + 6, x + nw + gap - 6
                es = arrow(ax1, cy, ax2, cy, PALETTE[1][1], sw=2.6)
                if i < len(lab_lines) and edges[i]:
                    ls = lab_lines[i]
                    es += tblock((ax1 + ax2) / 2, cy - 14 - block_h(ls, 14), ls, 14, PALETTE[1][1],
                                 anchor="middle", weight="600")
                c.add(es, "edge")
        y += nh + (38 if ci < len(chains) - 1 else 0)
    if spec.get("metrics"):
        y += 12
        c.add(path_line(c.M, y, c.M + c.CW, y, PALETTE[1][1], 1.4, dash="4 6", op=0.5), "edge")
        y += 24
        y = metric_row(c, y, spec["metrics"], spec.get("constraint"))
    return y


def r_causal_cards(c, spec):
    """因果链对照卡：每条链一张渐变卡，箭头下方标注“因为…所以…”。"""
    chains = spec["chains"]
    pad = 24
    gap = spec.get("gap", 120)
    y = c.y
    for ci, ch in enumerate(chains):
        nodes = ch["nodes"]
        n = len(nodes)
        edges = ch.get("edges", [])
        inner = c.CW - 2 * pad
        nw = (inner - (n - 1) * gap) / n
        pre = []
        for nd in nodes:
            tag = resolve_tag(nd.get("tone"), nd.get("tag"))
            pre.append((tag, wrap(nd["label"], nw - 26, 18), wrap(nd.get("text", ""), nw - 26, 15)))
        nh = max(node_h(p[1], p[2], 18, 15, 13) for p in pre)
        lab_lines = [wrap(e, gap - 8, 14) for e in edges]
        lab_h = max([block_h(l, 14) for l in lab_lines] or [0])
        title_h = 40 if (ch.get("title") or ch.get("start_type")) else 0
        ch_h = pad + title_h + nh + 14 + lab_h + pad
        c.add(panel(c.M, y, c.CW, ch_h, 1, r=18, accent=False), "node")
        yy = y + pad
        if title_h:
            ts = ""
            if ch.get("title"):
                ps, pw = pill(c.M + pad, yy - 2, ch["title"], 16, 1, filled=True, h=32)
                ts += ps
            if ch.get("start_type"):
                st = ch["start_type"]
                stag = resolve_tag(ch.get("start_tone"), None)
                w_ = tw(st, 15) + 26
                ts += rect(c.M + c.CW - pad - w_, yy - 2, w_, 32, PALETTE[stag][1], 16)
                ts += txt(c.M + c.CW - pad - w_ / 2, yy + 19.4, st, 15, WHITE, anchor="middle", weight="700")
            c.add(ts, "label")
            yy += title_h
        for i, (tag, lab, tx) in enumerate(pre):
            fg = PALETTE[tag][1]
            x = c.M + pad + i * (nw + gap)
            s, _ = node_card(x, yy, nw, lab, tx, tag, fs_l=18, fs_t=15, pad=13, r=12)
            c.add(s, "node")
            if i < n - 1:
                ax1, ax2, ay = x + nw + 6, x + nw + gap - 6, yy + nh / 2
                es = arrow(ax1, ay, ax2, ay, PALETTE[1][1], sw=2.6)
                if i < len(lab_lines) and edges[i]:
                    ls = lab_lines[i]
                    es += tblock((ax1 + ax2) / 2, yy + nh + 12, ls, 14, PALETTE[1][1],
                                 anchor="middle", weight="600")
                c.add(es, "edge")
        y += ch_h + (26 if ci < len(chains) - 1 else 0)
    return y


def r_causal_flow(c, spec):
    """因果链流程图：单链，箭头旁注；过长时蛇形折行。"""
    nodes = spec["nodes"]
    edges = spec.get("edges", [])
    n = len(nodes)
    gap = spec.get("gap", 100)
    per = max(2, min(n, int(c.CW // (250 + gap))))
    nw = min(300, (c.CW - (per - 1) * gap) / per)
    pre = []
    for nd in nodes:
        tag = resolve_tag(nd.get("tone"), nd.get("tag"))
        pre.append((tag, wrap(nd["label"], nw - 34, 19), wrap(nd.get("text", ""), nw - 34, 15)))
    nh = max(node_h(p[1], p[2], 19, 15, 16) for p in pre)
    lab_lines = [wrap(e, gap - 8, 14) for e in edges]
    lab_h = max([block_h(l, 14) for l in lab_lines] or [0])
    row_h = max(nh, 14 + lab_h + 10)
    y = c.y
    idx = 0
    row = 0
    while idx < n:
        cnt = min(per, n - idx)
        ltr = (row % 2 == 0)
        row_top = y
        for j in range(cnt):
            i = idx + j
            tag, lab, tx = pre[i]
            col = j if ltr else (cnt - 1 - j)
            x = c.M + col * (nw + gap)
            s, _ = node_card(x, row_top + (row_h - node_h(lab, tx, 19, 15, 16)) / 2,
                             nw, lab, tx, tag, fs_l=19, fs_t=15, pad=16)
            c.add(s, "node")
        for j in range(cnt - 1):
            i = idx + j
            tag = pre[i + 1][0]
            if ltr:
                x = c.M + j * (nw + gap)
                ax1, ax2 = x + nw + 6, x + nw + gap - 6
            else:
                col = cnt - 1 - j
                x = c.M + col * (nw + gap)
                ax1, ax2 = x - 6, x - gap + 6
            cy = row_top + row_h / 2
            es = arrow(ax1, cy, ax2, cy, PALETTE[1][1], sw=2.6)
            if i < len(edges) and edges[i]:
                ls = lab_lines[i]
                es += tblock((ax1 + ax2) / 2, cy - 14 - block_h(ls, 14), ls, 14, PALETTE[1][1],
                             anchor="middle", weight="600")
            c.add(es, "edge")
        idx += cnt
        if idx < n:
            last_col = (cnt - 1) if ltr else 0
            x = c.M + last_col * (nw + gap) + nw / 2
            nfg = PALETTE[pre[idx][0]][1]
            es = arrow(x, row_top + row_h + 6, x, row_top + row_h + 54, nfg, sw=2.6, head=9)
            if idx - 1 < len(edges) and edges[idx - 1]:
                es += txt(x + 16, row_top + row_h + 34, edges[idx - 1], 14, nfg, weight="600")
            c.add(es, "edge")
            y += row_h + 60
        else:
            y += row_h
        row += 1
    return y


def r_dims(c, spec):
    """多维评价卡片（默认五维）。"""
    items = spec["items"]
    cols = spec.get("cols") or (2 if len(items) <= 4 else 3)
    gap = 20
    w = (c.CW - gap * (cols - 1)) / cols
    default_tones = ["input", "process", "result", "growth", "focus"]
    y = c.y
    for r in range(0, len(items), cols):
        group = items[r:r + cols]
        pre = []
        for k, it in enumerate(group):
            tone = it.get("tone", default_tones[(r + k) % len(default_tones)])
            tag = resolve_tag(tone, it.get("tag"))
            lab = wrap(it["label"], w - 84, 18)
            tx = wrap(it["text"], w - 36, 16)
            h = 12 + 36 + 14 + block_h(tx, 16) + 16
            pre.append((tag, lab, tx, h))
        h = max(p[3] for p in pre)
        for k, (tag, lab, tx, _) in enumerate(pre):
            fg = PALETTE[tag][1]
            x = c.M + k * (w + gap)
            bg2 = PALETTE[shift_tag(tag, 2)][0]
            s = panel(x, y, w, h, tag, r=16, accent=False)
            s += rect(x + 12, y + 12, w - 24, 36, bg2, 10)
            s += badge(x + 32, y + 30, 12, "%02d" % (r + k + 1), tag, fs=11)
            s += tblock(x + 52, y + 20, lab, 18, fg, weight="700")
            s += tblock(x + 18, y + 60, tx, 16, fg)
            c.add(s, "node")
        y += h + gap
    return y - gap


def r_metric_cards(c, spec):
    return metric_row(c, c.y, spec["items"], spec.get("constraint"))


def r_method_table(c, spec):
    """方法对照表：多列表格（方法 / 作用 / 局限 / 条件 / 代价）。"""
    cols = spec["columns"]
    rows = spec["rows"]
    weights = [col.get("weight", 1) for col in cols]
    tot = sum(weights)
    ws = [c.CW * w / tot for w in weights]
    gap = 8
    y = c.y
    hh = 48
    s = ""
    x = c.M
    for col, w in zip(cols, ws):
        s += rect(x, y, w - gap, hh, gradient(1), 10, stroke=PALETTE[1][1], sw=1, stroke_op=0.3)
        s += txt(x + (w - gap) / 2, y + hh / 2 + 6.2, col["title"], 18, PALETTE[1][1], anchor="middle", weight="700")
        x += w
    c.add(s, "node")
    y += hh + 10
    for r in rows:
        tag = resolve_tag(r.get("tone", "input"), r.get("tag"))
        fg = PALETTE[tag][1]
        cells = []
        for col, w in zip(cols, ws):
            cells.append(wrap(r.get(col["key"], ""), w - gap - 32, 17))
        h = max(block_h(cl, 17) for cl in cells) + 30
        s = ""
        x = c.M
        for i, (col, w) in enumerate(zip(cols, ws)):
            if i == 0:
                s += panel(x, y, w - gap, h, tag, r=10)
            else:
                s += rect(x, y, w - gap, h, gradient(tag), 10, stroke=fg, sw=1, stroke_op=0.18)
            padx = 16 if i == 0 else 14
            s += tblock(x + padx, y + (h - block_h(cells[i], 17)) / 2, cells[i], 17, fg,
                        weight="700" if i == 0 else "400")
            x += w
        c.add(s, "node")
        y += h + 8
    return y - 8


RENDERERS = {
    "layers": r_layers,
    "evidence": r_layers,
    "compare": r_compare,
    "timeline": r_timeline,
    "mapping": r_mapping,
    "causal-cards": r_causal_cards,
    "causal-flow": r_causal_flow,
    "dims": r_dims,
    "metric-cards": r_metric_cards,
    "method-table": r_method_table,
}

DEMOS = {
    "timeline": {"type": "timeline", "title": "青蒿素的发现历程", "eyebrow": "抗疟研究逻辑 · 时间推进", "width": 1200,
                 "items": [{"label": "1967年", "text": "“523项目”启动", "tone": "input"},
                           {"label": "耐药性", "text": "氯喹疗效下降，成为核心难题", "tone": "obstacle"},
                           {"label": "提出问题", "text": "天然抗疟成分是否存在", "tone": "process"},
                           {"label": "190余次", "text": "提取失败，活性成分被高温破坏", "tone": "cost"},
                           {"label": "低温乙醚", "text": "提取成功，青蒿素获得验证", "tone": "result"}]},
    "mapping": {"type": "mapping", "title": "创新思想—方法—成果对应关系", "eyebrow": "创新逻辑 · 对应关系", "width": 1200,
                "chains": [{"title": "链路一", "nodes": [{"label": "传统医学现代化", "tone": "input"},
                                                     {"label": "文献研究与实验结合", "tone": "process"},
                                                     {"label": "青蒿素发现", "tone": "result"}],
                            "edges": ["决定", "实现"]},
                           {"title": "链路二", "nodes": [{"label": "抗药性机制突破", "tone": "obstacle"},
                                                     {"label": "低温提取技术", "tone": "process"},
                                                     {"label": "青蒿素成功分离", "tone": "result"}],
                            "edges": ["决定", "实现"]}],
                "metrics": [{"label": "纯度", "tone": "note"}, {"label": "收率", "tone": "note"},
                            {"label": "活性保留率", "tone": "note"}],
                "constraint": "三者可能相互制约"},
    "layers": {"type": "layers", "title": "三层结构对照表", "eyebrow": "抗疟研究逻辑 · 递进解析", "width": 1200,
               "arrows": ["现象→机制 · 探明诱因", "机制→方向 · 研发转向"],
               "items": [{"label": "现象", "text": "疟疾流行、常规药物疗效下降", "tone": "input",
                          "glyph": "trend", "figure_label": "常规药效趋势"},
                         {"label": "机制", "text": "疟原虫对氯喹等药物产生耐药性", "tone": "process",
                          "glyph": "network", "figure_label": "产生耐药屏障"},
                         {"label": "方向", "text": "寻找作用方式不同的新型抗疟成分", "tone": "result",
                          "glyph": "target", "figure_label": "全新作用靶点"}]},
    "evidence": {"type": "evidence", "title": "证据卡", "eyebrow": "证据核查 · 可信度", "width": 1200,
                 "note_title": "依据来源",
                 "items": [{"label": "现象", "text": "氯喹疗效下降（可观察）", "tone": "input"},
                           {"label": "解释", "text": "疟原虫产生耐药性（需实验与流行病学支持）", "tone": "process"},
                           {"label": "结果", "text": "青蒿素验证有效（需药效与临床数据）", "tone": "result"}]},
    "compare": {"type": "compare", "title": "研究问题与研究方法", "eyebrow": "二元对照 · 结构解析", "width": 1200,
                "left_title": "研究问题：要解决什么", "right_title": "研究方法：怎么做",
                "rows": [{"left": "如何突破耐药性", "right": "文献溯源", "left_tone": "input", "right_tone": "process"},
                         {"left": "寻找新型抗疟药物", "right": "中草药筛选、低温乙醚提取、药效与临床验证",
                          "left_tone": "input", "right_tone": "process"}]},
    "causal-cards": {"type": "causal-cards", "title": "两条因果链对照", "eyebrow": "双链对照 · 因果解析", "width": 1200,
                     "chains": [{"title": "链A", "start_type": "思想起点", "start_tone": "input",
                                 "nodes": [{"label": "传统医学现代化", "tone": "input"},
                                           {"label": "古籍线索", "tone": "process"},
                                           {"label": "实验筛选验证", "tone": "process"},
                                           {"label": "青蒿素发现", "tone": "result"}],
                                 "edges": ["因为有古籍记载", "所以据此筛选", "所以得以发现"]},
                                {"title": "链B", "start_type": "障碍起点", "start_tone": "obstacle",
                                 "nodes": [{"label": "传统药物耐药", "tone": "obstacle"},
                                           {"label": "高温破坏活性成分", "tone": "cost"},
                                           {"label": "低温乙醚提取", "tone": "process"},
                                           {"label": "青蒿素成功分离", "tone": "result"}],
                                 "edges": ["因为耐药", "所以改低温", "所以成功分离"]}]},
    "causal-flow": {"type": "causal-flow", "title": "因果链流程图", "eyebrow": "因果推演 · 完整链路", "width": 1200,
                    "nodes": [{"label": "氯喹失效", "tone": "obstacle"}, {"label": "疟原虫耐药", "tone": "obstacle"},
                              {"label": "需要机制不同的新药", "tone": "input"}, {"label": "古籍提供青蒿线索", "tone": "process"},
                              {"label": "实验筛选与药效验证", "tone": "process"},
                              {"label": "高温破坏活性成分", "tone": "cost"}, {"label": "低温乙醚提取", "tone": "process"},
                              {"label": "青蒿素", "tone": "result"}],
                    "edges": ["因为失效", "所以", "所以转向古籍", "所以开展实验", "但是", "所以改低温", "所以得到"]},
    "dims": {"type": "dims", "title": "创新力五维评价", "eyebrow": "多维评价 · 证据支撑", "width": 1200,
             "items": [{"label": "原创性", "text": "聚焦被忽视疾病，传统医学与现代化学结合"},
                       {"label": "方法创新性", "text": "文献考证 + 低温乙醚提取"},
                       {"label": "系统性", "text": "资源发现→活性筛选→药物提取→机制研究→药效测试→产业转化→全球部署"},
                       {"label": "跨学科性", "text": "中医药学、植物学、药理学、化学、生物学"},
                       {"label": "前瞻性", "text": "WHO 列为一线用药，启发天然产物药物研究"}]},
    "metric-cards": {"type": "metric-cards", "title": "关键指标", "eyebrow": "指标解析 · 约束关系", "width": 1200,
                     "items": [{"label": "纯度", "note": "越高越好", "tone": "note"},
                               {"label": "收率", "note": "受提取条件限制", "tone": "note"},
                               {"label": "活性保留率", "note": "低温是关键", "tone": "note"}],
                     "constraint": "三者可能相互制约"},
    "method-table": {"type": "method-table", "title": "方法对照表", "eyebrow": "方法对照 · 取舍依据", "width": 1200,
                     "columns": [{"key": "m", "title": "方法", "weight": 0.8}, {"key": "role", "title": "作用"},
                                 {"key": "limit", "title": "局限 / 条件"}, {"key": "cost", "title": "代价"}],
                     "rows": [{"m": "文献溯源", "role": "提供线索", "limit": "不能替代验证", "tone": "input"},
                              {"m": "实验筛选与药效验证", "role": "确认有效", "limit": "需要对照与判定标准", "tone": "process"},
                              {"m": "低温乙醚提取", "role": "保住活性成分", "limit": "低温与溶剂选择", "cost": "效率与安全",
                               "tone": "result"}]},
}


def render(spec):
    t = spec.get("type")
    if t not in RENDERERS:
        raise SystemExit("未知模块类型: %s（可用: %s）" % (t, ", ".join(RENDERERS)))
    c = Ctx(spec)
    c.header(spec)
    c.y = RENDERERS[t](c, spec)
    return c.svg(spec)


HTML_TPL = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(title)s</title>
<style>
  body{margin:0;background:#fff;font-family:%(font)s}
  .wrap{max-width:%(w)dpx;margin:0 auto;padding:24px}
  svg{width:100%%;height:auto;display:block}
  .k-node,.k-edge,.k-label{opacity:0;animation:rise .5s cubic-bezier(.22,1,.36,1) both;
    animation-delay:calc(.15s + var(--i) * %(gap).3fs)}
  @keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
  @media (prefers-reduced-motion:reduce){.k-node,.k-edge,.k-label{opacity:1;animation:none}}
  @media print{.k-node,.k-edge,.k-label{opacity:1;animation:none}}
</style></head>
<body><div class="wrap">
%(svg)s
</div></body></html>
"""


def to_html(spec, svg, steps):
    gap = min(0.45, 7.0 / max(steps, 1))
    return HTML_TPL % {"title": esc(spec.get("title", "视觉辅助模块")), "font": FONT,
                       "w": int(spec.get("width", 1200)), "gap": gap, "svg": svg}


def main():
    ap = argparse.ArgumentParser(description="视觉辅助模块 spec → 轻量 SVG / HTML")
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--html", action="store_true", help="输出单文件 HTML（按阅读顺序渐进显现）")
    ap.add_argument("--list-types", action="store_true")
    ap.add_argument("--demo")
    a = ap.parse_args()
    if a.list_types:
        print("\n".join(RENDERERS))
        return
    if a.demo:
        print(json.dumps(DEMOS[a.demo], ensure_ascii=False, indent=2))
        return
    if not a.spec:
        ap.print_help()
        return
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    svg, _ = render(spec)
    if a.html:
        out = to_html(spec, svg, svg.count('class="k-'))
        ext = ".html"
    else:
        out, ext = svg, ".svg"
    path = a.out or (a.spec.rsplit(".", 1)[0] + ext)
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    print("已生成 %s（%d 步，%d 字节）" % (path, svg.count('class="k-'), len(out.encode("utf-8"))))


if __name__ == "__main__":
    main()
