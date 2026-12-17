# -*- coding: utf-8 -*-
"""
layouts.py —— 构图求解

构图 = 决定"信息块放在画布的什么位置、多大、谁先被读到"。
**知识关系识别与构图选择是两件事**：同一类知识关系可以有多种合法构图，
由 spec 的 layout 字段或自动选择决定，模块类型（type）不再锁死版式。

七种构图：
  center      中心式        单个主体居中，四周留白，视觉焦点唯一
  split       左右对照      两栏并列，适合对照 / 差异 / A 与 B
  stack       上下递进      自上而下逐层推进，层间有箭头
  narrative   纵向叙事      自上而下 + 左侧序号轨，适合过程 / 阶段 / 演进
  section     空间剖面      剖面主体 + 右侧引线标注
  main-aside  主图加侧栏    主视觉占大头，旁注 / 依据 / 指标放侧栏
  data-story  数据叙事      图表占主区，关键数字与结论外置

每个构图：layout_xxx(cv, blocks, spec) -> 实际底边 y
blocks 为组件块列表（见 components.py）。
"""

from . import palette as P
from . import primitives as PR
from .components import render_block, timeline_dir, chain_layout, chain_edge_lines, EDGE_LONG
from .errors import Overflow

LAYOUT_IDS = ["center", "split", "stack", "narrative", "section", "main-aside",
              "data-story", "grid", "banded"]


def _arrows(spec, blocks=None):
    """行间箭头文字：spec.arrows 优先，否则取各块挂的 carry_edge。"""
    if spec.get("arrows"):
        return spec["arrows"]
    return [b.get("carry_edge") for b in (blocks or [])]


def _arrow_metrics(text, w, tk):
    """行间箭头的旁注尺寸：短标签用药丸，整句因果用正文字号折行 + 浅底注释框。"""
    if not text:
        return {"long": False, "fs": 0, "lines": [], "h": 0}
    long_ = len(str(text)) >= EDGE_LONG
    if long_:
        fs = tk.fs("body")
        lines = PR.wrap(text, w * 0.56 - 20 * tk.scale, fs)
        h = PR.block_h(lines, fs, tk.lh()) + 12 * tk.scale
        return {"long": True, "fs": fs, "lines": lines, "h": h}
    fs = tk.fs("cap")
    return {"long": False, "fs": fs, "lines": [str(text)], "h": fs * 2.0}


def _arrow_between(cv, x, y, w, gap, text, tag, tk):
    """在两行之间画向下箭头 + 旁注（短标签=药丸；整句因果=折行注释框）。

    间距不够时**不能静默跳过**：行间箭头文字是 spec 里的内容，丢掉就是静默丢字段。
    这里抛 Overflow，让求解器换构图或报错，而不是画一张少了内容的图。
    """
    if gap < 14 * tk.scale:
        raise Overflow("行间箭头放不下：间距 %.0f < %.0f" % (gap, 14 * tk.scale))
    m = _arrow_metrics(text, w, tk)
    if text and m["h"] > gap - 8 * tk.scale:
        raise Overflow("行间箭头旁注放不下：需 %.0f，间距 %.0f" % (m["h"] + 8 * tk.scale, gap))
    ax = x + w * 0.30
    s = PR.arrow(ax, y + 4 * tk.scale, ax, y + gap - 6 * tk.scale, PR.sem_ink(tk, tag),
                 tk.lw(strong=True), tk.arrow_head(), tk.arrow_style(), tk.c("bg"))
    if text:
        if m["long"]:
            fs = m["fs"]
            bw = max(PR.tw(ln, fs) for ln in m["lines"]) + 20 * tk.scale
            bx, by = ax + 16 * tk.scale, y + (gap - m["h"]) / 2
            s += PR.rect(bx, by, bw, m["h"], tk.c("surface2"), tk.radius("chip"),
                         stroke=tk.c("line"), sw=1.0)
            s += PR.tblock(bx + 10 * tk.scale, by + 6 * tk.scale, m["lines"], fs,
                           tk.c("ink2"), weight="500")
        else:
            fs = m["fs"]
            ps, _ = PR.sem_pill(ax + 16 * tk.scale, y + (gap - fs * 2.0) / 2, text, fs, tk, tag,
                                h=fs * 2.0, pad=10 * tk.scale)
            s += ps
    cv.add(s, "edge")


