# -*- coding: utf-8 -*-
"""
primitives.py —— 基础图元

全部图元只做两件事：按 token 画、按给定盒子排。不含任何版式决策。
文字宽度估算沿用原引擎口径（中文 1.0em、ASCII 0.56em），保证 lint 结果可比。
"""

import html
import math

from . import palette as P


# ---------------------------------------------------------------- 文本度量
def tw(s, fs):
    """估算文本宽度（中文 1.0em，ASCII 0.56em）。"""
    return sum(fs if ord(ch) > 0x2E7F else fs * 0.56 for ch in str(s))


def wrap(s, maxw, fs):
    """按宽度折行；标点不落行首，并避免末行只剩 1–2 个字（孤字）。"""
    out = []
    for para in str(s).split("\n"):
        cur = ""
        lines = []
        for ch in para:
            if cur and tw(cur + ch, fs) > maxw and ch not in "，。、；：！？）》」』】%":
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        lines.append(cur)
        out.extend(_avoid_orphan(lines, maxw, fs))
    return out or [""]


def _avoid_orphan(lines, maxw, fs):
    """末行过短时，从上一行借字，让两行长度更均衡。"""
    if len(lines) < 2:
        return lines
    last, prev = lines[-1], lines[-2]
    if len(last) > 2 or not prev:
        return lines
    # 末行只有 1–2 字：从上一行末尾挪字过来，直到末行不少于 3 字
    guard = 0
    while len(last) < 3 and len(prev) > 2 and guard < 8:
        prev, last = prev[:-1], prev[-1] + last
        guard += 1
    if tw(last, fs) > maxw:
        return lines
    return lines[:-2] + [prev, last]


def esc(s):
    return html.escape(str(s), quote=True)


def block_h(lines, fs, lh=1.5):
    return len(lines) * fs * lh


# ---------------------------------------------------------------- 文本
def txt(x, y, s, fs, fill, anchor="start", weight="400", opacity=None, ls=None):
    extra = ""
    if opacity is not None:
        extra += ' fill-opacity="%s"' % opacity
    if ls:
        extra += ' letter-spacing="%.2f"' % ls
    return ('<text x="%.2f" y="%.2f" font-size="%s" fill="%s" text-anchor="%s" '
            'font-weight="%s"%s>%s</text>' % (x, y, fs, fill, anchor, weight, extra, esc(s)))


def tblock(x, y, lines, fs, fill, anchor="start", weight="400", lh=1.5):
    return "".join(txt(x, y + fs * 0.92 + i * fs * lh, l, fs, fill, anchor, weight)
                   for i, l in enumerate(lines))


# ---------------------------------------------------------------- 形状
def rect(x, y, w, h, fill, r=0, stroke=None, sw=1.0, dash=None, stroke_op=None,
         opacity=None, fill_op=None):
    s = ('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%s" fill="%s"'
         % (x, y, w, h, r, fill))
    if fill_op is not None:
        s += ' fill-opacity="%s"' % fill_op
    if stroke:
        s += ' stroke="%s" stroke-width="%s"' % (stroke, sw)
        if stroke_op is not None:
            s += ' stroke-opacity="%s"' % stroke_op
        if dash:
            s += ' stroke-dasharray="%s"' % dash
    if opacity is not None:
        s += ' opacity="%s"' % opacity
    return s + "/>"


def circle(cx, cy, r, fill, stroke=None, sw=1.0, stroke_op=None, fill_op=None):
    s = '<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s"' % (cx, cy, r, fill)
    if fill_op is not None:
        s += ' fill-opacity="%s"' % fill_op
    if stroke:
        s += ' stroke="%s" stroke-width="%s"' % (stroke, sw)
        if stroke_op is not None:
            s += ' stroke-opacity="%s"' % stroke_op
    return s + "/>"


def path_line(x1, y1, x2, y2, color, sw=1.5, dash=None, op=None, cap="round"):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    o = ' stroke-opacity="%s"' % op if op is not None else ""
    return ('<path d="M %.2f %.2f L %.2f %.2f" fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linecap="%s"%s%s/>' % (x1, y1, x2, y2, color, sw, cap, d, o))


def hline(x1, y, x2, color, sw=1.5, dash=None, op=None):
    return path_line(x1, y, x2, y, color, sw, dash, op)


def vline(x, y1, y2, color, sw=1.5, dash=None, op=None):
    return path_line(x, y1, x, y2, color, sw, dash, op)


def polyline(pts, color, sw=1.5, dash=None, op=None, close=False, fill=None, fill_op=None):
    d = "M " + " L ".join("%.2f %.2f" % p for p in pts)
    if close:
        d += " Z"
    s = '<path d="%s" fill="%s"' % (d, fill or "none")
    if fill and fill_op is not None:
        s += ' fill-opacity="%s"' % fill_op
    s += ' stroke="%s" stroke-width="%s" stroke-linejoin="round" stroke-linecap="round"' % (color, sw)
    if dash:
        s += ' stroke-dasharray="%s"' % dash
    if op is not None:
        s += ' stroke-opacity="%s"' % op
    return s + "/>"


