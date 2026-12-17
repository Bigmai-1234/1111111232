# -*- coding: utf-8 -*-
"""
canvas.py —— 画布

画布高度不再由内容累加决定，而是**固定为目标宽高比**（默认 16:9）：
    H = round(W * 9 / 16)
内容在固定画布内排布，多余空间由布局求解器分配给行高与间距，
不足时先压缩间距、再缩字号（受下限约束）、仍不足则报错要求拆图。

这样 render_video.py 的 sc = min(1280/W, 720/H) 恰好等于 1280/W，
留边归零——画布利用率从 62%–100% 提升到恒定 100%。
"""

from . import palette as P
from . import primitives as PR
from .errors import Overflow
from .theme import resolve_theme
from .tokens import Tokens

import re

ASPECT = 16.0 / 9.0
CN_NUM = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]

# 用于实测墨迹范围的图元（文字 / 矩形 / 圆 / 线 / 多边形 / 椭圆）。
# 故意不解析 <path>：曲线控制点会高估范围，导致内容被错误上移。
_INK_PATTERNS = (
    (re.compile(r'<text[^>]*\sy="([-0-9.]+)"'), lambda m: [float(m.group(1))]),
    (re.compile(r'<rect[^>]*\sy="([-0-9.]+)"[^>]*height="([-0-9.]+)"'),
     lambda m: [float(m.group(1)), float(m.group(1)) + float(m.group(2))]),
    (re.compile(r'<circle[^>]*\scy="([-0-9.]+)"[^>]*\sr="([-0-9.]+)"'),
     lambda m: [float(m.group(1)) - float(m.group(2)), float(m.group(1)) + float(m.group(2))]),
    (re.compile(r'<ellipse[^>]*\scy="([-0-9.]+)"[^>]*\sry="([-0-9.]+)"'),
     lambda m: [float(m.group(1)) - float(m.group(2)), float(m.group(1)) + float(m.group(2))]),
    (re.compile(r'<line[^>]*\sy1="([-0-9.]+)"[^>]*\sy2="([-0-9.]+)"'),
     lambda m: [float(m.group(1)), float(m.group(2))]),
    (re.compile(r'<polygon[^>]*\spoints="([^"]+)"'),
     lambda m: [float(n) for n in re.findall(r'[-0-9.]+', m.group(1))[1::2]]),
)


def ink_bounds(frag):
    """实测一段 SVG 片段的墨迹上下边界 (top, bottom)；解析不到返回 None。"""
    ys = []
    for pat, pick in _INK_PATTERNS:
        for m in pat.finditer(frag):
            ys.extend(pick(m))
    if not ys:
        return None
    return min(ys), max(ys)


def ordinal(i):
    return CN_NUM[i] if i < len(CN_NUM) else str(i + 1)