# ---------------------------------------------------------------- 中心式
def layout_center(cv, blocks, spec):
    tk = cv.tk
    x, y, w, h = cv.body_box()
    if not blocks:
        return y
    main = blocks[0]
    inset = w * (0.10 if len(blocks) == 1 else 0.06)
    bx, bw = x + inset, w - 2 * inset
    rest = blocks[1:]
    side_h = 0
    if rest:
        side_h = tk.gap(1.2) + sum(_natural(cv, b, bw) for b in rest) + tk.gap(0.8) * (len(rest) - 1)
    mh = max(60 * tk.scale, (h or 0) - side_h) if h else None
    bottom = render_block(cv, (bx, y, bw, mh), main, tk)
    yy = bottom + tk.gap(1.2)
    for b in rest:
        yy = render_block(cv, (bx, yy, bw, None), b, tk) + tk.gap(0.8)
    return yy


# ---------------------------------------------------------------- 左右对照
def layout_split(cv, blocks, spec):
    tk = cv.tk
    x, y, w, h = cv.body_box()
    if not blocks:
        return y
    gut = tk.gap(1.8)
    cw = (w - gut) / 2
    left = [b for i, b in enumerate(blocks) if b.get("side", "left" if i % 2 == 0 else "right") == "left"]
    right = [b for b in blocks if b not in left]
    if not left or not right:
        half = (len(blocks) + 1) // 2
        left, right = blocks[:half], blocks[half:]
    bottom = y
    for side, group in (("left", left), ("right", right)):
        sx = x if side == "left" else x + cw + gut
        if not group:
            continue
        nats = [_natural(cv, b, cw) for b in group]
        if h:
            heights, g = cv.fit_rows(nats, tk.gap(0.9), tk.gap(1.8))
        else:
            heights, g = nats, tk.gap(0.9)
        yy = y
        for b, hh in zip(group, heights):
            yy = render_block(cv, (sx, yy, cw, hh), b, tk) + g
        bottom = max(bottom, yy - g)
    if h:
        cv.add(PR.vline(x + cw + gut / 2, y, bottom, tk.c("line"), tk.lw(),
                        dash="5 5", op=0.6), "edge")
    return bottom


# ---------------------------------------------------------------- 上下递进
def layout_stack(cv, blocks, spec):
    tk = cv.tk
    x, y, w, h = cv.body_box()
    if not blocks:
        return y
    arrows = _arrows(spec, blocks)
    gaps = len(blocks) - 1
    nats = [_natural(cv, b, w) for b in blocks]
    gmin, gmax = tk.gap(1.6), tk.gap(3.0)
    # 行间若挂整句因果标注，就必须先给它腾出高度，否则会被 fit_rows 压扁
    if any(a and len(str(a)) >= EDGE_LONG for a in arrows):
        need = max(_arrow_metrics(a, w, tk)["h"] for a in arrows if a) + 16 * tk.scale
        gmin, gmax = max(gmin, need), max(gmax, need)
    if h:
        heights, g = cv.fit_rows(nats, gmin, gmax)
    else:
        heights, g = nats, gmin
    yy = y
    for i, (b, hh) in enumerate(zip(blocks, heights)):
        yy = render_block(cv, (x, yy, w, hh), b, tk)
        if i < gaps:
            nxt = blocks[i + 1]
            tag = P.resolve_tag(nxt.get("tone"), nxt.get("tag"))
            _arrow_between(cv, x, yy, w, g, arrows[i] if i < len(arrows) else None, tag, tk)
            yy += g
    return yy


