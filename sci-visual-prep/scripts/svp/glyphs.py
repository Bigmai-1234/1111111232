# -*- coding: utf-8 -*-
"""
glyphs.py —— 矢量示意图库

每个 glyph 是一个"不承担数据"的示意小图：只用当前语义色系的深/浅色与主题底色。
**示意图不得伪装成数据图**——凡是需要忠实呈现数值的，交给 components.chart。

未知 kind 直接报错（不再静默落到默认图形），避免 spec 写错却渲染出错误图形。
"""

import math

from . import palette as P
from .primitives import circle, path_line, polyline, rect, sem


def _ctx(x, y, w, h, tag, tk):
    """示意图的取色上下文。

    浅色主题：fg=深前景、bg=浅底（沿用 50 色卡成对定义）。
    深色主题：fg 翻成浅色，bg 压成"同色相暗底"（palette.mix），保证线条与填充在深底上可读。
    色系始终由 tag 决定，语义不漂移。
    """
    d1 = sem(tk, tag)
    d2 = sem(tk, tag, 2)
    if tk.is_dark():
        fg2 = P.tint_for_dark(P.PALETTE[P.shift_tag(tag, 2)][1], v=0.70, s=0.34)
    else:
        fg2 = P.PALETTE[P.shift_tag(tag, 2)][1]
    paper = tk.c("surface")
    sw = tk.glyph_stroke()
    return {"x": x, "y": y, "w": w, "h": h,
            "fg": d1["ink"], "bg": d1["fill"], "bg2": d2["fill"], "fg2": fg2,
            "paper": paper, "sw": sw,
            "P": lambda px, py: (x + px * w, y + py * h)}


# ---------------------------------------------------------------- 通用类
def g_trend(c):
    """趋势曲线（示意，非数据）。"""
    ax, ay = c["P"](0.12, 0.84)
    tx, ty = c["P"](0.90, 0.18)
    s = ('<path d="M %.2f %.2f L %.2f %.2f M %.2f %.2f L %.2f %.2f" stroke="%s" '
         'stroke-width="%.2f" stroke-linecap="round" fill="none" stroke-opacity="0.4"/>'
         % (ax, ty, ax, ay, ax, ay, tx, ay, c["fg"], c["sw"]))
    pts = [c["P"](0.20, 0.46), c["P"](0.38, 0.40), c["P"](0.54, 0.56),
           c["P"](0.70, 0.64), c["P"](0.86, 0.76)]
    s += polyline(pts, c["fg"], c["sw"], close=True, fill=c["bg2"], fill_op=0.85)
    s += polyline(pts, c["fg"], c["sw"] * 1.6)
    s += circle(pts[-1][0], pts[-1][1], 8 * c["sw"], c["paper"], stroke=c["fg"], sw=c["sw"] * 1.2)
    s += circle(pts[-1][0], pts[-1][1], 3.4 * c["sw"], c["fg"])
    return s


def g_bars(c):
    """柱状示意（装饰性，数值无意义）。"""
    base_y = c["P"](0, 0.84)[1]
    hs = [0.46, 0.36, 0.27, 0.18]
    ops = [1.0, 0.78, 0.58, 0.42]
    tops = []
    s = ""
    for i, (hh, op) in enumerate(zip(hs, ops)):
        bx = c["x"] + (0.18 + i * 0.17) * c["w"]
        bw = 0.11 * c["w"]
        ty = base_y - hh * c["h"]
        tops.append((bx + bw / 2, ty))
        s += rect(bx, ty, bw, base_y - ty, c["fg"], 3 * c["sw"], opacity=op)
    s += polyline(tops, c["fg2"], c["sw"], dash="4 3")
    s += path_line(c["P"](0.12, 0.84)[0], base_y, c["P"](0.90, 0.84)[0], base_y,
                   c["fg"], c["sw"], op=0.4)
    return s


