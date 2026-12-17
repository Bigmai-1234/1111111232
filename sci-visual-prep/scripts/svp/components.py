# -*- coding: utf-8 -*-
"""
components.py —— 高级组件库

每个组件只负责"在一个给定盒子里把一类信息画清楚"，不做任何版式决策。
组件签名统一为：comp(cv, box, blk, tk) -> 实际底边 y
  cv  : Canvas（用于 add 分组与主题信息）
  box : (x, y, w, h) 该组件可用的盒子；h 为 None 时按自然高度排
  blk : 该组件的字段字典（见 references/components.md）
  tk  : Tokens

组件清单（13 类要求 + 3 个基础件）：
  结构类  row / card / chain / network / mechanism
  关系类  compare / timeline / table
  数据类  chart / bignum / metrics
  空间类  section / zoom
  叙事类  keypoint / evidence / sidenote / divider
"""

from . import palette as P
from . import primitives as PR
from .glyphs import glyph, pick


def _tone(blk, key="tone", default=None):
    t = blk.get(key, default)
    return P.resolve_tag(t, blk.get(key.replace("tone", "tag")))


def _vcenter(y, h, content_h):
    return y + max(0, (h - content_h) / 2)


# ================================================================ 结构类
def comp_card(cv, box, blk, tk):
    """通用卡：编号 + 标题 + 说明。"""
    x, y, w, h = box
    tag = _tone(blk, default="frame")
    fg = PR.sem_ink(tk, tag)
    fs_l, fs_t = tk.fs("h2"), tk.fs("body")
    lab = PR.wrap(blk.get("label", ""), w - tk.pad(2) - 34 * tk.scale, fs_l)
    tx = PR.wrap(blk.get("text", ""), w - tk.pad(2), fs_t)
    nat = tk.pad(1) * 2 + PR.block_h(lab, fs_l, tk.lh()) + (tk.gap(0.4) + PR.block_h(tx, fs_t, tk.lh())
                                                             if blk.get("text") else 0)
    h = h or nat
    s, ink = PR.semantic_card(x, y, w, h, tag, tk)
    cy = _vcenter(y, h, nat)
    if blk.get("badge") is not False:
        r = 12 * tk.scale
        s += PR.badge(x + tk.pad(1) + r, cy + r + 2 * tk.scale, r, blk.get("badge") or "",
                      fg, tk.c("surface"), tk.badge_style(), fs=max(12.0 * tk.scale, r * 0.8))
        tx0 = x + tk.pad(1) + 2 * r + 10 * tk.scale
    else:
        tx0 = x + tk.pad(1)
    s += PR.tblock(tx0, cy + tk.pad(1) - 4 * tk.scale, lab, fs_l, ink, weight=tk.weight("h2"))
    if blk.get("text"):
        s += PR.tblock(x + tk.pad(1), cy + tk.pad(1) - 4 * tk.scale
                       + PR.block_h(lab, fs_l, tk.lh()) + tk.gap(0.4), tx, fs_t, ink)
    cv.add(s, "node")
    return y + h


def comp_row(cv, box, blk, tk):
    """结构行：左侧标签区 + 中间说明 + 右侧图示或依据栏。

    fields: label, text, tone, kicker, glyph, figure_label, note, note_title, badge
    """
    x, y, w, h = box
    tag = _tone(blk, default="frame")
    fg = PR.sem_ink(tk, tag)
    pad = tk.pad(1)
    label_w = blk.get("label_width") or max(96 * tk.scale, w * 0.17)
    has_note = bool(blk.get("note"))
    has_glyph = bool(blk.get("glyph", True)) and not has_note
    note_w = blk.get("note_width") or (w * 0.24 if has_note else 0)
    glyph_w = (blk.get("glyph_width") or max(150 * tk.scale, w * 0.20)) if has_glyph else 0
    body_w = w - 2 * pad - label_w - (note_w + tk.gap(0.8) if has_note else 0) \
        - (glyph_w + tk.gap(0.8) if has_glyph else 0)
    fs_l, fs_t, fs_c = tk.fs("h2"), tk.fs("h3"), tk.fs("cap")
    lab = PR.wrap(blk.get("label", ""), label_w - 8 * tk.scale, fs_l)
    tx = PR.wrap(blk.get("text", ""), max(80 * tk.scale, body_w), fs_t)
    nl = PR.wrap(blk.get("note", ""), note_w - 2 * pad, fs_c) if has_note else []
    nat = max(tk.pad(2),
              PR.block_h(lab, fs_l, tk.lh()) + (fs_c * 2.0 if blk.get("kicker") else 0) + 10 * tk.scale,
              PR.block_h(tx, fs_t, tk.lh()) + tk.pad(2),
              (PR.block_h(nl, fs_c, tk.lh()) + tk.pad(2)) if nl else 0)
    h = h or nat
    s, ink = PR.semantic_card(x, y, w, h, tag, tk)
    # 标签区
    ly = _vcenter(y, h, PR.block_h(lab, fs_l, tk.lh()) + (fs_c * 2.0 if blk.get("kicker") else 0))
    if blk.get("kicker"):
        kw = PR.tw(blk["kicker"], fs_c) + 18 * tk.scale
        kh = fs_c * 1.9
        s += PR.rect(x + pad, ly, kw, kh, PR.sem_fill(tk, tag, 2), tk.radius("chip"))
        s += PR.txt(x + pad + kw / 2, ly + kh * 0.70, blk["kicker"], fs_c, ink,
                    anchor="middle", weight="700")
        ly += kh + 6 * tk.scale
    s += PR.tblock(x + pad, ly, lab, fs_l, ink, weight=tk.weight("h2"))
    # 竖分隔
    bx = x + pad + label_w
    if h > tk.pad(2.4):
        s += PR.rect(bx - tk.gap(0.5), y + pad * 0.9, max(1.0, tk.lw() * 0.7), h - pad * 1.8,
                     fg, 0, opacity=0.28)
    # 说明
    s += PR.tblock(bx, _vcenter(y, h, PR.block_h(tx, fs_t, tk.lh())), tx, fs_t, ink,
                   weight=tk.weight("h3"))
    # 图示
    if has_glyph:
        gx = x + w - pad - glyph_w
        gy = y + pad * 0.7
        gh = h - pad * 1.4
        s += PR.rect(gx, gy, glyph_w, gh, tk.c("surface"), tk.radius("chip"),
                     stroke=fg, sw=tk.lw(), stroke_op=0.20)
        cap = blk.get("figure_label")
        if cap:
            s += PR.txt(gx + tk.pad(0.6), gy + fs_c * 1.25, cap, fs_c, ink, weight="700")
            b = (gx + tk.pad(0.6), gy + fs_c * 1.7, glyph_w - tk.pad(1.2), gh - fs_c * 2.1)
        else:
            b = (gx + tk.pad(0.6), gy + tk.pad(0.6), glyph_w - tk.pad(1.2), gh - tk.pad(1.2))
        kind = pick(blk.get("glyph"), str(blk.get("tone", "")).split(":")[0])
        s += glyph(kind, b[0], b[1], b[2], b[3], tag, tk)
    # 依据栏
    if has_note:
        nx = x + w - pad - note_w
        ns = PR.rect(nx, y, note_w, h, tk.c("surface"), tk.radius("chip"),
                     stroke=PR.sem_ink(tk, 31), sw=tk.lw(), stroke_op=0.5,
                     dash="6 4" if blk.get("note_dashed", True) else None)
        if nl:
            ns += PR.tblock(nx + pad, _vcenter(y, h, PR.block_h(nl, fs_c, tk.lh())), nl, fs_c,
                            PR.sem_ink(tk, 31))
        else:
            ns += PR.txt(nx + note_w / 2, y + h / 2 + fs_c * 0.36, "（待填）", fs_c,
                         PR.sem_ink(tk, 31), anchor="middle")
        s += ns
    cv.add(s, "node")
    return y + h