# ---------------------------------------------------------------- 纵向叙事
def layout_narrative(cv, blocks, spec):
    tk = cv.tk
    x, y, w, h = cv.body_box()
    if not blocks:
        return y
    rail = 46 * tk.scale
    bx, bw = x + rail, w - rail
    nats = [_natural(cv, b, bw) for b in blocks]
    if h:
        heights, g = cv.fit_rows(nats, tk.gap(1.2), tk.gap(2.4))
    else:
        heights, g = nats, tk.gap(1.2)
    yy = y
    centers = []
    for i, (b, hh) in enumerate(zip(blocks, heights)):
        tag = P.resolve_tag(b.get("tone"), b.get("tag"))
        fg = PR.sem_ink(tk, tag)
        cy = yy + hh / 2
        centers.append((cy, fg))
        r = 15 * tk.scale
        cv.add(PR.badge(x + rail / 2, cy, r, "%02d" % (i + 1), fg, tk.c("surface"),
                        tk.badge_style(), fs=max(12.0 * tk.scale, r * 0.8)), "edge")
        yy = render_block(cv, (bx, yy, bw, hh), b, tk) + g
    for i in range(len(centers) - 1):
        (c1, _), (c2, f2) = centers[i], centers[i + 1]
        cv.add(PR.path_line(x + rail / 2, c1 + 17 * tk.scale, x + rail / 2,
                            c2 - 17 * tk.scale, f2, tk.lw(strong=True)), "edge")
    return yy - g


# ---------------------------------------------------------------- 空间剖面
def layout_section(cv, blocks, spec):
    tk = cv.tk
    x, y, w, h = cv.body_box()
    if not blocks:
        return y
    secs = [b for b in blocks if b.get("kind") == "section"]
    others = [b for b in blocks if b.get("kind") != "section"]
    if not secs:
        return layout_stack(cv, blocks, spec)
    side_w = w * 0.26 if others else 0
    mw = w - (side_w + tk.gap(1.4) if others else 0)
    bottom = render_block(cv, (x, y, mw, h), secs[0], tk)
    if others:
        sx = x + mw + tk.gap(1.4)
        nats = [_natural(cv, b, side_w) for b in others]
        heights, g = (cv.fit_rows(nats, tk.gap(1.0), tk.gap(2.0)) if h else (nats, tk.gap(1.0)))
        yy = y
        for b, hh in zip(others, heights):
            yy = render_block(cv, (sx, yy, side_w, hh), b, tk) + g
        bottom = max(bottom, yy - g)
    return bottom

# ---------------------------------------------------------------- 主图加侧栏
def layout_main_aside(cv, blocks, spec):
    """主区可放多个块（纵向堆叠），侧栏放旁注 / 依据 / 指标。

    blocks 用 side: "main" / "aside" 显式指定；未指定时第一块为主，其余为侧栏。
    """
    tk = cv.tk
    x, y, w, h = cv.body_box()
    if not blocks:
        return y
    ratio = float(spec.get("aside_ratio", 0.30))
    gut = tk.gap(1.6)
    mw = w * (1 - ratio) - gut / 2
    sw = w * ratio - gut / 2
    explicit = any(b.get("side") in ("main", "aside") for b in blocks)
    if explicit:
        main = [b for b in blocks if b.get("side") == "main"]
        aside = [b for b in blocks if b.get("side") != "main"]
    else:
        main, aside = blocks[:1], blocks[1:]
    if not aside:
        return layout_stack(cv, blocks, spec)
    # 侧栏宽度可能让组件改纵向（如指标卡），先按侧栏宽算自然高
    nats_m = [_natural(cv, b, mw) for b in main]
    nats_a = [_natural(cv, b, sw) for b in aside]
    bottom = y
    if h:
        hm, gm = cv.fit_rows(nats_m, tk.gap(1.2), tk.gap(2.4))
        ha, ga = cv.fit_rows(nats_a, tk.gap(1.0), tk.gap(2.0))
    else:
        hm, gm = nats_m, tk.gap(1.2)
        ha, ga = nats_a, tk.gap(1.0)
    yy = y
    for b, hh in zip(main, hm):
        yy = render_block(cv, (x, yy, mw, hh), b, tk) + gm
    bottom = yy - gm
    yy = y
    sx = x + mw + gut
    for b, hh in zip(aside, ha):
        yy = render_block(cv, (sx, yy, sw, hh), b, tk) + ga
    return max(bottom, yy - ga)