def g_network(c):
    """机制网络：两个节点 + 一条调控边。"""
    cx, cy = c["P"](0.22, 0.50)
    r = min(c["w"], c["h"]) * 0.17
    hexp = [(cx + r * math.cos(math.radians(60 * k - 30)),
             cy + r * math.sin(math.radians(60 * k - 30))) for k in range(6)]
    s = polyline(hexp, c["fg"], c["sw"] * 1.3, close=True, fill=c["bg2"])
    ex, ey = c["P"](0.78, 0.50)
    rx, ry = 0.20 * c["w"], 0.22 * c["h"]
    s += ('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s" stroke="%s" '
          'stroke-width="%.2f"/>' % (ex, ey, rx, ry, c["bg"], c["fg"], c["sw"] * 1.2))
    s += circle(ex, ey, min(rx, ry) * 0.28, c["fg"])
    s += ('<path d="M %.2f %.2f C %.2f %.2f, %.2f %.2f, %.2f %.2f" fill="none" stroke="%s" '
          'stroke-width="%.2f" stroke-dasharray="5 4"/>'
          % (cx + r + 4, cy, c["P"](0.45, 0.30)[0], c["P"](0.45, 0.30)[1],
             c["P"](0.50, 0.66)[0], c["P"](0.50, 0.66)[1], ex - rx - 4, ey,
             c["fg2"], c["sw"] * 1.2))
    s += ('<polygon points="%.2f,%.2f %.2f,%.2f %.2f,%.2f" fill="%s"/>'
          % (ex - rx, ey, ex - rx - 9, ey - 4.5, ex - rx - 9, ey + 4.5, c["fg2"]))
    return s


def g_target(c):
    """靶点 / 聚焦。"""
    sx, sy = c["P"](0.18, 0.50)
    s = rect(sx - 0.08 * c["w"], sy - 0.09 * c["h"], 0.16 * c["w"], 0.18 * c["h"],
             c["bg2"], 4 * c["sw"], stroke=c["fg"], sw=c["sw"])
    tx, ty = c["P"](0.78, 0.50)
    r = min(c["w"] * 0.16, c["h"] * 0.30)
    s += circle(tx, ty, r, c["bg"], stroke=c["fg"], sw=c["sw"])
    s += circle(tx, ty, r * 0.55, "none", stroke=c["fg"], sw=c["sw"], stroke_op=0.55)
    s += circle(tx, ty, max(2.6, r * 0.22), c["fg"])
    s += ('<path d="M %.2f %.2f C %.2f %.2f, %.2f %.2f, %.2f %.2f" fill="none" stroke="%s" '
          'stroke-width="%.2f" stroke-dasharray="5 4"/>'
          % (sx + 0.09 * c["w"], sy, c["P"](0.42, 0.25)[0], c["P"](0.42, 0.25)[1],
             c["P"](0.52, 0.75)[0], c["P"](0.52, 0.75)[1], tx - r - 4, ty, c["fg2"], c["sw"] * 1.2))
    return s


def g_flask(c):
    """实验 / 提取。"""
    cx = c["x"] + 0.42 * c["w"]
    top_y = c["y"] + 0.16 * c["h"]
    bot_y = c["y"] + 0.82 * c["h"]
    neck, body = 0.075 * c["w"], 0.20 * c["w"]
    s = ('<path d="M %.2f %.2f L %.2f %.2f L %.2f %.2f Q %.2f %.2f %.2f %.2f L %.2f %.2f '
         'Q %.2f %.2f %.2f %.2f L %.2f %.2f Z" fill="%s" stroke="%s" stroke-width="%.2f" '
         'stroke-linejoin="round"/>'
         % (cx - neck, top_y, cx + neck, top_y, cx + neck, c["y"] + 0.40 * c["h"],
            cx + neck + 6, c["y"] + 0.48 * c["h"], cx + body, bot_y,
            cx - body, bot_y, cx - neck - 6, c["y"] + 0.48 * c["h"], cx - neck, c["y"] + 0.40 * c["h"],
            cx - neck, top_y, c["paper"], c["fg"], c["sw"] * 1.3))
    s += ('<path d="M %.2f %.2f Q %.2f %.2f %.2f %.2f L %.2f %.2f Q %.2f %.2f %.2f %.2f Z" '
          'fill="%s" fill-opacity="0.9"/>'
          % (cx - body * 0.86, c["y"] + 0.62 * c["h"], cx, c["y"] + 0.56 * c["h"],
             cx + body * 0.86, c["y"] + 0.62 * c["h"], cx + body * 0.72, bot_y - 4,
             cx, bot_y - 1, cx - body * 0.72, bot_y - 4, c["bg2"]))
    s += circle(cx + 0.03 * c["w"], c["y"] + 0.52 * c["h"], 3 * c["sw"], c["fg"])
    s += circle(cx - 0.03 * c["w"], c["y"] + 0.44 * c["h"], 2.2 * c["sw"], c["fg"], fill_op=0.7)
    s += path_line(cx + 0.04 * c["w"], c["y"] + 0.30 * c["h"], cx + 0.28 * c["w"],
                   c["y"] + 0.30 * c["h"], c["fg2"], c["sw"] * 1.2, dash="4 3")
    s += circle(c["x"] + 0.82 * c["w"], c["y"] + 0.30 * c["h"], 4 * c["sw"], c["fg2"])
    return s


