# -*- coding: utf-8 -*-
"""
modules.py —— 模块预设与字段适配

旧的 10 类 `type` 不再是"版式"，而是**预设**：一组字段约定 + 一个默认构图。
新 spec 可以：
  * 只写 type（走预设，行为与旧 spec 兼容）
  * 写 type + layout（同一模块换构图）
  * 写 blocks（完全自定义组件组合，此时 type 可省略）

任何字段都不会被静默丢弃：未识别的字段由 render() 报错（见 __init__.py 的字段覆盖检查）。
"""

from . import palette as P
from . import primitives as PR
from .canvas import ordinal
from .layouts import normalize

# ---------------------------------------------------------------- 预设表
# type -> (默认构图, 块构造器名)
PRESET_LAYOUT = {
    "layers": "stack",
    "evidence": "stack",
    "compare": "stack",
    "timeline": "stack",
    "mapping": "banded",
    "causal-cards": "stack",
    "causal-flow": "stack",
    "dims": "grid",
    "metric-cards": "stack",
    "method-table": "stack",
}

# 知识关系 → 构图（当 spec 给了 meta.relation 但没给 layout 时用）
RELATION_LAYOUT = {
    "并列": "grid", "parallel": "grid",
    "对比": "split", "contrast": "split", "compare": "split",
    "因果": "stack", "causal": "stack",
    "流程": "narrative", "flow": "narrative", "process": "narrative",
    "时间": "narrative", "time": "narrative",
    "层级": "stack", "hierarchy": "stack",
    "概念": "center", "concept": "center",
    "多维": "grid", "matrix": "grid",
    "系统": "main-aside", "system": "main-aside",
    "数据": "data-story", "data": "data-story",
    "空间": "section", "spatial": "section",
}


def _rows_from_items(spec, kicker_suffix):
    blocks = []
    for i, it in enumerate(spec.get("items") or []):
        b = {"kind": "row",
             "label": it.get("label", ""),
             "text": it.get("text", ""),
             "tone": it.get("tone"),
             "tag": it.get("tag"),
             "glyph": it.get("glyph"),
             "figure_label": it.get("figure_label"),
             "note": it.get("note"),
             "kicker": it.get("kicker") or (ordinal(i) + kicker_suffix),
             "badge": it.get("badge")}
        if it.get("label_width"):
            b["label_width"] = it["label_width"]
        if it.get("note_width"):
            b["note_width"] = it["note_width"]
        if it.get("glyph_width"):
            b["glyph_width"] = it["glyph_width"]
        blocks.append(b)
    return blocks


def blocks_layers(spec):
    return _rows_from_items(spec, "层")


def blocks_evidence(spec):
    blocks = _rows_from_items(spec, "项")
    for b in blocks:
        b.setdefault("note", "（待填）")
        b["note_dashed"] = True
    return blocks


def blocks_compare(spec):
    return [{"kind": "compare",
             "left_title": spec.get("left_title"),
             "right_title": spec.get("right_title"),
             "rows": spec.get("rows") or []}]


def blocks_timeline(spec):
    return [{"kind": "timeline",
             "items": spec.get("items") or [],
             "direction": spec.get("direction")}]


def blocks_mapping(spec):
    """对应关系图：多条链路并列分栏，指标卡通栏在下。"""
    blocks = []
    for ch in (spec.get("chains") or []):
        blocks.append({"kind": "chain", "container": False, "side": "row",
                       "title": ch.get("title"),
                       "nodes": ch.get("nodes") or [],
                       "edges": ch.get("edges") or [],
                       "gap": ch.get("gap")})
    if spec.get("metrics"):
        blocks.append({"kind": "metrics", "side": "band", "items": spec["metrics"],
                       "constraint": spec.get("constraint")})
    return blocks


def blocks_causal_cards(spec):
    return [{"kind": "chain", "container": True,
             "title": ch.get("title"),
             "start_type": ch.get("start_type"),
             "start_tone": ch.get("start_tone"),
             "nodes": ch.get("nodes") or [],
             "edges": ch.get("edges") or [],
             "gap": ch.get("gap")}
            for ch in (spec.get("chains") or [])]


def blocks_causal_flow(spec):
    """单链；节点超过 per_row 时按行折行，行间用箭头连接（蛇形）。

    行间箭头文字默认取"落在两行之间的那条 edge"，挂在前一块的 carry_edge 上。
    **不写回 spec**：render() 不得改动调用方传入的 spec（否则会污染 DEMOS 等共享对象）。
    spec 显式写了 arrows 时以它为准，长度必须等于行间空档数。
    """
    nodes = spec.get("nodes") or []
    edges = spec.get("edges") or []
    if not nodes:
        return []
    per = int(spec.get("per_row") or 4)
    blocks = []
    idx = 0
    while idx < len(nodes):
        seg = nodes[idx:idx + per]
        seg_edges = edges[idx:idx + len(seg) - 1]
        blk = {"kind": "chain", "container": False,
               "nodes": seg, "edges": seg_edges, "gap": spec.get("gap")}
        if idx + len(seg) < len(nodes) and idx + len(seg) - 1 < len(edges):
            blk["carry_edge"] = edges[idx + len(seg) - 1]
        blocks.append(blk)
        idx += len(seg)
    if "arrows" in spec:
        given = spec["arrows"] or []
        if len(given) != len(blocks) - 1:
            raise SystemExit(
                "causal-flow 的 arrows 长度应为 %d（行间空档数），收到 %d。"
                % (len(blocks) - 1, len(given)))
    return blocks