# ---------------------------------------------------------------- 箭头
def arrow(x1, y1, x2, y2, color, sw=1.8, head=9, style="solid", bg="#FFFFFF"):
    """style: solid 实心箭头 / thin 细线小箭头 / hollow 空心箭头 / bold 粗线圆头箭头。"""
    ang = math.atan2(y2 - y1, x2 - x1)
    sw = float(sw)
    if style == "thin":
        sw = max(1.0, sw * 0.75)
    elif style == "bold":
        sw = sw * 1.35
    bx, by = x2 - head * math.cos(ang), y2 - head * math.sin(ang)
    a1, a2 = ang + math.radians(152), ang - math.radians(152)
    p1 = (x2 + head * math.cos(a1), y2 + head * math.sin(a1))
    p2 = (x2 + head * math.cos(a2), y2 + head * math.sin(a2))
    dash = ' stroke-dasharray="5 4"' if style == "hollow" else ""
    line = ('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="%.2f" '
            'stroke-linecap="round"%s/>' % (x1, y1, bx, by, color, sw, dash))
    if style == "hollow":
        tri = ('<polygon points="%.2f,%.2f %.2f,%.2f %.2f,%.2f" fill="%s" stroke="%s" '
               'stroke-width="%.2f" stroke-linejoin="round"/>'
               % (x2, y2, p1[0], p1[1], p2[0], p2[1], bg, color, max(1.0, sw * 0.7)))
    else:
        tri = ('<polygon points="%.2f,%.2f %.2f,%.2f %.2f,%.2f" fill="%s"/>'
               % (x2, y2, p1[0], p1[1], p2[0], p2[1], color))
    return line + tri


# ---------------------------------------------------------------- 语义色（明暗自适应）
def sem(tk, tag, shift=0):
    """语义色按主题明暗取用。返回的底色都是**不透明**色，可直接用于对比度校验。

    浅色主题：沿用 50 色卡的成对定义（浅底 + 深字）。
    深色主题：**同一色相，明度极点翻转** ——
      * ink / accent 由该色卡的**深前景色**经 HSV 提亮得到（palette.tint_for_dark），
        只动 S / V、不动 H，10 个色系在深底上依然彼此可辨；
      * fill 由深前景色按低比例压进主题表面色，得到"同色相的暗底"。
    语义槽位到色系的映射（palette.TONES）不变，因此语义不会漂移；翻转的只有明度极点。

    返回 dict：fill（卡片底）、ink（文字）、accent / accent_op（描边、轴线、徽章）、
    chip（同色系色块底）、tag（实际标签号）。
    """
    t = P.shift_tag(tag, shift) if shift else tag
    bg, fg = P.PALETTE[t]
    if tk.is_dark():
        surf = tk.c("surface")
        ink = P.tint_for_dark(fg)
        return {"fill": P.mix(fg, surf, 0.17), "ink": ink,
                "accent": ink, "accent_op": 0.60,
                "chip": P.mix(fg, surf, 0.30), "tag": t}
    return {"fill": bg, "ink": fg, "accent": fg, "accent_op": 0.42, "chip": bg, "tag": t}


def sem_ink(tk, tag, shift=0):
    """语义前景色：在当前主题底色上必须可读（文字 / 描边 / 徽章填充）。"""
    return sem(tk, tag, shift)["ink"]


def sem_fill(tk, tag, shift=0):
    """语义底色：画在主题表面色上的不透明色块。"""
    return sem(tk, tag, shift)["fill"]


# ---------------------------------------------------------------- 卡片
def semantic_card(x, y, w, h, tag, tk, style=None, ink=None):
    """带语义色的卡片。style 缺省取主题卡样式。

    语义色的用法在任何主题下都一致：色系由 tag 决定，主题只决定明度极点与
    "边框 / 顶线 / 底线 / 内框"这些结构件怎么画，不改变语义配色。
    """
    d = sem(tk, tag)
    fill, fg, aop = d["fill"], d["accent"], d["accent_op"]
    style = style or tk.card_style()
    r = tk.radius("card")
    lw = tk.lw()
    ink = ink or d["ink"]
    dark = tk.is_dark()
    s = ""
    if style in ("outlined", "outlined-translucent", "outlined-framed"):
        if style == "outlined-translucent":
            # 先铺主题表面色，再叠一层语义色相底
            s += rect(x, y, w, h, tk.c("surface"), r, fill_op=None if dark else 0.9)
            s += rect(x, y, w, h, fill, r)
            s += rect(x, y, w, h, "none", r, stroke=fg, sw=lw, stroke_op=aop)
        else:
            s += rect(x, y, w, h, fill, r, stroke=fg, sw=lw, stroke_op=aop)
        if style == "outlined-framed":
            inset = tk.pad(0.5)
            s += rect(x + inset, y + inset, w - 2 * inset, h - 2 * inset, "none",
                      max(0, r - inset), stroke=fg, sw=max(0.6, lw * 0.5), stroke_op=aop * 0.55)
    elif style == "filled":
        s += rect(x, y, w, h, fill, r)
    elif style == "top-rule":
        s += rect(x, y, w, h, fill, 0)
        s += rect(x, y, w, max(2.0, lw * 1.6), fg, 0, opacity=min(1.0, aop + 0.35) if dark else None)
    elif style == "under-line":
        s += rect(x, y, w, h, fill, 0)
        s += rect(x, y + h - max(1.6, lw * 1.2), w, max(1.6, lw * 1.2), fg, 0,
                  opacity=min(1.0, aop + 0.2) if dark else 0.55)
    else:
        s += rect(x, y, w, h, fill, r, stroke=fg, sw=lw, stroke_op=aop)
    return s, ink