def g_cycle(c):
    """循环 / 迭代。"""
    cx, cy = c["P"](0.5, 0.5)
    r = min(c["w"] * 0.26, c["h"] * 0.32)
    s = circle(cx, cy, r, "none", stroke=c["fg2"], sw=c["sw"], stroke_op=0.9)
    a1, a2 = math.radians(-60), math.radians(210)
    sx, sy = cx + r * math.cos(a1), cy + r * math.sin(a1)
    ex, ey = cx + r * math.cos(a2), cy + r * math.sin(a2)
    s += ('<path d="M %.2f %.2f A %.2f %.2f 0 1 1 %.2f %.2f" fill="none" stroke="%s" '
          'stroke-width="%.2f" stroke-linecap="round"/>' % (sx, sy, r, r, ex, ey, c["fg"], c["sw"] * 1.4))
    s += ('<polygon points="%.2f,%.2f %.2f,%.2f %.2f,%.2f" fill="%s"/>'
          % (ex + 8, ey + 2, ex - 4, ey - 6, ex - 1, ey + 7, c["fg"]))
    for a in (-60, 60, 180):
        px, py = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
        s += circle(px, py, 4.2 * c["sw"], c["paper"], stroke=c["fg"], sw=c["sw"] * 1.2)
    return s


def g_book(c):
    """文献 / 古籍（摊开的书）。"""
    p = c["P"]
    s = ('<path d="M %.2f %.2f Q %.2f %.2f %.2f %.2f Q %.2f %.2f %.2f %.2f '
         'L %.2f %.2f Q %.2f %.2f %.2f %.2f Q %.2f %.2f %.2f %.2f Z" fill="%s" '
         'stroke="%s" stroke-width="%.2f" stroke-linejoin="round"/>'
         % (p(0.10, 0.30)[0], p(0.10, 0.30)[1],
            p(0.26, 0.24)[0], p(0.26, 0.24)[1], p(0.50, 0.34)[0], p(0.50, 0.34)[1],
            p(0.74, 0.24)[0], p(0.74, 0.24)[1], p(0.90, 0.30)[0], p(0.90, 0.30)[1],
            p(0.90, 0.78)[0], p(0.90, 0.78)[1],
            p(0.74, 0.70)[0], p(0.74, 0.70)[1], p(0.50, 0.80)[0], p(0.50, 0.80)[1],
            p(0.26, 0.70)[0], p(0.26, 0.70)[1], p(0.10, 0.78)[0], p(0.10, 0.78)[1],
            c["bg"], c["fg"], c["sw"] * 1.2))
    s += path_line(p(0.50, 0.36)[0], p(0.50, 0.36)[1], p(0.50, 0.78)[0], p(0.50, 0.78)[1],
                   c["fg"], c["sw"])
    s += path_line(p(0.18, 0.42)[0], p(0.18, 0.42)[1], p(0.40, 0.46)[0], p(0.40, 0.46)[1],
                   c["fg2"], c["sw"])
    s += path_line(p(0.18, 0.54)[0], p(0.18, 0.54)[1], p(0.40, 0.58)[0], p(0.40, 0.58)[1],
                   c["fg2"], c["sw"])
    s += path_line(p(0.60, 0.46)[0], p(0.60, 0.46)[1], p(0.82, 0.42)[0], p(0.82, 0.42)[1],
                   c["fg2"], c["sw"])
    s += path_line(p(0.60, 0.58)[0], p(0.60, 0.58)[1], p(0.82, 0.54)[0], p(0.82, 0.54)[1],
                   c["fg2"], c["sw"])
    return s