def blocks_dims(spec):
    default_tones = ["input", "process", "result", "growth", "focus"]
    blocks = []
    for i, it in enumerate(spec.get("items") or []):
        blocks.append({"kind": "card",
                       "label": it.get("label", ""),
                       "text": it.get("text", ""),
                       "tone": it.get("tone") or default_tones[i % len(default_tones)],
                       "tag": it.get("tag"),
                       "badge": "%02d" % (i + 1)})
    return blocks


def blocks_metric_cards(spec):
    return [{"kind": "metrics", "items": spec.get("items") or [],
             "constraint": spec.get("constraint")}]


def blocks_method_table(spec):
    return [{"kind": "table", "columns": spec.get("columns") or [],
             "rows": spec.get("rows") or []}]


BUILDERS = {
    "layers": blocks_layers,
    "evidence": blocks_evidence,
    "compare": blocks_compare,
    "timeline": blocks_timeline,
    "mapping": blocks_mapping,
    "causal-cards": blocks_causal_cards,
    "causal-flow": blocks_causal_flow,
    "dims": blocks_dims,
    "metric-cards": blocks_metric_cards,
    "method-table": blocks_method_table,
}

TYPES = list(BUILDERS)


def build_blocks(spec):
    """spec → 组件块列表。显式 blocks 优先。"""
    if spec.get("blocks"):
        out = []
        for b in spec["blocks"]:
            if not isinstance(b, dict) or "kind" not in b:
                raise SystemExit("blocks 每一项必须是含 kind 的对象，收到: %r" % (b,))
            out.append(b)
        return out
    t = spec.get("type")
    if t not in BUILDERS:
        raise SystemExit("未知模块类型: %s（可用: %s；或直接写 blocks）" % (t, ", ".join(TYPES)))
    return BUILDERS[t](spec)


def pick_layout(spec):
    """构图选择：显式 layout > meta.relation > type 预设。返回 (layout_id, reason)。"""
    if spec.get("layout"):
        return normalize(spec["layout"]), "spec 显式指定"
    meta = spec.get("meta") or {}
    rel = meta.get("relation")
    if rel and str(rel).strip().lower() in RELATION_LAYOUT:
        lid = RELATION_LAYOUT[str(rel).strip().lower()]
        return lid, "知识关系=%s → %s" % (rel, lid)
    if spec.get("blocks"):
        return "stack", "自定义 blocks，按上下递进排布"
    t = spec.get("type")
    if t in PRESET_LAYOUT:
        return PRESET_LAYOUT[t], "模块预设 %s → %s" % (t, PRESET_LAYOUT[t])
    return "stack", "无 type，按上下递进排布"


def column_header(cv, spec):
    """渲染 layers / evidence 的列标题行（旧 spec 字段，不能丢）。"""
    if spec.get("column_headers") is False:
        return
    heads = [spec.get("label_header"), spec.get("body_header"), spec.get("figure_header")]
    note_title = spec.get("note_title")
    if not any(heads) and not note_title:
        return
    tk = cv.tk
    x, y, w = cv.M, cv.body_y, cv.CW
    fs = tk.fs("cap")
    has_note = bool(note_title) or any(i.get("note") for i in (spec.get("items") or []))
    label_w = max(96 * tk.scale, w * 0.17)
    note_w = max(190 * tk.scale, w * 0.24) if has_note else 0
    glyph_w = (max(150 * tk.scale, w * 0.20)
               if (not has_note and spec.get("glyphs", True)) else 0)
    s = ""
    if heads[0]:
        s += PR.txt(x + tk.pad(1), y + fs * 1.1, heads[0], fs, tk.c("ink3"), weight="700",
                    ls=0.6 * tk.scale)
    if heads[1]:
        s += PR.txt(x + tk.pad(1) + label_w, y + fs * 1.1, heads[1], fs, tk.c("ink3"),
                    weight="700", ls=0.6 * tk.scale)
    if heads[2] and glyph_w:
        s += PR.txt(x + w - tk.pad(1) - glyph_w, y + fs * 1.1, heads[2], fs, tk.c("ink3"),
                    weight="700", ls=0.6 * tk.scale)
    if has_note:
        s += PR.txt(x + w - tk.pad(1) - note_w + tk.pad(1), y + fs * 1.1,
                    note_title or "依据来源", fs, PR.sem_ink(tk, 31), weight="700",
                    ls=0.6 * tk.scale)
    if s:
        cv.add(s, "label")
        cv.body_y = y + fs * 1.9