def neutral_card(x, y, w, h, tk, style=None):
    """无语义的容器卡（骨架、页眉、图例底）。"""
    style = style or tk.card_style()
    r = tk.radius("card")
    lw = tk.lw()
    s = ""
    if style in ("outlined", "outlined-translucent", "outlined-framed"):
        s += rect(x, y, w, h, tk.c("surface"), r, stroke=tk.c("line"), sw=lw)
    elif style == "filled":
        s += rect(x, y, w, h, tk.c("surface"), r)
    elif style == "top-rule":
        s += rect(x, y, w, h, tk.c("surface"), 0)
        s += rect(x, y, w, max(2.0, lw * 1.6), tk.c("lineStrong"), 0)
    elif style == "under-line":
        s += rect(x, y, w, h, tk.c("surface"), 0)
        s += rect(x, y + h - max(1.6, lw * 1.2), w, max(1.6, lw * 1.2), tk.c("line"), 0)
    else:
        s += rect(x, y, w, h, tk.c("surface"), r, stroke=tk.c("line"), sw=lw)
    return s


# ---------------------------------------------------------------- 小部件
def chip(x, y, w, h, bg, fg, text, fs, weight="700", r=4, pad=8, fill_op=None):
    lines = wrap(text, max(8, w - 2 * pad), fs)
    return (rect(x, y, w, h, bg, r, fill_op=fill_op)
            + tblock(x + w / 2, y + (h - block_h(lines, fs)) / 2, lines, fs, fg,
                     anchor="middle", weight=weight))


def pill(x, y, text, fs, bg, fg, stroke=None, h=None, pad=10, weight="700", dot=None,
         fill_op=None, stroke_op=0.45):
    """药丸标签，返回 (svg, 宽度)。"""
    h = h or round(fs * 2.0, 2)
    w = tw(text, fs) + 2 * pad + (fs * 0.9 if dot else 0)
    r = h / 2 if h < 900 else 999
    s = rect(x, y, w, h, bg, r, stroke=stroke, sw=1.0,
             stroke_op=stroke_op if stroke else None, fill_op=fill_op)
    tx = x + pad
    if dot:
        s += circle(tx + fs * 0.28, y + h / 2, max(2.4, fs * 0.22), dot)
        tx += fs * 0.9
    s += txt(tx, y + h / 2 + fs * 0.36, text, fs, fg, weight=weight)
    return s, w


def sem_pill(x, y, text, fs, tk, tag, h=None, pad=10, weight="700", shift=0, dot=True):
    """语义药丸：明暗主题自动取色。返回 (svg, 宽度)。"""
    d = sem(tk, tag, shift)
    return pill(x, y, text, fs, d["chip"], d["ink"], stroke=d["accent"], h=h, pad=pad,
                weight=weight, dot=d["accent"] if dot else None,
                stroke_op=d["accent_op"])


def sem_chip(x, y, w, h, text, fs, tk, tag, shift=0, weight="700", r=None, pad=8):
    """语义色块：明暗主题自动取色。"""
    d = sem(tk, tag, shift)
    return chip(x, y, w, h, d["chip"], d["ink"], text, fs, weight=weight,
                r=tk.radius("chip") if r is None else r, pad=pad)


def badge(cx, cy, r, label, fg, bg, style="circle", fs=None):
    """编号徽章。style: circle / circle-lg / square / rounded-square / ring / cn-num"""
    fs = fs or max(10.0, round(r * 0.86, 2))
    s = ""
    if style in ("square", "rounded-square"):
        rr = 0 if style == "square" else r * 0.36
        s += rect(cx - r, cy - r, 2 * r, 2 * r, fg, rr)
        s += txt(cx, cy + fs * 0.36, label, fs, bg, anchor="middle", weight="700")
    elif style == "ring":
        s += circle(cx, cy, r, bg, stroke=fg, sw=max(1.2, r * 0.14))
        s += txt(cx, cy + fs * 0.36, label, fs, fg, anchor="middle", weight="700")
    else:
        s += circle(cx, cy, r, fg)
        s += txt(cx, cy + fs * 0.36, label, fs, bg, anchor="middle", weight="700")
    return s