def g_layers(c):
    """分层结构（三层叠放）。"""
    cx = c["x"] + c["w"] * 0.5
    s = ""
    for k, op in enumerate((0.35, 0.65, 1.0)):
        cy = c["y"] + (0.34 + k * 0.17) * c["h"]
        pts = [(cx, cy - 0.13 * c["h"]), (cx + 0.28 * c["w"], cy),
               (cx, cy + 0.13 * c["h"]), (cx - 0.28 * c["w"], cy)]
        s += polyline(pts, c["fg"], c["sw"], close=True,
                      fill=c["bg2"] if k < 2 else c["fg"], fill_op=op)
    return s


# ---------------------------------------------------------------- 新增：学科示意
def g_cell(c):
    """细胞 / 膜结构：双层膜 + 细胞核 + 器室。"""
    cx, cy = c["P"](0.5, 0.5)
    rx, ry = 0.36 * c["w"], 0.40 * c["h"]
    s = ('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s" stroke="%s" '
         'stroke-width="%.2f"/>' % (cx, cy, rx, ry, c["bg"], c["fg"], c["sw"] * 1.4))
    s += ('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="none" stroke="%s" '
          'stroke-width="%.2f" stroke-opacity="0.45"/>'
          % (cx, cy, rx * 0.86, ry * 0.86, c["fg"], c["sw"]))
    s += circle(cx - rx * 0.18, cy - ry * 0.10, min(rx, ry) * 0.30, c["bg2"],
                stroke=c["fg"], sw=c["sw"] * 1.2)
    s += circle(cx - rx * 0.18, cy - ry * 0.10, min(rx, ry) * 0.11, c["fg"])
    for (px, py, r) in ((0.30, 0.68, 0.10), (0.52, 0.72, 0.08), (0.70, 0.60, 0.09)):
        s += circle(c["P"](px, py)[0], c["P"](px, py)[1], min(c["w"], c["h"]) * r,
                    c["bg2"], stroke=c["fg2"], sw=c["sw"])
    return s


def g_wave(c):
    """波 / 场：一条正弦 + 传播方向。"""
    base = c["P"](0.5, 0.52)[1]
    amp = 0.26 * c["h"]
    pts = []
    n = 40
    for i in range(n + 1):
        u = i / float(n)
        px = c["x"] + (0.10 + 0.80 * u) * c["w"]
        py = base - amp * math.sin(u * math.pi * 3.0)
        pts.append((px, py))
    s = path_line(c["P"](0.08, 0.52)[0], base, c["P"](0.92, 0.52)[0], base,
                  c["fg"], c["sw"], op=0.35, dash="4 4")
    s += polyline(pts, c["fg"], c["sw"] * 1.6)
    ax, ay = c["P"](0.76, 0.88)
    s += path_line(c["P"](0.20, 0.88)[0], ay, ax, ay, c["fg2"], c["sw"] * 1.2)
    s += ('<polygon points="%.2f,%.2f %.2f,%.2f %.2f,%.2f" fill="%s"/>'
          % (ax + 8, ay, ax - 2, ay - 5, ax - 2, ay + 5, c["fg2"]))
    return s


def g_atom(c):
    """原子 / 粒子：原子核 + 两条椭圆轨道。"""
    cx, cy = c["P"](0.5, 0.5)
    rx, ry = 0.40 * c["w"], 0.16 * c["h"]
    s = ""
    for rot in (0, 60):
        s += ('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="none" stroke="%s" '
              'stroke-width="%.2f" transform="rotate(%d %.2f %.2f)"/>'
              % (cx, cy, rx, ry, c["fg2"], c["sw"], rot, cx, cy))
    s += circle(cx, cy, min(c["w"], c["h"]) * 0.11, c["fg"])
    s += circle(cx - rx * 0.92, cy, 3.6 * c["sw"], c["fg"])
    return s