EDGE_LONG = 10        # 边标注字数 ≥ 此值 → 整句「因为…所以…」，走长标注模式


def chain_layout(blk, w, tk):
    """链的几何与标注折行口径：comp_chain 与 layouts._natural 共用，避免两处漂移。

    两种边标注模式：
      short：边只写「决定」「实现」这类短标签，字号 cap、按箭头间距折行；
      long ：边写成整句「因为…，所以…」。加宽箭头间距，标注放宽到**一个节点位**
             （相邻标注按 nw+gap 等距排布，不会相撞），字号用正文字号。
    """
    edges = blk.get("edges") or []
    n = max(1, len(blk.get("nodes") or []))
    is_long = any(len(str(e or "")) >= EDGE_LONG for e in edges)
    # 长标注模式收紧卡片内边距：因果句子本身已经占了三行，内边距再给足就挤不下了
    pad = tk.pad(0.8) if is_long else tk.pad(1)
    inner_w = w - 2 * pad
    base_gap = max(tk.gap(1.6), min(inner_w * 0.07, 56 * tk.scale))
    gap = blk.get("gap") or (
        max(base_gap, min(inner_w * 0.125, 142 * tk.scale)) if is_long else base_gap)
    nw = (inner_w - (n - 1) * gap) / n
    slot = nw + gap
    return {
        "long": is_long, "pad": pad, "inner_w": inner_w, "n": n, "gap": gap, "nw": nw,
        "fs_l": tk.fs("body") if nw < 130 * tk.scale else tk.fs("h3"),
        "fs_t": tk.fs("cap"),
        "fs_e": tk.fs("body") if is_long else tk.fs("cap"),
        "node_wpad": (10 * tk.scale) if is_long else pad,
        "ewrap": max(140 * tk.scale, slot - 16 * tk.scale) if is_long
        else max(40 * tk.scale, gap - 6 * tk.scale),
        "ebox_x": 10 * tk.scale if is_long else 0,
        "ebox_y": 3.5 * tk.scale if is_long else 0,
        "etop": tk.gap(0.35) if is_long else tk.gap(0.5),
        "tgap": tk.gap(0.35) if is_long else tk.gap(0.5),
    }


def chain_edge_lines(blk, w, tk, geo=None):
    """边标注逐条折行。长标注按「一个节点位」宽度折行，字号用正文字号。"""
    geo = geo or chain_layout(blk, w, tk)
    return [PR.wrap(e, geo["ewrap"] - 2 * geo["ebox_x"], geo["fs_e"])
            for e in (blk.get("edges") or [])]


def comp_chain(cv, box, blk, tk):
    """链：节点 + 箭头 + 因果标注。

    fields: nodes[{label,text,tone}], edges[], title, start_type, start_tone, container

    动画粒度：按「首节点 → 箭头(含标注) → 下一节点 → …」逐段 cv.add，
    视频播放时节点沿链逐个点亮，而不是整条链一次性出现。
    """
    x, y, w, h = box
    nodes = blk.get("nodes") or []
    edges = blk.get("edges") or []
    if not nodes:
        return y
    geo = chain_layout(blk, w, tk)
    pad, n, nw, gap = geo["pad"], geo["n"], geo["nw"], geo["gap"]
    fs_l, fs_t, fs_e = geo["fs_l"], geo["fs_t"], geo["fs_e"]
    long_e = geo["long"]
    title_h = (fs_t * 2.2 + geo["tgap"]) if (blk.get("title") or blk.get("start_type")) else 0
    pre = []
    for nd in nodes:
        tag = P.resolve_tag(nd.get("tone"), nd.get("tag"))
        pre.append((tag, PR.wrap(nd.get("label", ""), nw - 2 * geo["node_wpad"], fs_l),
                    PR.wrap(nd.get("text", ""), nw - 2 * geo["node_wpad"], fs_t)))
    nh = max(tk.pad(1.6) + PR.block_h(p[1], fs_l, tk.lh())
             + (tk.gap(0.35) + PR.block_h(p[2], fs_t, tk.lh()) if p[2] and p[2] != [""] else 0)
             for p in pre)
    lab_lines = chain_edge_lines(blk, w, tk, geo)
    lab_h = max([PR.block_h(l, fs_e, tk.lh()) for l in lab_lines] or [0])
    if lab_h and long_e:
        lab_h += 2 * geo["ebox_y"]
    etop = geo["etop"]
    nat = pad * 2 + title_h + nh + (etop + lab_h if lab_h else 0)
    h = h or nat
    # 容器框 + 链标题（title / start_type）跟着第一个节点一起出现，避免空框停留
    head = PR.neutral_card(x, y, w, h, tk) if blk.get("container", True) else ""
    yy = y + pad
    if title_h:
        if blk.get("title"):
            ps, _ = PR.pill(x + pad, yy, blk["title"], fs_t, tk.c("brand"), tk.c("surface"),
                            h=fs_t * 2.1, pad=12 * tk.scale)
            head += ps
        if blk.get("start_type"):
            stag = P.resolve_tag(blk.get("start_tone"), None)
            sw_ = PR.tw(blk["start_type"], fs_t) + 24 * tk.scale
            head += PR.rect(x + w - pad - sw_, yy, sw_, fs_t * 2.1, PR.sem_ink(tk, stag),
                            tk.radius("chip"))
            head += PR.txt(x + w - pad - sw_ / 2, yy + fs_t * 1.42, blk["start_type"], fs_t,
                           tk.c("surface"), anchor="middle", weight="700")
        yy += title_h
    cy = yy + nh / 2
    node_frags, edge_frags = [], []
    for i, (tag, lab, tx) in enumerate(pre):
        nx = x + pad + i * (nw + gap)
        node_h = tk.pad(1.6) + PR.block_h(lab, fs_l, tk.lh()) + \
            (tk.gap(0.35) + PR.block_h(tx, fs_t, tk.lh()) if tx and tx != [""] else 0)
        ny = yy + (nh - node_h) / 2
        cs, ink = PR.semantic_card(nx, ny, nw, node_h, tag, tk)
        cs += PR.tblock(nx + nw / 2, ny + tk.pad(0.8), lab, fs_l, ink, anchor="middle",
                        weight=tk.weight("h3"))
        if tx and tx != [""]:
            cs += PR.tblock(nx + nw / 2, ny + tk.pad(0.8) + PR.block_h(lab, fs_l, tk.lh())
                            + tk.gap(0.35), tx, fs_t, ink, anchor="middle")
        node_frags.append(cs)
        if i < n - 1:
            a1, a2 = nx + nw + 6 * tk.scale, nx + nw + gap - 6 * tk.scale
            ef = PR.arrow(a1, cy, a2, cy, tk.c("ink3"), tk.lw(strong=True),
                          tk.arrow_head(), tk.arrow_style(), tk.c("surface"))
            if i < len(lab_lines) and edges[i]:
                lines = lab_lines[i]
                tx0 = (a1 + a2) / 2
                ty0 = yy + nh + etop
                if long_e:
                    bw = max(PR.tw(ln, fs_e) for ln in lines) + 2 * geo["ebox_x"]
                    bh = PR.block_h(lines, fs_e, tk.lh()) + 2 * geo["ebox_y"]
                    ef += PR.rect(tx0 - bw / 2, ty0, bw, bh, tk.c("surface2"),
                                  tk.radius("chip"), stroke=tk.c("line"), sw=1.0)
                    ef += PR.tblock(tx0, ty0 + geo["ebox_y"], lines, fs_e, tk.c("ink2"),
                                    anchor="middle", weight="500")
                else:
                    ef += PR.tblock(tx0, ty0, lines, fs_e, tk.c("ink2"),
                                    anchor="middle", weight="600")
            edge_frags.append(ef)
    cv.add(head + node_frags[0], "node")
    for i in range(n - 1):
        if edge_frags[i]:
            cv.add(edge_frags[i], "edge")
        cv.add(node_frags[i + 1], "node")
    return y + h