# ---------------------------------------------------------------- 矩阵 / 网格
def layout_grid(cv, blocks, spec):
    """并列关系的多列网格：适合分类卡片、多维评价、指标并列。

    fields: spec.cols（列数，缺省按块数自动）
    """
    tk = cv.tk
    x, y, w, h = cv.body_box()
    if not blocks:
        return y
    n = len(blocks)
    cols = int(spec.get("cols") or (2 if n <= 4 else 3))
    cols = max(1, min(cols, n))
    rows = (n + cols - 1) // cols
    gx, gy = tk.gap(1.2), tk.gap(1.2)
    cw = (w - gx * (cols - 1)) / cols
    row_nats = []
    for r in range(rows):
        group = blocks[r * cols:(r + 1) * cols]
        row_nats.append(max(_natural(cv, b, cw) for b in group))
    if h:
        rhs, g = cv.fit_rows(row_nats, gy, tk.gap(2.2))
    else:
        rhs, g = row_nats, gy
    for r in range(rows):
        group = blocks[r * cols:(r + 1) * cols]
        rh = rhs[r]
        for k, b in enumerate(group):
            bx = x + k * (cw + gx)
            by = y + r * (rh + g)
            render_block(cv, (bx, by, cw, rh), b, tk)
    return y + sum(rhs) + g * (rows - 1)


# ---------------------------------------------------------------- 数据叙事
def layout_data_story(cv, blocks, spec):
    tk = cv.tk
    x, y, w, h = cv.body_box()
    if not blocks:
        return y
    charts = [b for b in blocks if b.get("kind") in ("chart", "section", "zoom")]
    rest = [b for b in blocks if b not in charts]
    if not charts:
        return layout_stack(cv, blocks, spec)
    top_h = 0
    if rest:
        nats = [_natural(cv, b, w) for b in rest]
        top_h = sum(nats) + tk.gap(1.0) * len(rest)
    ch = (h - top_h - tk.gap(1.2)) if h else None
    bottom = render_block(cv, (x, y, w, ch), charts[0], tk)
    yy = bottom + tk.gap(1.2)
    for b in rest:
        yy = render_block(cv, (x, yy, w, None), b, tk) + tk.gap(1.0)
    return yy


# ---------------------------------------------------------------- 并列分栏 + 通栏
def layout_banded(cv, blocks, spec):
    """上部若干块并列分栏，下部若干块通栏。

    典型场景：两条链路左右并列对照，下面通栏放指标卡 / 结论 / 依据。
    blocks 用 side: "row"（进并列区）/ "band"（进通栏区）指定；
    未指定时按「前 2 块并列、其余通栏」处理。
    """
    tk = cv.tk
    x, y, w, h = cv.body_box()
    if not blocks:
        return y
    if any(b.get("side") in ("row", "band") for b in blocks):
        top = [b for b in blocks if b.get("side") == "row"]
        rest = [b for b in blocks if b.get("side") != "row"]
    else:
        top, rest = blocks[:2], blocks[2:]
    if not top or not rest:
        return layout_stack(cv, blocks, spec)
    gut = tk.gap(1.8)
    cw = (w - gut * (len(top) - 1)) / len(top)
    nats_top = [_natural(cv, b, cw) for b in top]
    nats_rest = [_natural(cv, b, w) for b in rest]
    g = tk.gap(1.4)
    if h:
        rest_nat = sum(nats_rest) + g * (len(rest) - 1)
        top_avail = h - rest_nat - tk.gap(1.6)
        if top_avail < max(nats_top):
            raise Overflow("构图放不下：并列区需 %.0f，通栏区占 %.0f，可用 %.0f"
                             % (max(nats_top), rest_nat, h))
        top_h = min(top_avail, max(nats_top) * 1.35)
        rest_hs, rg = nats_rest, g
    else:
        top_h = max(nats_top)
        rest_hs, rg = nats_rest, g
    for k, b in enumerate(top):
        bx = x + k * (cw + gut)
        render_block(cv, (bx, y, cw, top_h), b, tk)
    yy = y + top_h + tk.gap(1.6)
    for b, hh in zip(rest, rest_hs):
        yy = render_block(cv, (x, yy, w, hh), b, tk) + rg
    return yy - rg