def g_curve(c):
    """函数曲线：坐标轴 + 一条凸曲线（示意）。"""
    ox, oy = c["P"](0.16, 0.82)
    s = path_line(ox, c["y"] + 0.14 * c["h"], ox, oy, c["fg"], c["sw"] * 1.2)
    s += path_line(ox, oy, c["x"] + 0.90 * c["w"], oy, c["fg"], c["sw"] * 1.2)
    pts = []
    for i in range(31):
        u = i / 30.0
        pts.append((ox + u * 0.72 * c["w"], oy - (0.62 * (u ** 1.7)) * c["h"]))
    s += polyline(pts, c["fg"], c["sw"] * 1.7)
    s += path_line(ox, oy - 0.62 * c["h"], ox + 0.72 * c["w"], oy - 0.62 * c["h"],
                   c["fg2"], c["sw"], dash="3 4", op=0.8)
    s += path_line(ox + 0.72 * c["w"], oy, ox + 0.72 * c["w"], oy - 0.62 * c["h"],
                   c["fg2"], c["sw"], dash="3 4", op=0.8)
    return s


def g_axes(c):
    """坐标系 / 象限：轴 + 一条下降线 + 交点。"""
    ox, oy = c["P"](0.18, 0.78)
    s = path_line(ox, c["y"] + 0.14 * c["h"], ox, oy, c["fg"], c["sw"] * 1.2)
    s += path_line(ox, oy, c["x"] + 0.90 * c["w"], oy, c["fg"], c["sw"] * 1.2)
    s += path_line(c["P"](0.24, 0.24)[0], c["P"](0.24, 0.24)[1], c["P"](0.86, 0.70)[0],
                   c["P"](0.86, 0.70)[1], c["fg"], c["sw"] * 1.7)
    s += circle(c["P"](0.55, 0.47)[0], c["P"](0.55, 0.47)[1], 5.5 * c["sw"], c["paper"],
                stroke=c["fg"], sw=c["sw"] * 1.3)
    s += path_line(c["P"](0.55, 0.47)[0], c["P"](0.55, 0.47)[1], c["P"](0.55, 0.78)[0],
                   c["P"](0.55, 0.78)[1], c["fg2"], c["sw"], dash="3 4", op=0.8)
    return s


def g_flow(c):
    """流 / 通量：三条平行流线 + 箭头。"""
    s = ""
    for k, yy in enumerate((0.30, 0.50, 0.70)):
        x1 = c["x"] + 0.10 * c["w"]
        x2 = c["x"] + 0.78 * c["w"]
        y = c["y"] + yy * c["h"]
        s += path_line(x1, y, x2, y, c["fg"] if k == 1 else c["fg2"],
                       c["sw"] * (1.8 if k == 1 else 1.2))
        s += ('<polygon points="%.2f,%.2f %.2f,%.2f %.2f,%.2f" fill="%s"/>'
              % (x2 + 9, y, x2 - 1, y - 5, x2 - 1, y + 5, c["fg"] if k == 1 else c["fg2"]))
    return s


def g_gear(c):
    """机制 / 齿轮：两个啮合齿轮。"""
    def gear(cx, cy, r, teeth, fg, bg, sw):
        out = []
        for i in range(teeth):
            a = 2 * math.pi * i / teeth
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            a2 = a + math.pi / teeth * 0.55
            out.append((cx + r * 1.18 * math.cos(a2), cy + r * 1.18 * math.sin(a2)))
        s = polyline(out, fg, sw, close=True, fill=bg)
        s += circle(cx, cy, r * 0.34, "none", stroke=fg, sw=sw)
        return s
    r1 = min(c["w"], c["h"]) * 0.19
    r2 = r1 * 0.72
    c1 = c["P"](0.36, 0.50)
    c2 = c["P"](0.66, 0.52)
    return (gear(c1[0], c1[1], r1, 8, c["fg"], c["bg2"], c["sw"] * 1.2)
            + gear(c2[0], c2[1], r2, 6, c["fg2"], c["bg"], c["sw"] * 1.2))


def g_balance(c):
    """均衡 / 制约：天平。"""
    cx, cy = c["P"](0.5, 0.34)
    base = c["P"](0.5, 0.84)[1]
    s = path_line(cx, cy, cx, base, c["fg"], c["sw"] * 1.5)
    s += path_line(cx - 0.14 * c["w"], base, cx + 0.14 * c["w"], base, c["fg"], c["sw"] * 1.5)
    s += path_line(cx - 0.34 * c["w"], cy, cx + 0.34 * c["w"], cy, c["fg"], c["sw"] * 1.5)
    for sx in (-1, 1):
        px = cx + sx * 0.34 * c["w"]
        s += path_line(px, cy, px - 0.10 * c["w"], cy + 0.22 * c["h"], c["fg2"], c["sw"])
        s += path_line(px, cy, px + 0.10 * c["w"], cy + 0.22 * c["h"], c["fg2"], c["sw"])
        s += rect(px - 0.13 * c["w"], cy + 0.22 * c["h"], 0.26 * c["w"], 0.07 * c["h"],
                  c["bg2"], 2 * c["sw"], stroke=c["fg"], sw=c["sw"])
    s += circle(cx, cy, 4.2 * c["sw"], c["fg"])
    return s