class Canvas:
    """一张图的画布：负责页眉、页脚、背景与最终 SVG 组装。"""

    def __init__(self, spec, density=None):
        self.spec = spec
        self.theme, self.theme_id, self.theme_reason = resolve_theme(spec)
        self.W = int(spec.get("width", 1200))
        self.density = density
        asp = spec.get("aspect")
        if asp in (None, "", "16:9", "16x9", "auto"):
            self.aspect = ASPECT
        elif str(asp).lower() in ("free", "native", "auto-height"):
            self.aspect = None
        else:
            try:
                a, b = str(asp).replace("×", ":").split(":")
                self.aspect = float(a) / float(b)
            except Exception:
                raise SystemExit("aspect 格式应为 16:9 / 4:3 / 1:1 / free，收到: %r" % asp)
        self.H = int(round(self.W / self.aspect)) if self.aspect else None
        self.tk = Tokens(self.theme, self.W, density=density)
        self.M = self.tk.margin()
        self.CW = self.W - 2 * self.M
        self.out = []
        self.n = 0
        self.y = self.M
        self.body_y = self.M
        self.body_h = 0
        self.body_start = 0
        self.overflow = []

    def mark_body(self):
        """标记正文起点：之后的片段参与整体垂直居中。"""
        self.body_start = len(self.out)

    # ------------------------------------------------------------ 分组
    def add(self, frag, kind="node"):
        """按动画分组追加片段。kind: node / edge / label（render_video 依赖这三种）。"""
        if not frag:
            return
        self.n += 1
        self.out.append('<g class="k-%s" style="--i:%d">%s</g>' % (kind, self.n, frag))

    # ------------------------------------------------------------ 页眉
    def header(self):
        spec, tk = self.spec, self.tk
        y = self.M
        eyebrow = spec.get("eyebrow")
        if eyebrow:
            fs = tk.fs("cap")
            s = PR.circle(self.M + 3.5 * tk.scale, y + fs * 0.55, 3.2 * tk.scale, tk.c("brand"))
            s += PR.txt(self.M + 13 * tk.scale, y + fs * 0.92, eyebrow, fs,
                        tk.c("brand"), weight="700", ls=tk.ls("h1") or 0.6 * tk.scale)
            self.add(s, "label")
            y += fs * 1.9
        title = spec.get("title")
        legend = self._legend_items()
        align = tk.ty.get("titleAlign", "start")
        if title:
            fs = tk.fs("h1")
            lines = PR.wrap(title, self.CW - (self._legend_width(legend) + 30 * tk.scale
                                              if legend and align == "start" else 0), fs)
            bh = PR.block_h(lines, fs, tk.lh())
            for i, ln in enumerate(lines):
                if align == "middle":
                    self.add(PR.txt(self.W / 2, y + fs * 0.92 + i * fs * tk.lh(), ln, fs,
                                    tk.c("ink"), anchor="middle", weight=tk.weight("h1"),
                                    ls=tk.ls("h1")), "label")
                else:
                    self.add(PR.txt(self.M, y + fs * 0.92 + i * fs * tk.lh(), ln, fs,
                                    tk.c("ink"), weight=tk.weight("h1"), ls=tk.ls("h1")), "label")
            y += bh
            if legend and align == "start" and self._legend_width(legend) > 0:
                self._draw_legend(legend, self.M + self.CW - self._legend_width(legend),
                                  y - bh + (bh - self._legend_h()) / 2)
        if spec.get("subtitle"):
            y += tk.gap(0.3)
            fs = tk.fs("body")
            sl = PR.wrap(spec["subtitle"], self.CW, fs)
            for i, ln in enumerate(sl):
                self.add(PR.txt(self.W / 2 if align == "middle" else self.M,
                                y + fs * 0.92 + i * fs * tk.lh(), ln, fs,
                                tk.c("ink3"), anchor="middle" if align == "middle" else "start"),
                         "label")
            y += PR.block_h(sl, fs, tk.lh())
        y += tk.gap(0.45)
        rule = tk.ly.get("titleRule", "single")
        if rule != "none":
            self.add(self._title_rule(y, rule, align), "edge")
            y += tk.gap(0.5)
        if legend and (align == "middle" or not title):
            y += tk.gap(0.25)
            self._draw_legend(legend, self._legend_x(legend, align), y)
            y += self._legend_h() + tk.gap(0.4)
        self.y = y
        self.body_y = y
        return y

    def _title_rule(self, y, rule, align):
        tk = self.tk
        lw = tk.lw(strong=True)
        if rule == "double":
            g = 4 * tk.scale
            return (PR.rect(self.M, y, self.CW, lw * 0.8, tk.c("ink"), 0)
                    + PR.rect(self.M, y + g, self.CW, lw * 0.4, tk.c("lineStrong"), 0))
        if rule == "brand":
            return (PR.rect(self.M, y, 56 * tk.scale, lw * 1.6, tk.c("brand"), 0)
                    + PR.rect(self.M + 56 * tk.scale, y, self.CW - 56 * tk.scale,
                              lw * 0.4, tk.c("line"), 0))
        return PR.rect(self.M, y, self.CW, lw * 0.5, tk.c("line"), 0)

    # ------------------------------------------------------------ 图例
    def _legend_items(self):
        spec = self.spec
        if "legend" in spec:
            return spec["legend"] or []
        t = spec.get("type")
        if t in ("layers", "evidence", "dims") and spec.get("items"):
            return [{"label": it.get("label", ""), "tone": it.get("tone"), "tag": it.get("tag")}
                    for it in spec["items"]]
        return []

    def _legend_fs(self):
        return self.tk.fs("cap")

    def _legend_h(self):
        return round(self._legend_fs() * 2.0, 2)

    def _legend_w(self, item):
        fs = self._legend_fs()
        return PR.tw(item.get("label", ""), fs) + fs * 0.9 + 20 * self.tk.scale

    def _legend_width(self, legend):
        if not legend or len(legend) > 6:
            return 0
        gap = 8 * self.tk.scale
        return sum(self._legend_w(i) for i in legend) + gap * max(0, len(legend) - 1)

    def _legend_x(self, legend, align):
        w = self._legend_width(legend)
        if align == "middle":
            return self.M + (self.CW - w) / 2
        return self.M

    def _draw_legend(self, legend, x, y):
        if not legend or len(legend) > 6:
            return
        tk, fs, h = self.tk, self._legend_fs(), self._legend_h()
        style = tk.ly.get("legendStyle", "plain")
        for it in legend:
            tag = P.resolve_tag(it.get("tone"), it.get("tag"))
            if style == "swatch":
                w = self._legend_w(it)
                s = PR.rect(x, y + h * 0.22, h * 0.56, h * 0.56, PR.sem_ink(tk, tag),
                            tk.radius("chip"))
                s += PR.txt(x + h * 0.9, y + h / 2 + fs * 0.36, it.get("label", ""), fs,
                            tk.c("ink2"), weight="600")
                self.add(s, "label")
            else:
                s, w = PR.sem_pill(x, y, it.get("label", ""), fs, tk, tag, h=h,
                                   pad=10 * tk.scale)
                self.add(s, "label")
            x += w + 8 * tk.scale

    # ------------------------------------------------------------ 页脚
    def footer(self, y):
        fn = self.spec.get("footnote")
        if not fn:
            return y
        tk = self.tk
        fs = tk.fs("cap")
        y += tk.gap(0.4)
        fl = PR.wrap(fn, self.CW - 20 * tk.scale, fs)
        anchor = tk.ly.get("footnote", "left")
        x = self.W / 2 if anchor == "middle" else self.M + 14 * tk.scale
        s = ""
        if anchor != "middle":
            s += PR.circle(self.M + 3 * tk.scale, y + fs * 0.6, 2.8 * tk.scale, tk.c("ink4"))
        s += PR.tblock(x, y, fl, fs, tk.c("ink4"),
                       anchor="middle" if anchor == "middle" else "start")
        self.add(s, "label")
        return y + PR.block_h(fl, fs, tk.lh())

    # ------------------------------------------------------------ 背景
    def _background(self):
        tk, W, H = self.tk, self.W, self.H
        bg = self.theme["background"]
        s = PR.rect(0, 0, W, H, tk.c("bg"), 0)
        if bg.get("kind") == "dots":
            step = bg.get("step", 24) * tk.scale
            r = bg.get("r", 1.0) * tk.scale
            col = bg.get("color", tk.c("line"))
            s += ('<defs><pattern id="svp-dots" width="%.2f" height="%.2f" '
                  'patternUnits="userSpaceOnUse"><circle cx="%.2f" cy="%.2f" r="%.2f" '
                  'fill="%s"/></pattern></defs>'
                  % (step, step, step / 2, step / 2, r, col))
            s += '<rect width="%d" height="%d" fill="url(#svp-dots)"/>' % (W, H)
        elif bg.get("kind") == "grid":
            # 细网格底纹（科技蓝风）：只画细线，交点不加重，避免与正文线条抢注意力
            step = bg.get("step", 30) * tk.scale
            col = bg.get("color", tk.c("line"))
            sw = bg.get("width", 0.7)
            s += ('<defs><pattern id="svp-grid" width="%.2f" height="%.2f" '
                  'patternUnits="userSpaceOnUse"><path d="M %.2f 0 V %.2f M 0 %.2f H %.2f" '
                  'fill="none" stroke="%s" stroke-width="%.2f"/></pattern></defs>'
                  % (step, step, step, step, step, step, col, sw))
            s += '<rect width="%d" height="%d" fill="url(#svp-grid)"/>' % (W, H)
        return s

    # ------------------------------------------------------------ 组装
    def svg(self, bottom):
        """bottom 为内容实际底边；固定比例画布下以 self.H 为准。

        固定比例时把正文整体垂直居中：内容不足画布时上下留白均分，
        避免视觉重心整体偏上。
        """
        if self.H is None:
            self.H = int(self.footer(bottom) + self.M)
            head = "".join(self.out[:self.body_start])
            body = "".join(self.out[self.body_start:])
        else:
            self.footer(self.H - self.M)
            head = "".join(self.out[:self.body_start])
            body = "".join(self.out[self.body_start:])
            # 按**实测墨迹范围**在 [正文起点 y, 画布下边距] 之间垂直居中。
            # 不用组件声明的 bottom：组件常在盒内留白，按声明值居中会让上下留白不均。
            # 注意用 self.body_y（y 坐标），不是 self.body_start（片段索引）。
            band_top, band_bot = self.body_y, self.H - self.M
            b = ink_bounds(body)
            if b is None:
                b = (self.body_start, bottom)
            ink_h = b[1] - b[0]
            band_h = band_bot - band_top
            if band_h - ink_h > 4:
                dy = round(band_top + (band_h - ink_h) / 2.0 - b[0], 2)
                body = '<g transform="translate(0,%.2f)">%s</g>' % (dy, body)
        top = self.spec.get("title", "视觉辅助模块")
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
                'viewBox="0 0 %d %d" font-family="%s" role="img" aria-label="%s">\n'
                '<title>%s</title>\n%s\n%s\n%s\n</svg>\n'
                % (self.W, self.H, self.W, self.H, P.FONT, PR.esc(top), PR.esc(top),
                   self._background(), head, body)), self.H

    # ------------------------------------------------------------ 求解辅助
    def body_box(self):
        """返回正文可用区 (x, y, w, h)。页脚高度已预留。"""
        fn = self.spec.get("footnote")
        foot = 0
        if fn:
            fs = self.tk.fs("cap")
            fl = PR.wrap(fn, self.CW - 20 * self.tk.scale, fs)
            foot = PR.block_h(fl, fs, self.tk.lh()) + self.tk.gap(0.6)
        h = (self.H - self.M - foot - self.body_y) if self.H else None
        return self.M, self.body_y, self.CW, h

    def fit_rows(self, naturals, gap_min=None, gap_max=None, grow=True):
        """把 n 行分配到整个正文高度。"""
        _, _, _, avail = self.body_box()
        return self.fit_rows_in(avail, naturals, gap_min, gap_max, grow)

    def fit_rows_in(self, avail, naturals, gap_min=None, gap_max=None, grow=True):
        """把 n 行分配到指定高度 avail。

        **只允许撑高，不允许压缩行高**——压缩会让组件内容溢出卡片造成重叠。
        放不下时直接抛错，由 render() 换构图或收紧间距；全部失败才要求拆图。
        """
        n = len(naturals)
        if n == 0:
            return [], 0
        if avail is None:
            g = gap_min if gap_min is not None else self.tk.gap()
            return list(naturals), g
        g0 = gap_min if gap_min is not None else self.tk.gap()
        gmax = gap_max if gap_max is not None else g0 * 1.8
        gmin = g0 * 0.30
        total_nat = sum(naturals)
        gaps_total = g0 * (n - 1)
        delta = avail - total_nat - gaps_total
        if delta >= 0:
            # 余量分配优先级：① 撑间距到上限 ② 撑行高（封顶 1.35 倍，避免卡片空旷）
            # ③ 剩余交给 svg() 做整体垂直居中
            add_gap = min(delta / max(1, n - 1), gmax - g0) if n > 1 else 0
            g = g0 + add_gap
            rest = delta - add_gap * max(0, n - 1)
            if grow and total_nat > 0 and rest > 0:
                k = min(rest / total_nat, 0.35)
                heights = [h * (1 + k) for h in naturals]
            else:
                heights = list(naturals)
            return heights, g
        need = -delta
        if n > 1:
            cut = min(need / (n - 1), g0 - gmin)
            g = g0 - cut
            need -= cut * (n - 1)
        else:
            g = g0
        if need > 0.5:
            self.overflow.append(("rows", round(avail / max(1.0, total_nat + g * (n - 1)), 3)))
            raise Overflow(
                "构图放不下：正文自然高 %.0f（含最小间距 %.0f），可用高 %.0f。"
                % (total_nat, g * (n - 1), avail))
        return list(naturals), g