LAYOUTS = {
    "center": layout_center,
    "split": layout_split,
    "stack": layout_stack,
    "narrative": layout_narrative,
    "section": layout_section,
    "main-aside": layout_main_aside,
    "data-story": layout_data_story,
    "grid": layout_grid,
    "banded": layout_banded,
}


def normalize(layout):
    if layout is None:
        return None
    t = str(layout).strip().lower().replace("_", "-")
    alias = {"中心式": "center", "左右对照": "split", "上下递进": "stack",
             "纵向叙事": "narrative", "空间剖面": "section", "主图加侧栏": "main-aside",
             "数据叙事": "data-story", "并列通栏": "banded", "矩阵网格": "grid",
             "mainaside": "main-aside", "datastory": "data-story", "矩阵": "grid"}
    t = alias.get(t, t)
    if t not in LAYOUTS:
        raise SystemExit("未知构图: %s（可用: %s）" % (layout, ", ".join(LAYOUT_IDS)))
    return t


def _natural(cv, blk, w):
    """在给定宽度下估算组件自然高度（用于分配行高）。"""
    tk = cv.tk
    kind = blk.get("kind")
    pad = tk.pad(1)
    fs = {"h1": tk.fs("h1"), "h2": tk.fs("h2"), "h3": tk.fs("h3"),
          "body": tk.fs("body"), "cap": tk.fs("cap")}
    if kind == "row":
        label_w = blk.get("label_width") or max(96 * tk.scale, w * 0.17)
        note_w = (blk.get("note_width") or w * 0.24) if blk.get("note") else 0
        glyph_w = (blk.get("glyph_width") or max(150 * tk.scale, w * 0.20)) \
            if (blk.get("glyph", True) and not blk.get("note")) else 0
        body_w = w - 2 * pad - label_w - (note_w + tk.gap(0.8) if note_w else 0) \
            - (glyph_w + tk.gap(0.8) if glyph_w else 0)
        lab = PR.wrap(blk.get("label", ""), label_w - 8 * tk.scale, fs["h2"])
        tx = PR.wrap(blk.get("text", ""), max(80 * tk.scale, body_w), fs["h3"])
        return max(tk.pad(2), PR.block_h(lab, fs["h2"], tk.lh())
                   + (fs["cap"] * 2.0 if blk.get("kicker") else 0) + 10 * tk.scale,
                   PR.block_h(tx, fs["h3"], tk.lh()) + tk.pad(2))
    if kind == "card":
        lab = PR.wrap(blk.get("label", ""), w - tk.pad(2) - 34 * tk.scale, fs["h2"])
        tx = PR.wrap(blk.get("text", ""), w - tk.pad(2), fs["body"])
        return tk.pad(1) * 2 + PR.block_h(lab, fs["h2"], tk.lh()) + \
            (tk.gap(0.4) + PR.block_h(tx, fs["body"], tk.lh()) if blk.get("text") else 0)
    if kind == "chain":
        if not (blk.get("nodes") or []):
            return 0
        geo = chain_layout(blk, w, tk)
        fsl, fst = geo["fs_l"], geo["fs_t"]
        nh = 0
        for nd in blk.get("nodes") or []:
            lab = PR.wrap(nd.get("label", ""), geo["nw"] - 2 * geo["node_wpad"], fsl)
            tx = PR.wrap(nd.get("text", ""), geo["nw"] - 2 * geo["node_wpad"], fst)
            nh = max(nh, tk.pad(1.6) + PR.block_h(lab, fsl, tk.lh())
                     + (tk.gap(0.35) + PR.block_h(tx, fst, tk.lh())
                        if nd.get("text") else 0))
        lab_h = max([PR.block_h(l, geo["fs_e"], tk.lh())
                     for l in chain_edge_lines(blk, w, tk, geo)] or [0])
        if lab_h and geo["long"]:
            lab_h += 2 * geo["ebox_y"]
        title_h = (fst * 2.2 + geo["tgap"]) if (blk.get("title") or blk.get("start_type")) else 0
        return geo["pad"] * 2 + title_h + nh + (geo["etop"] + lab_h if lab_h else 0)
    if kind == "timeline":
        items = blk.get("items") or []
        if not items:
            return 0
        if timeline_dir(blk, w, tk) == "h":
            n = len(items)
            slot = w / n
            cw = slot - tk.gap(0.5)
            hs = []
            for it in items:
                lab = PR.wrap(it.get("label", ""), cw - 2 * pad, fs["h3"])
                tx = PR.wrap(it.get("text", ""), cw - 2 * pad, fs["cap"])
                hs.append(2 * pad + PR.block_h(lab, fs["h3"], tk.lh()) + tk.gap(0.4)
                          + PR.block_h(tx, fs["cap"], tk.lh()))
            return max(hs[0::2] or [0]) + tk.gap(2.2) + max(hs[1::2] or [0])
        # 竖排：与 comp_timeline 同一套宽度口径（内容收缩 + 整组居中）
        ax_off = int(blk.get("axis_x") or 150 * tk.scale)
        card_x_off = ax_off + tk.gap(1.4)
        avail = w - card_x_off
        need = 0.0
        for it in items:
            for para in str(it.get("text", "")).split("\n"):
                need = max(need, PR.tw(para, fs["cap"]))
        card_w = min(avail, max(need + 2 * pad, min(avail, 0.46 * w)))
        tot = 0
        for it in items:
            lab = PR.wrap(it.get("label", ""), ax_off - tk.gap(1.6), fs["h3"])
            tx = PR.wrap(it.get("text", ""), card_w - 2 * pad, fs["cap"])
            tot += max(tk.pad(2.4), PR.block_h(tx, fs["cap"], tk.lh()) + 2 * pad,
                       PR.block_h(lab, fs["h3"], tk.lh()) + 2 * pad)
        return tot
    if kind == "compare":
        rows = blk.get("rows") or []
        gut = tk.gap(1.6)
        colw = (w - gut) / 2
        tot = (fs["h2"] * 2.3 + tk.gap(0.6)) if (blk.get("left_title") or blk.get("right_title")) else 0
        for r in rows:
            ll = PR.wrap(r.get("left", ""), colw - 2 * pad - 30 * tk.scale, fs["h3"])
            rl = PR.wrap(r.get("right", ""), colw - 2 * pad - 30 * tk.scale, fs["h3"])
            tot += max(tk.pad(2.4), PR.block_h(ll, fs["h3"], tk.lh()) + 2 * pad,
                       PR.block_h(rl, fs["h3"], tk.lh()) + 2 * pad)
        return tot + tk.gap(0.8) * max(0, len(rows) - 1)
    if kind == "table":
        cols = blk.get("columns") or []
        rows = blk.get("rows") or []
        if not cols or not rows:
            return 0
        weights = [float(c.get("weight", 1)) for c in cols]
        tot_w = sum(weights) or 1.0
        ws = [w * wt / tot_w for wt in weights]
        gap = tk.gap(0.5)
        tot = fs["h3"] * 2.4 + tk.gap(0.6)
        for r in rows:
            cells = [PR.wrap(r.get(c["key"], ""), ws[i] - gap - 2 * pad, fs["body"])
                     for i, c in enumerate(cols)]
            tot += max(PR.block_h(cl, fs["body"], tk.lh()) for cl in cells) + 2 * pad
        return tot + tk.gap(0.5) * max(0, len(rows) - 1)
    if kind == "metrics":
        items = blk.get("items") or []
        if not items:
            return 0
        cons_h = (tk.gap(1.0) + fs["cap"] * 2.2) if blk.get("constraint") else 0
        if w < 460 * tk.scale and len(items) > 1:
            gap = tk.gap(0.9)
            tot = 0
            for m in items:
                lab = PR.wrap(m.get("label", ""), w - 2 * pad, fs["h3"])
                val = PR.wrap(str(m.get("value", "")), w - 2 * pad, fs["h1"]) if m.get("value") else []
                note = PR.wrap(m.get("note", ""), w - 2 * pad, fs["cap"]) if m.get("note") else []
                tot += 2 * pad + PR.block_h(lab, fs["h3"], tk.lh()) \
                    + (tk.gap(0.3) + PR.block_h(val, fs["h1"], tk.lh()) if val else 0) \
                    + (tk.gap(0.3) + PR.block_h(note, fs["cap"], tk.lh()) if note else 0)
            return tot + gap * (len(items) - 1) + cons_h
        gap = tk.gap(1.1)
        cw = (w - gap * (len(items) - 1)) / len(items)
        hh = 0
        for m in items:
            lab = PR.wrap(m.get("label", ""), cw - 2 * pad, fs["h3"])
            val = PR.wrap(str(m.get("value", "")), cw - 2 * pad, fs["h1"]) if m.get("value") else []
            note = PR.wrap(m.get("note", ""), cw - 2 * pad, fs["cap"]) if m.get("note") else []
            hh = max(hh, 2 * pad + PR.block_h(lab, fs["h3"], tk.lh())
                     + (tk.gap(0.3) + PR.block_h(val, fs["h1"], tk.lh()) if val else 0)
                     + (tk.gap(0.3) + PR.block_h(note, fs["cap"], tk.lh()) if note else 0))
        return hh + ((tk.gap(1.0) + fs["cap"] * 2.2) if blk.get("constraint") else 0)
    if kind == "bignum":
        val = str(blk.get("value", "（待填）"))
        tot = 2 * pad + fs["h1"] * 1.9 * 1.15 + tk.gap(0.4) + fs["h3"] * 1.4
        if blk.get("note"):
            tot += tk.gap(0.3) + PR.block_h(PR.wrap(blk["note"], w - 2 * pad, fs["cap"]),
                                            fs["cap"], tk.lh())
        return tot
    if kind == "keypoint":
        tx = PR.wrap(blk.get("text", ""), w - 2 * tk.pad(1.2) - 26 * tk.scale, fs["h3"])
        return 2 * tk.pad(1.2) + (fs["cap"] * 1.8 if blk.get("label") else 0) \
            + PR.block_h(tx, fs["h3"], tk.lh())
    if kind == "evidence":
        items = blk.get("items") or []
        if not items:
            return 0
        note_w = blk.get("note_width") or max(190 * tk.scale, w * 0.24)
        body_w = w - note_w - tk.gap(0.9)
        tot = fs["cap"] * 2.2
        for it in items:
            claim = PR.wrap(it.get("claim", ""), body_w - 2 * pad - 76 * tk.scale, fs["body"])
            src = PR.wrap(it.get("source", "（待填）"), note_w - 2 * pad, fs["cap"])
            tot += max(2 * pad + PR.block_h(claim, fs["body"], tk.lh()),
                       2 * pad + PR.block_h(src, fs["cap"], tk.lh()))
        return tot + tk.gap(0.7) * max(0, len(items) - 1)
    if kind == "sidenote":
        tx = PR.wrap(blk.get("text", ""), w - 2 * tk.pad(1.1), fs["cap"])
        return 2 * tk.pad(1.1) + (fs["h3"] * 1.6 if blk.get("title") else 0) \
            + PR.block_h(tx, fs["cap"], tk.lh())
    if kind == "divider":
        return fs["h3"] * 2.0
    if kind in ("chart", "section", "zoom"):
        return 240 * tk.scale
    if kind == "mechanism":
        parts = blk.get("parts") or []
        if not parts:
            return 0
        gap = tk.gap(2.2)
        nw = (w - 2 * pad - (len(parts) - 1) * gap) / len(parts)
        gw = min(nw * 0.62, 132 * tk.scale)
        return 2 * pad + gw + tk.gap(0.6) + max(
            PR.block_h(PR.wrap(p.get("label", ""), nw - 2 * pad, fs["h3"]), fs["h3"], tk.lh())
            + PR.block_h(PR.wrap(p.get("text", ""), nw - 2 * pad, fs["cap"]), fs["cap"], tk.lh())
            for p in parts)
    if kind == "network":
        nodes = blk.get("nodes") or []
        if not nodes:
            return 0
        cols = max(1, blk.get("cols") or (max(int(nd.get("col", i)) for i, nd in enumerate(nodes)) + 1))
        rows = max(1, blk.get("rows") or (max(int(nd.get("row", 0)) for nd in nodes) + 1))
        return 2 * pad + rows * 56 * tk.scale + (rows - 1) * tk.gap(1.4)
    return 120 * tk.scale