def g_scatter(c):
    """散点（示意，非数据）：轴 + 若干点 + 一条拟合线。"""
    ox, oy = c["P"](0.16, 0.82)
    s = path_line(ox, c["y"] + 0.14 * c["h"], ox, oy, c["fg"], c["sw"] * 1.2)
    s += path_line(ox, oy, c["x"] + 0.90 * c["w"], oy, c["fg"], c["sw"] * 1.2)
    pts = [(0.26, 0.66), (0.34, 0.58), (0.42, 0.62), (0.50, 0.48),
           (0.58, 0.44), (0.66, 0.36), (0.74, 0.30), (0.82, 0.26)]
    for (px, py) in pts:
        s += circle(c["P"](px, py)[0], c["P"](px, py)[1], 3.8 * c["sw"], c["fg2"], fill_op=0.85)
    s += path_line(c["P"](0.24, 0.70)[0], c["P"](0.24, 0.70)[1], c["P"](0.84, 0.24)[0],
                   c["P"](0.84, 0.24)[1], c["fg"], c["sw"] * 1.2, dash="5 4")
    return s


def g_section(c):
    """剖面：三层水平剖面 + 一条引线。"""
    s = ""
    ys = [(0.16, 0.26), (0.42, 0.22), (0.64, 0.24)]
    for i, (y0, hh) in enumerate(ys):
        s += rect(c["x"] + 0.12 * c["w"], c["y"] + y0 * c["h"], 0.76 * c["w"], hh * c["h"],
                  c["bg2"] if i % 2 == 0 else c["bg"], 0,
                  stroke=c["fg"], sw=c["sw"])
    s += path_line(c["x"] + 0.60 * c["w"], c["y"] + 0.30 * c["h"],
                   c["x"] + 0.88 * c["w"], c["y"] + 0.30 * c["h"], c["fg2"], c["sw"])
    s += circle(c["x"] + 0.60 * c["w"], c["y"] + 0.30 * c["h"], 3.6 * c["sw"], c["fg"])
    return s


REGISTRY = {
    "trend": g_trend, "bars": g_bars, "network": g_network, "target": g_target,
    "flask": g_flask, "cycle": g_cycle, "book": g_book, "layers": g_layers,
    "cell": g_cell, "wave": g_wave, "atom": g_atom, "curve": g_curve,
    "axes": g_axes, "flow": g_flow, "gear": g_gear, "balance": g_balance,
    "scatter": g_scatter, "section": g_section,
}

KINDS = list(REGISTRY)

# 语义槽位 → 默认示意图（spec 可用 glyph 字段覆盖）
DEFAULT_BY_TONE = {
    "input": "trend", "obstacle": "network", "process": "flask", "result": "target",
    "growth": "bars", "alt": "cycle", "note": "bars", "cost": "balance",
    "focus": "target", "frame": "layers",
}

CYCLE = ["layers", "network", "target", "flask", "bars", "cycle"]


def glyph(kind, x, y, w, h, tag, tk):
    """在 (x, y, w, h) 盒内画一幅示意图。未知 kind 报错。"""
    if w < 40 or h < 28:
        return ""
    if kind not in REGISTRY:
        raise SystemExit("未知 glyph: %s（可用: %s）" % (kind, ", ".join(KINDS)))
    return REGISTRY[kind](_ctx(x, y, w, h, tag, tk))


def pick(kind, tone, index=0):
    """按 spec 显式值 → tone 默认 → 轮转，选定 glyph kind。"""
    if kind:
        return kind
    if tone and tone in DEFAULT_BY_TONE:
        return DEFAULT_BY_TONE[tone]
    return CYCLE[index % len(CYCLE)]
