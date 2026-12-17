# -*- coding: utf-8 -*-
"""
tokens.py —— 设计 token

把主题的字号 / 间距 / 圆角 / 线宽换算成当前画布下的具体数值。
所有图元与组件只从 token 取值，渲染器内部不再出现写死的版式常量。

字号下限：正文不小于 15px、标签不小于 13px、注释不小于 12px（按 1200 设计宽度计）。
低于下限时 tokens 会标记 overflow，由画布求解器决定是拆图还是报错，不允许硬塞。
"""

DESIGN_W = 1200          # 设计基准宽度
MIN_BODY = 15.0
MIN_LABEL = 13.0
MIN_CAP = 12.0

_DENSITY = {"airy": 1.18, "medium": 1.0, "dense": 0.86}


class Tokens:
    """当前画布 + 主题下的全部 token。"""

    def __init__(self, theme, width=DESIGN_W, scale=None, density=None):
        self.theme = theme
        self.width = float(width)
        self.scale = float(scale) if scale is not None else self.width / DESIGN_W
        self.ty = theme["type"]
        self.g = theme["graphic"]
        self.ly = theme["layout"]
        self.density = float(density) if density is not None else \
            _DENSITY.get(self.ly.get("density", "medium"), 1.0)
        self.overflow = []          # 记录被下限夹住的字号，供求解器判断

    # ------------------------------------------------------------ 字号
    def fs(self, role):
        """role: h1 / h2 / h3 / body / cap。返回按画布缩放后的字号。"""
        base = float(self.ty.get(role, _BASE_FALLBACK.get(role, 16)))
        v = base * self.scale
        floor = {"body": MIN_BODY, "cap": MIN_CAP, "h3": MIN_LABEL,
                 "h2": MIN_LABEL, "h1": MIN_LABEL}.get(role, MIN_CAP)
        floor = floor * self.scale
        if v < floor:
            self.overflow.append((role, round(v, 2), round(floor, 2)))
            v = floor
        return round(v, 2)

    def weight(self, role):
        return str(self.ty.get("w" + role.capitalize() if role != "body" else "wBody",
                               {"h1": 700, "h2": 700, "h3": 600, "body": 400, "cap": 400}[role]))

    def lh(self):
        return float(self.ty.get("lh", 1.5))

    def ls(self, role):
        return float(self.ty.get("ls" + role.capitalize(), 0)) * self.scale

    # ------------------------------------------------------------ 间距
    def margin(self):
        return round(self.ly.get("margin", 44) * self.scale, 2)

    def gap(self, k=1.0):
        """基础间距，k 为倍数。"""
        return round(self.ly.get("gap", 18) * self.scale * self.density * k, 2)

    def pad(self, k=1.0):
        """卡片内边距，k 为倍数。"""
        return round(self.ly.get("pad", 16) * self.scale * k, 2)

    # ------------------------------------------------------------ 图形
    def radius(self, kind="card"):
        g = self.g
        base = {"card": g.get("radius", 6), "chip": g.get("radiusChip", g.get("radius", 6)),
                "pill": 999, "panel": g.get("radius", 6) + 2}.get(kind, g.get("radius", 6))
        if base >= 999:
            return 999
        return round(base * self.scale, 2)

    def lw(self, strong=False):
        k = "lineWidthStrong" if strong else "lineWidth"
        return round(float(self.g.get(k, 1.5)) * self.scale, 2)

    def glyph_stroke(self):
        return round(float(self.g.get("glyphStroke", 1.5)) * self.scale, 2)

    def arrow_head(self):
        return round(float(self.g.get("arrowHead", 9)) * self.scale, 2)

    def card_style(self):
        return self.g.get("card", "outlined")

    def badge_style(self):
        return self.g.get("badge", "circle")

    def arrow_style(self):
        return self.g.get("arrow", "solid")

    # ------------------------------------------------------------ 色彩
    def c(self, role):
        """主题角色色：bg / surface / surface2 / line / line2 / lineStrong /
        ink / ink2 / ink3 / ink4 / brand / brandSoft / brandDeep / accent / accentSoft"""
        return self.theme["colors"][role]

    def is_dark(self):
        """主题是否为深色底。按背景色的相对亮度判定，不依赖硬编码色值。"""
        return _lum(self.theme["colors"]["bg"]) < 0.35

    def min_font_ok(self):
        """字号是否全部满足下限。"""
        return not self.overflow


_BASE_FALLBACK = {"h1": 26, "h2": 19, "h3": 17, "body": 16, "cap": 13}


def _lum(hex_color):
    """sRGB 相对亮度（WCAG 口径）。"""
    h = str(hex_color).lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        return 1.0
    out = 0.0
    for i, k in enumerate((0.2126, 0.7152, 0.0722)):
        c = int(h[i * 2:i * 2 + 2], 16) / 255.0
        lin = c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        out += k * lin
    return out


def contrast(c1, c2):
    """两色对比度（WCAG 口径，1..21）。供审查脚本与测试使用。"""
    a, b = _lum(c1), _lum(c2)
    hi, lo = max(a, b), min(a, b)
    return round((hi + 0.05) / (lo + 0.05), 2)


def scale_for(width):
    return float(width) / DESIGN_W