def comp_network(cv, box, blk, tk):
    """因果网络：节点按网格排布，边为有向连线（支持分支与汇合）。

    fields: nodes[{id,label,tone,col,row}], edges[{from,to,label,kind}]

    动画粒度：每个节点单独分组；指向它的边紧挨着它先出现（边 → 箭头指向的节点）。
    """
    x, y, w, h = box
    nodes = blk.get("nodes") or []
    edges = blk.get("edges") or []
    if not nodes:
        return y
    pad = tk.pad(1)
    fs_l, fs_c = tk.fs("h3"), tk.fs("cap")
    ids = [nd.get("id") for nd in nodes]
    cols = max(1, blk.get("cols") or (max(int(nd.get("col", i)) for i, nd in enumerate(nodes)) + 1))
    rows = max(1, blk.get("rows") or (max(int(nd.get("row", 0)) for nd in nodes) + 1))
    gx, gy = tk.gap(1.6), tk.gap(1.4)
    nw = (w - 2 * pad - (cols - 1) * gx) / cols
    nh = (h - 2 * pad - (rows - 1) * gy) / rows if h else 56 * tk.scale
    pos = {}
    for i, nd in enumerate(nodes):
        c = int(nd.get("col", i % cols))
        r = int(nd.get("row", i // cols))
        nx = x + pad + c * (nw + gx)
        ny = y + pad + r * (nh + gy)
        pos[nd.get("id")] = (nx, ny, nw, nh)
    edge_frags = {}
    for e in edges:
        a, b = pos.get(e.get("from")), pos.get(e.get("to"))
        if not a or not b:
            continue
        x1, y1 = a[0] + a[2], a[1] + a[3] / 2
        x2, y2 = b[0], b[1] + b[3] / 2
        if abs(x2 - x1) < 1:
            x1, x2 = a[0] + a[2] / 2, b[0] + b[2] / 2
            y1, y2 = a[1] + a[3], b[1]
        col = tk.c("ink3")
        ef = PR.arrow(x1 + 4 * tk.scale, y1, x2 - 4 * tk.scale, y2, col, tk.lw(strong=True),
                      tk.arrow_head(), tk.arrow_style(), tk.c("surface"))
        if e.get("label"):
            ef += PR.txt((x1 + x2) / 2, min(y1, y2) - 6 * tk.scale, e["label"], fs_c, col,
                         anchor="middle", weight="600")
        edge_frags.setdefault(e.get("to"), []).append(ef)
    for nd in nodes:
        nx, ny, nw_, nh_ = pos[nd.get("id")]
        for ef in edge_frags.get(nd.get("id"), []):
            cv.add(ef, "edge")
        tag = P.resolve_tag(nd.get("tone"), nd.get("tag"))
        cs, ink = PR.semantic_card(nx, ny, nw_, nh_, tag, tk)
        lab = PR.wrap(nd.get("label", ""), nw_ - 2 * pad, fs_l)
        cs += PR.tblock(nx + nw_ / 2, _vcenter(ny, nh_, PR.block_h(lab, fs_l, tk.lh())),
                        lab, fs_l, ink, anchor="middle", weight=tk.weight("h3"))
        cv.add(cs, "node")
    return y + (h or (2 * pad + rows * nh + (rows - 1) * gy))


def comp_mechanism(cv, box, blk, tk):
    """机制图：部件 + 作用流 + 结果。

    fields: parts[{label,text,tone,glyph}], flows[{from,to,label}]
    """
    x, y, w, h = box
    parts = blk.get("parts") or []
    if not parts:
        return y
    pad = tk.pad(1)
    fs_l, fs_t, fs_c = tk.fs("h3"), tk.fs("cap"), tk.fs("cap")
    n = len(parts)
    gap = tk.gap(2.2)
    nw = (w - 2 * pad - (n - 1) * gap) / n
    gw = min(nw * 0.62, 132 * tk.scale)
    pre = []
    for p in parts:
        tag = P.resolve_tag(p.get("tone"), p.get("tag"))
        pre.append((tag, PR.wrap(p.get("label", ""), nw - 2 * pad, fs_l),
                    PR.wrap(p.get("text", ""), nw - 2 * pad, fs_t)))
    nat = pad * 2 + gw + tk.gap(0.6) + max(
        PR.block_h(p[1], fs_l, tk.lh()) + PR.block_h(p[2], fs_t, tk.lh()) for p in pre)
    h = h or nat
    cy = y + pad + gw / 2
    for i, (tag, lab, tx) in enumerate(pre):
        nx = x + pad + i * (nw + gap)
        cs, ink = PR.semantic_card(nx, y + pad, nw, h - 2 * pad, tag, tk)
        cs += PR.rect(nx + pad * 0.6, y + pad * 1.6, nw - pad * 1.2, gw,
                      tk.c("surface"), tk.radius("chip"), stroke=ink, sw=tk.lw(), stroke_op=0.18)
        kind = pick(parts[i].get("glyph"), str(parts[i].get("tone", "")).split(":")[0], i)
        cs += glyph(kind, nx + pad * 0.9, y + pad * 1.9, nw - pad * 1.8, gw - pad * 0.6, tag, tk)
        cs += PR.tblock(nx + nw / 2, y + pad + gw + tk.gap(0.6), lab, fs_l, ink,
                        anchor="middle", weight=tk.weight("h3"))
        if tx and tx != [""]:
            cs += PR.tblock(nx + nw / 2, y + pad + gw + tk.gap(0.6)
                            + PR.block_h(lab, fs_l, tk.lh()), tx, fs_t, ink, anchor="middle")
        cv.add(cs, "node")
        if i < n - 1:
            a1, a2 = nx + nw + 5 * tk.scale, nx + nw + gap - 5 * tk.scale
            ef = PR.arrow(a1, cy, a2, cy, tk.c("ink3"), tk.lw(strong=True), tk.arrow_head(),
                          tk.arrow_style(), tk.c("surface"))
            fl = [f for f in (blk.get("flows") or []) if f.get("from") == i and f.get("to") == i + 1]
            if fl and fl[0].get("label"):
                ef += PR.txt((a1 + a2) / 2, cy - 8 * tk.scale, fl[0]["label"], fs_c,
                             tk.c("ink3"), anchor="middle", weight="600")
            cv.add(ef, "edge")
    return y + h


# ================================================================ 关系类
def comp_compare(cv, box, blk, tk):
    """对比图：两栏 + 中缝分隔线。

    fields: left_title, right_title, rows[{left,right,left_tone,right_tone}]
    """
    x, y, w, h = box
    rows = blk.get("rows") or []
    if not rows:
        return y
    pad = tk.pad(1)
    gut = tk.gap(1.6)
    colw = (w - gut) / 2
    fs_h, fs_b = tk.fs("h2"), tk.fs("h3")
    lt, rt = blk.get("left_title"), blk.get("right_title")
    head_h = (fs_h * 2.3 + tk.gap(0.6)) if (lt or rt) else 0
    pre = []
    for r in rows:
        ltag = P.resolve_tag(r.get("left_tone"), r.get("left_tag"))
        rtag = P.resolve_tag(r.get("right_tone"), r.get("right_tag"))
        ll = PR.wrap(r.get("left", ""), colw - 2 * pad - 30 * tk.scale, fs_b)
        rl = PR.wrap(r.get("right", ""), colw - 2 * pad - 30 * tk.scale, fs_b)
        pre.append((ltag, rtag, ll, rl,
                    max(tk.pad(2.4), PR.block_h(ll, fs_b, tk.lh()) + 2 * pad,
                        PR.block_h(rl, fs_b, tk.lh()) + 2 * pad)))
    nat = head_h + sum(p[4] for p in pre) + tk.gap(0.8) * (len(pre) - 1)
    h = h or nat
    head = ""
    yy = y
    if head_h:
        for k, ttl in ((0, lt), (1, rt)):
            if not ttl:
                continue
            cx = x + k * (colw + gut)
            head += PR.neutral_card(cx, yy, colw, fs_h * 2.3, tk)
            head += PR.rect(cx + pad * 0.8, yy + pad * 0.7, max(3.0, tk.lw(strong=True) * 2),
                            fs_h * 2.3 - pad * 1.4, tk.c("brand"), 0)
            head += PR.txt(cx + pad * 1.8, yy + fs_h * 2.3 / 2 + fs_h * 0.34, ttl, fs_h,
                           tk.c("ink"), weight=tk.weight("h2"))
        yy += head_h
    avail = (y + h) - yy
    rh = (avail - tk.gap(0.8) * (len(pre) - 1)) / len(pre) if h else None
    row_frags = []
    for i, (ltag, rtag, ll, rl, nh) in enumerate(pre):
        hh = rh if rh else nh
        frag = ""
        for k, (tag, lines) in enumerate(((ltag, ll), (rtag, rl))):
            cx = x + k * (colw + gut)
            cs, ink = PR.semantic_card(cx, yy, colw, hh, tag, tk)
            r = 11 * tk.scale
            cs += PR.badge(cx + pad + r, yy + hh / 2, r, "%02d" % (i + 1),
                           PR.sem_ink(tk, tag), tk.c("surface"), tk.badge_style(),
                           fs=max(12.0 * tk.scale, r * 0.8))
            cs += PR.tblock(cx + pad + 2 * r + 8 * tk.scale,
                            _vcenter(yy, hh, PR.block_h(lines, fs_b, tk.lh())),
                            lines, fs_b, ink, weight=tk.weight("h3"))
            frag += cs
        row_frags.append(frag)
        yy += hh + tk.gap(0.8)
    if len(pre) > 1:
        head += PR.vline(x + colw + gut / 2, y + head_h, yy - tk.gap(0.8),
                         tk.c("lineStrong"), tk.lw(), dash="5 5", op=0.7)
    if head:
        cv.add(head, "label")
    for frag in row_frags:
        cv.add(frag, "node")
    return y + h


def timeline_dir(blk, w, tk):
    """时间轴方向。显式 direction 优先；否则按"横排放不放得下"决定。

    横排的判据不是节点个数，而是**每张卡能分到多宽、最长文本会折成几行**：
      * 卡宽不足 150*scale → 文字会被挤成碎片，走竖排
      * 最长文本折行超过 3 行 → 卡片过高、上下交错会互相挤压，走竖排
    16:9 宽画布上，短文本的 6–7 节点时间轴应当横排，而不是竖排后右侧留白 70%。
    """
    d = blk.get("direction")
    if d in ("h", "v"):
        return d
    items = blk.get("items") or []
    n = len(items)
    if n == 0:
        return "h"
    pad = tk.pad(1)
    cw = w / n - tk.gap(0.5)
    if cw < 150 * tk.scale:
        return "v"
    fs_t = tk.fs("cap")
    worst = 0
    for it in items:
        worst = max(worst, len(PR.wrap(it.get("text", ""), cw - 2 * pad, fs_t)))
    return "h" if worst <= 3 else "v"


def comp_timeline(cv, box, blk, tk):
    """时间轴：横排（上下交错）或竖排（轴在左、卡片在右）。

    fields: items[{label,text,tone,note}], direction
    """
    x, y, w, h = box
    items = blk.get("items") or []
    if not items:
        return y
    n = len(items)
    d = timeline_dir(blk, w, tk)
    pad = tk.pad(1)
    fs_l, fs_t, fs_c = tk.fs("h3"), tk.fs("cap"), tk.fs("cap")
    if d == "h":
        slot = w / n
        cw = slot - tk.gap(0.5)
        pre = []
        for it in items:
            tag = P.resolve_tag(it.get("tone"), it.get("tag"))
            lab = PR.wrap(it.get("label", ""), cw - 2 * pad, fs_l)
            tx = PR.wrap(it.get("text", ""), cw - 2 * pad, fs_t)
            pre.append((tag, lab, tx, 2 * pad + PR.block_h(lab, fs_l, tk.lh())
                        + tk.gap(0.4) + PR.block_h(tx, fs_t, tk.lh())))
        ups = [p[3] for i, p in enumerate(pre) if i % 2 == 0] or [0]
        dns = [p[3] for i, p in enumerate(pre) if i % 2 == 1] or [0]
        nat = max(ups) + tk.gap(2.2) + max(dns)
        h = h or nat
        y0 = y + max(0.0, (h - nat) / 2)          # 在给定盒内垂直居中，不把内容顶在上沿
        y_axis = y0 + max(ups) + tk.gap(1.1)
        # 轴基线先出，之后每个节点（来向连接段 + 引线 + 徽章 + 卡片）逐个加入，
        # 视频播放时沿时间轴逐节点点亮
        cv.add(PR.path_line(x, y_axis, x + w, y_axis, tk.c("line"), tk.lw(strong=True)), "edge")
        cxs = [x + slot * (i + 0.5) for i in range(n)]
        for i, (tag, lab, tx, ch) in enumerate(pre):
            fg = PR.sem_ink(tk, tag)
            cx = cxs[i]
            bx = cx - cw / 2
            cy = (y_axis - tk.gap(0.9) - ch) if i % 2 == 0 else (y_axis + tk.gap(0.9))
            g = ""
            if i > 0:
                g += PR.path_line(cxs[i - 1], y_axis, cx, y_axis, fg, tk.lw(strong=True), op=0.75)
            cs, ink = PR.semantic_card(bx, cy, cw, ch, tag, tk)
            cs += PR.tblock(bx + pad, cy + pad, lab, fs_l, ink, weight=tk.weight("h3"))
            cs += PR.tblock(bx + pad, cy + pad + PR.block_h(lab, fs_l, tk.lh()) + tk.gap(0.4),
                            tx, fs_t, ink)
            g += cs
            g += PR.path_line(cx, y_axis - (14 * tk.scale if i % 2 == 0 else -14 * tk.scale),
                              cx, (cy + ch) if i % 2 == 0 else cy, fg, tk.lw())
            r = 13 * tk.scale
            g += PR.badge(cx, y_axis, r, "%02d" % (i + 1), fg, tk.c("surface"),
                          tk.badge_style(), fs=max(12.0 * tk.scale, r * 0.8))
            cv.add(g, "node")
        # 返回实际画到的底边（不是盒底）：svg() 靠它做整体垂直居中，
        # 若返回 y+h 会把"盒内留白"也算进内容，画布上下留白就不均了。
        return y0 + nat
    # 竖排：卡片宽度按内容收缩，整组（标签 + 轴 + 卡片）水平居中，避免右侧大片空白
    gap_ax = tk.gap(1.4)
    ax_off = int(blk.get("axis_x") or 150 * tk.scale)
    card_x_off = ax_off + gap_ax
    avail = w - card_x_off
    need = 0.0
    for it in items:
        for para in str(it.get("text", "")).split("\n"):
            need = max(need, PR.tw(para, fs_t))
    card_w = min(avail, max(need + 2 * pad, min(avail, 0.46 * w)))
    x0 = x + max(0.0, (w - (card_x_off + card_w)) / 2)
    ax = x0 + ax_off
    pre = []
    for it in items:
        tag = P.resolve_tag(it.get("tone"), it.get("tag"))
        lab = PR.wrap(it.get("label", ""), ax_off - tk.gap(1.6), fs_l)
        tx = PR.wrap(it.get("text", ""), card_w - 2 * pad, fs_t)
        pre.append((tag, lab, tx, max(tk.pad(2.4), PR.block_h(tx, fs_t, tk.lh()) + 2 * pad,
                                      PR.block_h(lab, fs_l, tk.lh()) + 2 * pad)))
    nat = sum(p[3] for p in pre)
    h = h or nat
    hh = (h / len(pre)) if h else None
    yy = y
    for i, (tag, lab, tx, ch) in enumerate(pre):
        c_h = max(ch, hh) if hh else ch
        if hh:
            c_h = hh
        fg = PR.sem_ink(tk, tag)
        cy = yy + c_h / 2
        g = ""
        if i > 0:
            g += PR.path_line(ax, cy - c_h / 2 - pre[i - 1][3] / 2 + 17 * tk.scale, ax,
                              cy - 17 * tk.scale, fg, tk.lw(strong=True))
        r = 15 * tk.scale
        g += PR.badge(ax, cy, r, "%02d" % (i + 1), fg, tk.c("surface"), tk.badge_style(),
                      fs=max(12.0 * tk.scale, r * 0.8))
        g += PR.tblock(ax - r - tk.gap(0.7), _vcenter(yy, c_h, PR.block_h(lab, fs_l, tk.lh())),
                       lab, fs_l, fg, anchor="end", weight=tk.weight("h3"))
        cs, ink = PR.semantic_card(x0 + card_x_off, yy, card_w, c_h, tag, tk)
        cs += PR.tblock(x0 + card_x_off + pad, _vcenter(yy, c_h, PR.block_h(tx, fs_t, tk.lh())),
                        tx, fs_t, ink)
        g += cs
        cv.add(g, "node")
        yy += c_h
    return y + h


def comp_table(cv, box, blk, tk):
    """表格：多列 + 首列加粗。

    fields: columns[{key,title,weight}], rows[{...}]
    """
    x, y, w, h = box
    cols = blk.get("columns") or []
    rows = blk.get("rows") or []
    if not cols or not rows:
        return y
    pad = tk.pad(1)
    fs_h, fs_b = tk.fs("h3"), tk.fs("body")
    weights = [float(c.get("weight", 1)) for c in cols]
    tot = sum(weights) or 1.0
    gap = tk.gap(0.5)
    ws = [w * wt / tot for wt in weights]
    head_h = fs_h * 2.4
    pre = []
    for r in rows:
        tag = P.resolve_tag(r.get("tone", "input"), r.get("tag"))
        cells = [PR.wrap(r.get(c["key"], ""), ws[i] - gap - 2 * pad, fs_b)
                 for i, c in enumerate(cols)]
        pre.append((tag, cells, max(PR.block_h(cl, fs_b, tk.lh()) for cl in cells) + 2 * pad))
    nat = head_h + tk.gap(0.6) + sum(p[2] for p in pre) + tk.gap(0.5) * (len(pre) - 1)
    h = h or nat
    head = ""
    cx = x
    for i, c in enumerate(cols):
        head += PR.neutral_card(cx, y, ws[i] - gap, head_h, tk)
        head += PR.txt(cx + (ws[i] - gap) / 2, y + head_h / 2 + fs_h * 0.34, c["title"], fs_h,
                       tk.c("ink"), anchor="middle", weight=tk.weight("h2"))
        cx += ws[i]
    cv.add(head, "label")
    yy = y + head_h + tk.gap(0.6)
    avail = (y + h) - yy
    rh = (avail - tk.gap(0.5) * (len(pre) - 1)) / len(pre) if h else None
    for tag, cells, nh in pre:
        hh = rh if rh else nh
        fg = PR.sem_ink(tk, tag)
        cx = x
        frag = ""
        for i in range(len(cols)):
            if i == 0:
                cs, ink = PR.semantic_card(cx, yy, ws[i] - gap, hh, tag, tk)
            else:
                ink = tk.c("ink2")
                cs = PR.rect(cx, yy, ws[i] - gap, hh, tk.c("surface"), tk.radius("chip"),
                             stroke=fg, sw=tk.lw(), stroke_op=0.18)
            cs += PR.tblock(cx + pad, _vcenter(yy, hh, PR.block_h(cells[i], fs_b, tk.lh())),
                            cells[i], fs_b, ink,
                            weight=tk.weight("h2") if i == 0 else tk.weight("body"))
            frag += cs
            cx += ws[i]
        cv.add(frag, "node")
        yy += hh + tk.gap(0.5)
    return y + h


# ================================================================ 数据类
def comp_chart(cv, box, blk, tk):
    """数据图表：忠实呈现 spec 给出的数值，不做任何美化性改动。

    fields: kind(bar|line|scatter|grouped), categories[], series[{name,values,tone}],
            unit, y_label, note, zero_base(默认 true)
    """
    x, y, w, h = box
    cats = blk.get("categories") or []
    series = blk.get("series") or []
    kind = blk.get("kind", "bar")
    if not series:
        return y
    pad = tk.pad(1)
    fs_c, fs_t = tk.fs("cap"), tk.fs("cap")
    label_w = 46 * tk.scale
    bottom_h = fs_c * 2.6
    top_h = fs_t * 2.0
    px, py = x + pad + label_w, y + pad + top_h
    pw = w - 2 * pad - label_w
    ph = (h or 240 * tk.scale) - 2 * pad - top_h - bottom_h
    vals = [float(v) for s in series for v in (s.get("values") or []) if v is not None]
    if not vals:
        return y
    vmax, vmin = max(vals), min(vals)
    if blk.get("zero_base", True):
        vmin = min(0.0, vmin)
    span = (vmax - vmin) or 1.0
    s = PR.rect(px, py, pw, ph, tk.c("surface"), 0)
    # 网格与刻度
    ticks = 4
    for i in range(ticks + 1):
        gy = py + ph * i / ticks
        s += PR.hline(px, gy, px + pw, tk.c("line2"), tk.lw() * 0.6)
        tv = vmax - span * i / ticks
        s += PR.txt(px - 8 * tk.scale, gy + fs_c * 0.36, ("%g" % round(tv, 4)), fs_c,
                    tk.c("ink4"), anchor="end")
    if vmin < 0:
        zy = py + ph * (vmax / span)
        s += PR.hline(px, zy, px + pw, tk.c("lineStrong"), tk.lw())
    n_ser = len(series)
    n_cat = max(1, len(cats) or max(len(s.get("values") or []) for s in series))
    slot = pw / n_cat
    # 图例
    lx = px
    for si, ser in enumerate(series):
        tag = P.resolve_tag(ser.get("tone"), ser.get("tag"))
        fg = PR.sem_ink(tk, tag)
        s += PR.rect(lx, y + pad + fs_t * 0.35, fs_t * 0.7, fs_t * 0.7, fg, tk.radius("chip"))
        s += PR.txt(lx + fs_t * 1.1, y + pad + fs_t * 0.92, ser.get("name", "系列%d" % (si + 1)),
                    fs_t, tk.c("ink2"), weight="600")
        lx += PR.tw(ser.get("name", ""), fs_t) + fs_t * 2.6
    if kind in ("bar", "grouped"):
        bw = slot * 0.62 / n_ser
        for ci in range(n_cat):
            for si, ser in enumerate(series):
                vs = ser.get("values") or []
                if ci >= len(vs) or vs[ci] is None:
                    continue
                v = float(vs[ci])
                tag = P.resolve_tag(ser.get("tone"), ser.get("tag"))
                fg = PR.sem_ink(tk, tag)
                bx = px + slot * ci + slot * 0.19 + si * bw
                by = py + ph * (1 - (v - vmin) / span)
                bh = abs(py + ph * (1 - (0 - vmin) / span) - by)
                s += PR.rect(bx, min(by, py + ph * (1 - (0 - vmin) / span)), bw * 0.86,
                             max(1.5, bh), fg, tk.radius("chip"))
    elif kind == "line":
        for si, ser in enumerate(series):
            tag = P.resolve_tag(ser.get("tone"), ser.get("tag"))
            fg = PR.sem_ink(tk, tag)
            vs = ser.get("values") or []
            pts = []
            for ci, v in enumerate(vs):
                if v is None:
                    continue
                pts.append((px + slot * (ci + 0.5), py + ph * (1 - (float(v) - vmin) / span)))
            if len(pts) > 1:
                s += PR.polyline(pts, fg, tk.lw(strong=True))
            for p in pts:
                s += PR.circle(p[0], p[1], 3.4 * tk.scale, tk.c("surface"), stroke=fg,
                               sw=tk.lw())
    else:  # scatter
        for si, ser in enumerate(series):
            tag = P.resolve_tag(ser.get("tone"), ser.get("tag"))
            fg = PR.sem_ink(tk, tag)
            for p in (ser.get("points") or []):
                try:
                    xv, yv = float(p[0]), float(p[1])
                except Exception:
                    continue
                s += PR.circle(px + pw * xv, py + ph * (1 - (yv - vmin) / span),
                               3.6 * tk.scale, fg, fill_op=0.85)
    # 类目标签
    for ci in range(n_cat):
        if ci < len(cats):
            s += PR.txt(px + slot * (ci + 0.5), py + ph + fs_c * 1.4, str(cats[ci]), fs_c,
                        tk.c("ink3"), anchor="middle")
    if blk.get("unit"):
        s += PR.txt(x + pad, y + pad + fs_t * 0.92, blk["unit"], fs_c, tk.c("ink4"))
    if blk.get("note"):
        s += PR.txt(px + pw, py + ph + fs_c * 2.3, blk["note"], fs_c, tk.c("ink4"),
                    anchor="end")
    cv.add(s, "node")
    return y + (h or (2 * pad + top_h + ph + bottom_h))


def comp_bignum(cv, box, blk, tk):
    """数字强调：大号数值 + 单位 + 标签 + 口径。

    fields: value, unit, label, note, tone
    """
    x, y, w, h = box
    tag = _tone(blk, default="focus")
    fg = PR.sem_ink(tk, tag)
    pad = tk.pad(1)
    fs_v = tk.fs("h1") * 1.9
    fs_u, fs_l, fs_n = tk.fs("h3"), tk.fs("h3"), tk.fs("cap")
    val = str(blk.get("value", "（待填）"))
    vw = PR.tw(val, fs_v)
    uw = PR.tw(blk.get("unit", ""), fs_u) + 6 * tk.scale if blk.get("unit") else 0
    nat = 2 * pad + fs_v * 1.15 + tk.gap(0.4) + fs_l * 1.4 \
        + (tk.gap(0.3) + PR.block_h(PR.wrap(blk.get("note", ""), w - 2 * pad, fs_n), fs_n, tk.lh())
           if blk.get("note") else 0)
    h = h or nat
    s, ink = PR.semantic_card(x, y, w, h, tag, tk)
    cy = _vcenter(y, h, nat)
    s += PR.txt(x + pad, cy + pad + fs_v * 0.86, val, fs_v, ink, weight="700")
    if uw:
        s += PR.txt(x + pad + vw + 6 * tk.scale, cy + pad + fs_v * 0.86, blk["unit"], fs_u,
                    ink, weight="600")
    s += PR.txt(x + pad, cy + pad + fs_v * 1.15 + tk.gap(0.4) + fs_l * 0.9,
                blk.get("label", ""), fs_l, ink, weight=tk.weight("h2"))
    if blk.get("note"):
        nl = PR.wrap(blk["note"], w - 2 * pad, fs_n)
        s += PR.tblock(x + pad, cy + pad + fs_v * 1.15 + tk.gap(0.4) + fs_l * 1.4
                       + tk.gap(0.3), nl, fs_n, ink)
    cv.add(s, "node")
    return y + h


def comp_metrics(cv, box, blk, tk):
    """指标卡行 + 底部制约说明。窄栏（w < 阈值）时自动改为纵向堆叠。

    fields: items[{label,value,note,tone}], constraint
    """
    x, y, w, h = box
    items = blk.get("items") or []
    if not items:
        return y
    pad = tk.pad(1)
    n = len(items)
    fs_l, fs_v, fs_n = tk.fs("h3"), tk.fs("h1"), tk.fs("cap")
    vertical = w < 460 * tk.scale and n > 1
    if vertical:
        gap = tk.gap(0.9)
        pre = []
        for m in items:
            tag = P.resolve_tag(m.get("tone", "note"), m.get("tag"))
            lab = PR.wrap(m.get("label", ""), w - 2 * pad, fs_l)
            val = PR.wrap(str(m.get("value", "")), w - 2 * pad, fs_v) if m.get("value") else []
            note = PR.wrap(m.get("note", ""), w - 2 * pad, fs_n) if m.get("note") else []
            pre.append((tag, lab, val, note,
                        2 * pad + PR.block_h(lab, fs_l, tk.lh())
                        + (tk.gap(0.3) + PR.block_h(val, fs_v, tk.lh()) if val else 0)
                        + (tk.gap(0.3) + PR.block_h(note, fs_n, tk.lh()) if note else 0)))
        cons_h = (tk.gap(0.9) + fs_n * 2.2) if blk.get("constraint") else 0
        nat = sum(p[4] for p in pre) + gap * (n - 1) + cons_h
        h = h or nat
        rh = ((h - cons_h - gap * (n - 1)) / n) if h else None
        yy = y
        for tag, lab, val, note, nh in pre:
            hh = max(nh, rh) if rh else nh
            cs, ink = PR.semantic_card(x, yy, w, hh, tag, tk)
            cy = _vcenter(yy, hh, nh)
            cs += PR.circle(x + pad + 4 * tk.scale, cy + fs_l * 0.6, 3.6 * tk.scale, ink)
            cs += PR.tblock(x + pad + 14 * tk.scale, cy, lab, fs_l, ink, weight=tk.weight("h3"))
            yy2 = cy + PR.block_h(lab, fs_l, tk.lh())
            if val:
                yy2 += tk.gap(0.3)
                cs += PR.tblock(x + pad, yy2, val, fs_v, ink, weight="700")
                yy2 += PR.block_h(val, fs_v, tk.lh())
            if note:
                yy2 += tk.gap(0.3)
                cs += PR.tblock(x + pad, yy2, note, fs_n, ink)
            cv.add(cs, "node")
            yy += hh + gap
        if blk.get("constraint"):
            yc = yy - gap + tk.gap(0.9) + fs_n * 0.9
            cs = PR.rect(x, yc - fs_n * 1.1, w, fs_n * 2.2, tk.c("surface"), fs_n * 1.1,
                         stroke=PR.sem_ink(tk, 31), sw=tk.lw(), stroke_op=0.5)
            cs += PR.txt(x + w / 2, yc + fs_n * 0.36, blk["constraint"], fs_n,
                         PR.sem_ink(tk, 31), anchor="middle", weight="600")
            cv.add(cs, "label")
        return y + h
    gap = tk.gap(1.1)
    cw = (w - gap * (n - 1)) / n
    fs_l, fs_v, fs_n = tk.fs("h3"), tk.fs("h1"), tk.fs("cap")
    pre = []
    for m in items:
        tag = P.resolve_tag(m.get("tone", "note"), m.get("tag"))
        lab = PR.wrap(m.get("label", ""), cw - 2 * pad, fs_l)
        val = PR.wrap(str(m.get("value", "")), cw - 2 * pad, fs_v) if m.get("value") else []
        note = PR.wrap(m.get("note", ""), cw - 2 * pad, fs_n) if m.get("note") else []
        pre.append((tag, lab, val, note,
                    2 * pad + PR.block_h(lab, fs_l, tk.lh())
                    + (tk.gap(0.3) + PR.block_h(val, fs_v, tk.lh()) if val else 0)
                    + (tk.gap(0.3) + PR.block_h(note, fs_n, tk.lh()) if note else 0)))
    cons_h = (tk.gap(1.0) + fs_n * 2.2) if blk.get("constraint") else 0
    nat = max(p[4] for p in pre) + cons_h
    h = h or nat
    ch = (h - cons_h) if h else nat - cons_h
    cons = ""
    xs = []
    for i, (tag, lab, val, note, nh) in enumerate(pre):
        cx = x + i * (cw + gap)
        xs.append(cx + cw / 2)
        cs, ink = PR.semantic_card(cx, y, cw, ch, tag, tk)
        yy = _vcenter(y, ch, nh)
        cs += PR.circle(cx + pad + 4 * tk.scale, yy + fs_l * 0.6, 3.6 * tk.scale, ink)
        cs += PR.tblock(cx + pad + 14 * tk.scale, yy, lab, fs_l, ink, weight=tk.weight("h3"))
        yy += PR.block_h(lab, fs_l, tk.lh())
        if val:
            yy += tk.gap(0.3)
            cs += PR.tblock(cx + pad, yy, val, fs_v, ink, weight="700")
            yy += PR.block_h(val, fs_v, tk.lh())
        if note:
            yy += tk.gap(0.3)
            cs += PR.tblock(cx + pad, yy, note, fs_n, ink)
        cv.add(cs, "node")
    if blk.get("constraint"):
        yc = y + ch + tk.gap(1.0) + fs_n * 0.9
        cons += PR.hline(xs[0], yc, xs[-1], PR.sem_ink(tk, 31), tk.lw(), dash="6 5", op=0.7)
        pw = PR.tw(blk["constraint"], fs_n) + 28 * tk.scale
        px = (xs[0] + xs[-1]) / 2 - pw / 2
        cons += PR.rect(px, yc - fs_n * 1.1, pw, fs_n * 2.2, tk.c("bg"), fs_n * 1.1,
                        stroke=PR.sem_ink(tk, 31), sw=tk.lw(), stroke_op=0.5)
        cons += PR.txt((xs[0] + xs[-1]) / 2, yc + fs_n * 0.36, blk["constraint"], fs_n,
                       PR.sem_ink(tk, 31), anchor="middle", weight="600")
        cv.add(cons, "label")
    return y + h


# ================================================================ 空间类
def comp_section(cv, box, blk, tk):
    """剖面图：水平分层 + 引线标注。

    fields: layers[{label,text,tone,thickness}], annotations[{at(层序),text}]
    """
    x, y, w, h = box
    layers = blk.get("layers") or []
    if not layers:
        return y
    pad = tk.pad(1)
    fs_l, fs_t, fs_c = tk.fs("h3"), tk.fs("cap"), tk.fs("cap")
    ann_w = blk.get("annotation_width") or max(180 * tk.scale, w * 0.26)
    sx, sw_ = x + pad, w - 2 * pad - ann_w - tk.gap(1.2)
    ths = [float(l.get("thickness", 1)) for l in layers]
    tot = sum(ths) or 1.0
    nat = 2 * pad + 260 * tk.scale
    h = h or nat
    avail = h - 2 * pad
    yy = y + pad
    anns = []
    layer_frags = []
    for i, l in enumerate(layers):
        tag = P.resolve_tag(l.get("tone"), l.get("tag"))
        lh = avail * ths[i] / tot
        cs, ink = PR.semantic_card(sx, yy, sw_, lh, tag, tk, style="filled")
        lab = PR.wrap(l.get("label", ""), sw_ - 2 * pad, fs_l)
        cs += PR.tblock(sx + pad, _vcenter(yy, lh, PR.block_h(lab, fs_l, tk.lh())), lab,
                        fs_l, ink, weight=tk.weight("h3"))
        if l.get("text"):
            tx = PR.wrap(l["text"], sw_ - 2 * pad, fs_t)
            cs += PR.tblock(sx + pad, yy + lh - pad * 0.8 - PR.block_h(tx, fs_t, tk.lh()),
                            tx, fs_t, ink)
        layer_frags.append(cs)
        anns.append((i, yy + lh / 2, tag))
        yy += lh
    # 引线标注跟着它所指的那一层一起出现
    for a in (blk.get("annotations") or []):
        idx = int(a.get("at", 0))
        if idx >= len(anns):
            continue
        _, cy, tag = anns[idx]
        ax = sx + sw_ + tk.gap(0.6)
        af = PR.path_line(ax, cy, ax + tk.gap(0.6), cy, PR.sem_ink(tk, tag), tk.lw())
        af += PR.circle(ax, cy, 3.4 * tk.scale, PR.sem_ink(tk, tag))
        tl = PR.wrap(a.get("text", ""), ann_w - tk.gap(1.2), fs_c)
        af += PR.tblock(ax + tk.gap(1.4), cy - PR.block_h(tl, fs_c, tk.lh()) / 2, tl, fs_c,
                        tk.c("ink2"))
        layer_frags[idx] += af
    for frag in layer_frags:
        cv.add(frag, "node")
    return y + h


def comp_zoom(cv, box, blk, tk):
    """局部放大图：主示意 + 圆形放大镜 + 引线。

    fields: base_glyph, base_tone, focus{x,y,r}(0..1), caption, zoom_glyph, zoom_tone
    """
    x, y, w, h = box
    pad = tk.pad(1)
    fs_c = tk.fs("cap")
    tag = _tone(blk, "base_tone", "frame")
    ztag = _tone(blk, "zoom_tone", "focus")
    zr = blk.get("zoom_r") or min(w, h or 200 * tk.scale) * 0.26
    nat = 2 * pad + 220 * tk.scale
    h = h or nat
    main_w = w - 2 * pad - zr * 2 - tk.gap(1.4)
    mx, my = x + pad, y + pad
    mh = h - 2 * pad
    base = PR.rect(mx, my, main_w, mh, tk.c("surface"), tk.radius("chip"),
                   stroke=tk.c("line"), sw=tk.lw())
    base += glyph(blk.get("base_glyph", "cell"), mx + pad * 0.6, my + pad * 0.6,
                  main_w - pad * 1.2, mh - pad * 1.2, tag, tk)
    cv.add(base, "node")
    f = blk.get("focus") or {"x": 0.5, "y": 0.5, "r": 0.2}
    fx = mx + float(f.get("x", 0.5)) * main_w
    fy = my + float(f.get("y", 0.5)) * mh
    fr = float(f.get("r", 0.2)) * min(main_w, mh)
    cv.add(PR.circle(fx, fy, fr, "none", stroke=PR.sem_ink(tk, ztag), sw=tk.lw(strong=True),
                     stroke_op=0.9), "edge")
    lens = ""
    zx = x + w - pad - zr
    zy = y + pad + (mh - zr * 2) / 2
    lens += PR.circle(zx + zr, zy + zr, zr, tk.c("surface"),
                      stroke=PR.sem_ink(tk, ztag), sw=tk.lw(strong=True))
    lens += glyph(blk.get("zoom_glyph", "target"), zx + zr * 0.18, zy + zr * 0.18,
                  zr * 1.64, zr * 1.64, ztag, tk)
    lens += PR.path_line(fx + fr * 0.7, fy - fr * 0.7, zx + zr * 0.2, zy + zr * 0.3,
                         PR.sem_ink(tk, ztag), tk.lw(), dash="5 4", op=0.8)
    if blk.get("caption"):
        lens += PR.txt(zx + zr, zy + zr * 2 + fs_c * 1.5, blk["caption"], fs_c,
                       tk.c("ink3"), anchor="middle", weight="600")
    cv.add(lens, "node")
    return y + h


# ================================================================ 叙事类
def comp_keypoint(cv, box, blk, tk):
    """关键结论：强调条 + 一句话结论。

    fields: text, tone, label
    """
    x, y, w, h = box
    tag = _tone(blk, default="focus")
    fg = PR.sem_ink(tk, tag)
    pad = tk.pad(1.2)
    fs_l, fs_t = tk.fs("cap"), tk.fs("h3")
    tx = PR.wrap(blk.get("text", ""), w - 2 * pad - 26 * tk.scale, fs_t)
    nat = 2 * pad + (fs_l * 1.8 if blk.get("label") else 0) + PR.block_h(tx, fs_t, tk.lh())
    h = h or nat
    s, ink = PR.semantic_card(x, y, w, h, tag, tk)
    s += PR.rect(x, y + pad * 0.6, max(4.0, tk.lw(strong=True) * 2.4), h - pad * 1.2, ink, 0)
    yy = _vcenter(y, h, nat) + pad
    if blk.get("label"):
        s += PR.txt(x + pad + 14 * tk.scale, yy + fs_l * 0.92, blk["label"], fs_l, ink,
                    weight="700", ls=0.6 * tk.scale)
        yy += fs_l * 1.8
    s += PR.tblock(x + pad + 14 * tk.scale, yy, tx, fs_t, ink, weight=tk.weight("h3"))
    cv.add(s, "node")
    return y + h


def comp_evidence(cv, box, blk, tk):
    """证据注释：把「观察 / 解释 / 待验证」分开，并留依据来源栏。

    fields: items[{claim,kind(观察|解释|待验证),source}], note_title
    """
    x, y, w, h = box
    items = blk.get("items") or []
    if not items:
        return y
    pad = tk.pad(1)
    fs_h, fs_b, fs_c = tk.fs("h3"), tk.fs("body"), tk.fs("cap")
    note_w = blk.get("note_width") or max(190 * tk.scale, w * 0.24)
    body_w = w - note_w - tk.gap(0.9)
    kind_tone = {"观察": "input", "解释": "process", "待验证": "note"}
    pre = []
    for it in items:
        k = it.get("kind", "观察")
        tag = P.resolve_tag(it.get("tone") or kind_tone.get(k, "process"), it.get("tag"))
        claim = PR.wrap(it.get("claim", ""), body_w - 2 * pad - 76 * tk.scale, fs_b)
        src = PR.wrap(it.get("source", "（待填）"), note_w - 2 * pad, fs_c)
        pre.append((tag, k, claim, src,
                    max(2 * pad + PR.block_h(claim, fs_b, tk.lh()),
                        2 * pad + PR.block_h(src, fs_c, tk.lh()))))
    head_h = fs_c * 2.2
    nat = head_h + sum(p[4] for p in pre) + tk.gap(0.7) * (len(pre) - 1)
    h = h or nat
    head = PR.txt(x + pad, y + fs_c * 1.2, "主张与性质", fs_c, tk.c("ink3"), weight="700")
    head += PR.txt(x + body_w + tk.gap(0.9) + pad, y + fs_c * 1.2,
                   blk.get("note_title", "依据来源"), fs_c, PR.sem_ink(tk, 31), weight="700")
    cv.add(head, "label")
    yy = y + head_h
    avail = (y + h) - yy
    rh = (avail - tk.gap(0.7) * (len(pre) - 1)) / len(pre) if h else None
    for tag, k, claim, src, nh in pre:
        hh = rh if rh else nh
        fg = PR.sem_ink(tk, tag)
        cs, ink = PR.semantic_card(x, yy, body_w, hh, tag, tk)
        kw = PR.tw(k, fs_c) + 18 * tk.scale
        cs += PR.rect(x + pad, yy + (hh - fs_c * 1.9) / 2, kw, fs_c * 1.9,
                      PR.sem_fill(tk, tag, 2), tk.radius("chip"))
        cs += PR.txt(x + pad + kw / 2, yy + hh / 2 + fs_c * 0.34, k, fs_c, ink,
                     anchor="middle", weight="700")
        cs += PR.tblock(x + pad + kw + 12 * tk.scale,
                        _vcenter(yy, hh, PR.block_h(claim, fs_b, tk.lh())), claim, fs_b, ink)
        ns = PR.rect(x + body_w + tk.gap(0.9), yy, note_w, hh, tk.c("surface"),
                     tk.radius("chip"), stroke=PR.sem_ink(tk, 31), sw=tk.lw(), stroke_op=0.5,
                     dash="6 4" if blk.get("note_dashed", True) else None)
        ns += PR.tblock(x + body_w + tk.gap(0.9) + pad,
                        _vcenter(yy, hh, PR.block_h(src, fs_c, tk.lh())), src, fs_c,
                        PR.sem_ink(tk, 31))
        cv.add(cs + ns, "node")
        yy += hh + tk.gap(0.7)
    return y + h


def comp_sidenote(cv, box, blk, tk):
    """编辑旁注：窄栏补充说明，视觉权重低于正文。

    fields: title, text, tone, glyph
    """
    x, y, w, h = box
    tag = _tone(blk, default="note")
    fg = PR.sem_ink(tk, tag)
    pad = tk.pad(1.1)
    fs_h, fs_b = tk.fs("h3"), tk.fs("cap")
    tx = PR.wrap(blk.get("text", ""), w - 2 * pad, fs_b)
    nat = 2 * pad + (fs_h * 1.6 if blk.get("title") else 0) + PR.block_h(tx, fs_b, tk.lh())
    h = h or nat
    s = PR.rect(x, y, w, h, tk.c("surface"), 0)
    s += PR.rect(x, y, max(3.0, tk.lw(strong=True) * 1.8), h, fg, 0)
    yy = y + pad
    if blk.get("title"):
        s += PR.txt(x + pad * 1.4, yy + fs_h * 0.9, blk["title"], fs_h, fg,
                    weight=tk.weight("h2"))
        yy += fs_h * 1.6
    s += PR.tblock(x + pad * 1.4, yy, tx, fs_b, tk.c("ink2"))
    cv.add(s, "node")
    return y + h


def comp_divider(cv, box, blk, tk):
    """章节过渡：序号 + 标题 + 细线。

    fields: index, label, tone
    """
    x, y, w, h = box
    tag = _tone(blk, default="frame")
    fg = PR.sem_ink(tk, tag)
    fs_i, fs_l = tk.fs("h2"), tk.fs("h3")
    nat = fs_l * 2.0
    h = h or nat
    cy = y + h / 2
    idx = str(blk.get("index", "") or "")
    s = ""
    tx = x
    if idx:
        iw = PR.tw(idx, fs_i) + 18 * tk.scale
        s += PR.rect(x, cy - fs_i * 0.95, iw, fs_i * 1.9, fg, tk.radius("chip"))
        s += PR.txt(x + iw / 2, cy + fs_i * 0.34, idx, fs_i, tk.c("surface"),
                    anchor="middle", weight="700")
        tx = x + iw + tk.gap(0.9)
    lw = PR.tw(blk.get("label", ""), fs_l)
    s += PR.txt(tx, cy + fs_l * 0.34, blk.get("label", ""), fs_l, tk.c("ink"),
                weight=tk.weight("h2"))
    s += PR.hline(tx + lw + tk.gap(0.9), cy, x + w, tk.c("line"), tk.lw())
    cv.add(s, "label")
    return y + h


COMPONENTS = {
    "card": comp_card, "row": comp_row, "chain": comp_chain, "network": comp_network,
    "mechanism": comp_mechanism, "compare": comp_compare, "timeline": comp_timeline,
    "table": comp_table, "chart": comp_chart, "bignum": comp_bignum,
    "metrics": comp_metrics, "section": comp_section, "zoom": comp_zoom,
    "keypoint": comp_keypoint, "evidence": comp_evidence, "sidenote": comp_sidenote,
    "divider": comp_divider,
}

KINDS = list(COMPONENTS)


def render_block(cv, box, blk, tk):
    """按 blk['kind'] 分派到组件；未知 kind 报错。"""
    kind = blk.get("kind")
    if kind not in COMPONENTS:
        raise SystemExit("未知组件 kind: %s（可用: %s）" % (kind, ", ".join(KINDS)))
    return COMPONENTS[kind](cv, box, blk, tk)
