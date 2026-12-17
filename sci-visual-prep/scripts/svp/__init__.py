# -*- coding: utf-8 -*-
"""
svp —— 科学视觉设计包（Scientific Visual Prep）

对外唯一契约（render_video.py / render_batch.py 依赖，不可改）：
    render(spec) -> (svg_str, height)

管线：
    spec
      → 字段覆盖检查（任何未登记字段直接报错，杜绝静默丢字段）
      → 主题解析（显式 theme > meta.knowledge > meta.discipline > type 推断）
      → 画布（固定 16:9，H = round(W * 9/16)）
      → 构图选择（显式 layout > meta.relation > type 预设）
      → 组件渲染（13 类组件 + 3 个基础件）
      → 组装 SVG
"""

import json

from . import palette as P
from .canvas import Canvas
from .errors import Overflow
from .components import COMPONENTS, KINDS as COMPONENT_KINDS
from .glyphs import KINDS as GLYPH_KINDS
from .layouts import LAYOUT_IDS, LAYOUTS, normalize as _norm_layout
from .modules import BUILDERS, TYPES, build_blocks, column_header, pick_layout
from .primitives import esc
from .theme import DEFAULT_THEME, THEME_IDS, THEMES, resolve_theme

__all__ = ["render", "to_html", "DEMOS", "TYPES", "THEMES", "THEME_IDS",
           "LAYOUT_IDS", "COMPONENT_KINDS", "GLYPH_KINDS", "PALETTE", "TONES",
           "FIELD_REGISTRY"]

PALETTE = P.PALETTE
TONES = P.TONES

# 最近一次 render 的设计决策记录（供 --describe 与审查脚本读取）
LAST = {}

# ---------------------------------------------------------------- 字段登记
# 任何出现在 spec 里但不在登记表中的字段都会报错——保证"旧 spec 字段不被静默丢弃"。
TOP_FIELDS = {
    "type", "theme", "aspect", "layout", "blocks", "meta",
    "eyebrow", "title", "subtitle", "legend", "footnote", "width", "margin",
    "arrows", "label_header", "body_header", "figure_header", "column_headers",
    "note_title", "note_width", "note_dashed", "glyphs", "label_width", "row_gap",
    "cols", "items", "rows", "chains", "nodes", "edges", "metrics", "columns",
    "constraint", "left_title", "right_title", "direction", "per_row", "gap",
    "aside_ratio",
}

ITEM_FIELDS = {
    "label", "text", "tone", "tag", "glyph", "figure_label", "note", "kicker",
    "badge", "label_width", "note_width", "glyph_width", "note_dashed",
    "value", "id", "col", "row", "kind", "claim", "source", "side",
}

ROW_FIELDS = {"left", "right", "left_tone", "right_tone", "left_tag", "right_tag",
              "label", "text", "tone", "tag"}

CHAIN_FIELDS = {"title", "nodes", "edges", "gap", "start_type", "start_tone"}

NODE_FIELDS = {"label", "text", "tone", "tag", "id", "col", "row"}

METRIC_FIELDS = {"label", "value", "note", "tone", "tag"}

COLUMN_FIELDS = {"key", "title", "weight"}

LEGEND_FIELDS = {"label", "tone", "tag"}

META_FIELDS = {"discipline", "knowledge", "relation", "source", "note"}

BLOCK_FIELDS = {
    "kind", "side", "label", "text", "tone", "tag", "badge", "kicker", "note",
    "note_title", "note_width", "note_dashed", "label_width", "glyph_width",
    "glyph", "figure_label", "container", "title", "start_type", "start_tone",
    "nodes", "edges", "gap", "items", "rows", "columns", "constraint", "value",
    "unit", "label_header", "left_title", "right_title", "direction", "axis_x",
    "categories", "series", "kind_chart", "zero_base", "layers", "annotations",
    "at", "parts", "flows", "from", "to", "base_glyph", "base_tone", "zoom_glyph",
    "zoom_tone", "focus", "zoom_r", "caption", "index",
}

FIELD_REGISTRY = {
    "top": TOP_FIELDS, "item": ITEM_FIELDS, "row": ROW_FIELDS, "chain": CHAIN_FIELDS,
    "node": NODE_FIELDS, "metric": METRIC_FIELDS, "column": COLUMN_FIELDS,
    "legend": LEGEND_FIELDS, "meta": META_FIELDS, "block": BLOCK_FIELDS,
}

# 组件自身的字段白名单（blocks 里 kind 对应的额外字段）
_KIND_EXTRA = {
    "chart": {"kind_chart", "categories", "series", "unit", "zero_base"},
    "section": {"layers", "annotations", "annotation_width"},
    "zoom": {"base_glyph", "base_tone", "zoom_glyph", "zoom_tone", "focus", "zoom_r", "caption"},
    "network": {"nodes", "edges", "cols", "rows"},
    "mechanism": {"parts", "flows"},
    "chain": {"nodes", "edges", "container", "title", "start_type", "start_tone",
              "gap", "carry_edge"},
    "table": {"columns", "rows"},
    "compare": {"rows", "left_title", "right_title"},
    "timeline": {"items", "direction", "axis_x"},
    "metrics": {"items", "constraint"},
    "evidence": {"items", "note_title", "note_width", "note_dashed"},
    "bignum": {"value", "unit", "label", "note"},
    "keypoint": {"text", "label"},
    "sidenote": {"title", "text"},
    "divider": {"index", "label"},
}


def _check_keys(obj, allowed, where, path=""):
    if not isinstance(obj, dict):
        return
    for k in obj:
        if k not in allowed:
            raise SystemExit(
                "spec 字段未登记：%s%s\n"
                "  该字段会被渲染器忽略，为避免静默丢字段，已中止。\n"
                "  若确需此字段，请先在 svp/__init__.py 的 FIELD_REGISTRY 登记并实现它。"
                % (path, k))


def check_fields(spec):
    """递归校验 spec 字段是否全部登记。"""
    _check_keys(spec, TOP_FIELDS, "top")
    if spec.get("meta"):
        _check_keys(spec["meta"], META_FIELDS, "meta", "meta.")
    has_table = bool(spec.get("columns"))
    for key in ("items",):
        for i, it in enumerate(spec.get(key) or []):
            _check_keys(it, ITEM_FIELDS, "item", "%s[%d]." % (key, i))
    if not has_table:
        for i, r in enumerate(spec.get("rows") or []):
            _check_keys(r, ROW_FIELDS, "row", "rows[%d]." % i)
    for i, c in enumerate(spec.get("chains") or []):
        _check_keys(c, CHAIN_FIELDS, "chain", "chains[%d]." % i)
        for j, nd in enumerate(c.get("nodes") or []):
            _check_keys(nd, NODE_FIELDS, "node", "chains[%d].nodes[%d]." % (i, j))
    for i, nd in enumerate(spec.get("nodes") or []):
        _check_keys(nd, NODE_FIELDS, "node", "nodes[%d]." % i)
    for i, m in enumerate(spec.get("metrics") or []):
        _check_keys(m, METRIC_FIELDS, "metric", "metrics[%d]." % i)
    for i, c in enumerate(spec.get("columns") or []):
        _check_keys(c, COLUMN_FIELDS, "column", "columns[%d]." % i)
    for i, lg in enumerate(spec.get("legend") or []):
        _check_keys(lg, LEGEND_FIELDS, "legend", "legend[%d]." % i)
    for i, b in enumerate(spec.get("blocks") or []):
        allowed = set(BLOCK_FIELDS) | _KIND_EXTRA.get(b.get("kind"), set())
        _check_keys(b, allowed, "block", "blocks[%d]." % i)
        for j, it in enumerate(b.get("items") or []):
            _check_keys(it, ITEM_FIELDS, "item", "blocks[%d].items[%d]." % (i, j))
        for j, nd in enumerate(b.get("nodes") or []):
            _check_keys(nd, NODE_FIELDS, "node", "blocks[%d].nodes[%d]." % (i, j))
        for j, nd in enumerate(b.get("parts") or []):
            _check_keys(nd, NODE_FIELDS, "part", "blocks[%d].parts[%d]." % (i, j))
        for j, ly in enumerate(b.get("layers") or []):
            _check_keys(ly, ITEM_FIELDS | {"thickness"}, "layer",
                        "blocks[%d].layers[%d]." % (i, j))


# ---------------------------------------------------------------- 渲染
def _fallback_order(lid, blocks):
    """按块类型决定可回退的构图。

    构图必须与知识关系一致，不能为了放下而改变语义：
      * 含 chain / timeline 的块是序列关系，禁止回退到 grid（网格会把先后关系拍平）
      * 含 section / zoom / chart 的块是空间或数据关系，禁止回退到 split（会把主视觉切半）
    """
    kinds = {b.get("kind") for b in blocks}
    seq = kinds & {"chain", "timeline", "network", "mechanism"}
    spatial = kinds & {"section", "zoom", "chart"}
    order = [lid]
    for cand in ("banded", "main-aside", "split", "grid", "stack"):
        if cand == lid:
            continue
        if cand == "grid" and seq:
            continue
        if cand == "split" and spatial:
            continue
        order.append(cand)
    return order


# 密度梯度：放不下时先收紧间距与内边距（不缩字号），再换构图。
DENSITY_STEPS = (None, 0.90, 0.80)


def render(spec):
    """spec → (svg, height)。契约不可改。

    求解顺序：首选构图 → 收紧间距（密度梯度，不缩字号）→ 换构图。
    全部组合都放不下才报错要求拆图——**绝不靠缩小字号硬塞**。
    """
    check_fields(spec)
    blocks = build_blocks(spec)
    if not blocks:
        raise SystemExit("spec 没有可渲染的内容（items / rows / chains / nodes / blocks 均为空）")
    lid, lreason = pick_layout(spec)
    order = _fallback_order(lid, blocks)
    tried = []
    for cand in order:
        for dens in DENSITY_STEPS:
            cv = Canvas(spec, density=dens)
            cv.header()
            column_header(cv, spec)
            cv.mark_body()
            try:
                bottom = LAYOUTS[cand](cv, blocks, spec)
            except Overflow:
                # 只捕获"放不下"。未知 glyph / 未知 tone / 未知构图等真错误必须原样抛出，
                # 否则会被"内容超载"掩盖，spec 写错却只看到一句放不下。
                tried.append("%s%s" % (cand, "" if dens is None else "@%.2f" % dens))
                continue
            if cv.overflow:
                tried.append("%s%s" % (cand, "" if dens is None else "@%.2f" % dens))
                continue
            cv.layout_used = cand
            cv.layout_reason = lreason if cand == lid else \
                "%s 放不下（内容超载），自动回退到 %s" % (lid, cand)
            LAST.clear()
            LAST.update({"theme": cv.theme_id, "theme_reason": cv.theme_reason,
                         "layout": cand, "layout_reason": cv.layout_reason,
                         "density": dens, "width": cv.W, "height": cv.H,
                         "components": [b.get("kind") for b in blocks],
                         "tried": tried, "overflow": list(cv.overflow)})
            return cv.svg(bottom)
    raise SystemExit(
        "内容超载：构图 %s（含间距收紧）均无法在 16:9 画布内排下且不缩字。\n"
        "  请拆图、精简文字，或显式指定更合适的构图（--list-layouts 查看全部）。"
        % "、".join(tried))


HTML_TPL = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(title)s</title>
<style>
  body{margin:0;background:%(bg)s;font-family:%(font)s}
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
    th, _, _ = resolve_theme(spec)
    return HTML_TPL % {"title": esc(spec.get("title", "视觉辅助模块")), "font": P.FONT,
                       "w": int(spec.get("width", 1200)), "gap": gap, "svg": svg,
                       "bg": th["colors"]["bg"]}


# ---------------------------------------------------------------- 示例 spec
DEMOS = {
    "timeline": {"type": "timeline", "title": "青蒿素的发现历程",
                 "eyebrow": "抗疟研究逻辑 · 时间推进", "width": 1200,
                 "items": [{"label": "1967年", "text": "“523项目”启动", "tone": "input"},
                           {"label": "耐药性", "text": "氯喹疗效下降，成为核心难题", "tone": "obstacle"},
                           {"label": "提出问题", "text": "天然抗疟成分是否存在", "tone": "process"},
                           {"label": "190余次", "text": "提取失败，活性成分被高温破坏", "tone": "cost"},
                           {"label": "低温乙醚", "text": "提取成功，青蒿素获得验证", "tone": "result"}]},
    "mapping": {"type": "mapping", "title": "创新思想—方法—成果对应关系",
                "eyebrow": "创新逻辑 · 对应关系", "width": 1200,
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
    "layers": {"type": "layers", "title": "三层结构对照表",
               "eyebrow": "抗疟研究逻辑 · 递进解析", "width": 1200,
               "arrows": ["现象→机制 · 探明诱因", "机制→方向 · 研发转向"],
               "items": [{"label": "现象", "text": "疟疾流行、常规药物疗效下降", "tone": "input",
                          "glyph": "trend", "figure_label": "常规药效趋势"},
                         {"label": "机制", "text": "疟原虫对氯喹等药物产生耐药性", "tone": "process",
                          "glyph": "network", "figure_label": "产生耐药屏障"},
                         {"label": "方向", "text": "寻找作用方式不同的新型抗疟成分", "tone": "result",
                          "glyph": "target", "figure_label": "全新作用靶点"}]},
    "evidence": {"type": "evidence", "title": "证据卡", "eyebrow": "证据核查 · 可信度",
                 "width": 1200, "note_title": "依据来源",
                 "items": [{"label": "现象", "text": "氯喹疗效下降（可观察）", "tone": "input"},
                           {"label": "解释", "text": "疟原虫产生耐药性（需实验与流行病学支持）", "tone": "process"},
                           {"label": "结果", "text": "青蒿素验证有效（需药效与临床数据）", "tone": "result"}]},
    "compare": {"type": "compare", "title": "研究问题与研究方法", "eyebrow": "二元对照 · 结构解析",
                "width": 1200,
                "left_title": "研究问题：要解决什么", "right_title": "研究方法：怎么做",
                "rows": [{"left": "如何突破耐药性", "right": "文献溯源",
                          "left_tone": "input", "right_tone": "process"},
                         {"left": "寻找新型抗疟药物",
                          "right": "中草药筛选、低温乙醚提取、药效与临床验证",
                          "left_tone": "input", "right_tone": "process"}]},
    "causal-cards": {"type": "causal-cards", "title": "两条因果链对照",
                     "eyebrow": "双链对照 · 因果解析", "width": 1200,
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
    "causal-flow": {"type": "causal-flow", "title": "因果链流程图",
                    "eyebrow": "因果推演 · 完整链路", "width": 1200,
                    "nodes": [{"label": "氯喹失效", "tone": "obstacle"},
                              {"label": "疟原虫耐药", "tone": "obstacle"},
                              {"label": "需要机制不同的新药", "tone": "input"},
                              {"label": "古籍提供青蒿线索", "tone": "process"},
                              {"label": "实验筛选与药效验证", "tone": "process"},
                              {"label": "高温破坏活性成分", "tone": "cost"},
                              {"label": "低温乙醚提取", "tone": "process"},
                              {"label": "青蒿素", "tone": "result"}],
                    "edges": ["因为失效", "所以", "所以转向古籍", "所以开展实验", "但是",
                              "所以改低温", "所以得到"]},
    "dims": {"type": "dims", "title": "创新力五维评价", "eyebrow": "多维评价 · 证据支撑",
             "width": 1200,
             "items": [{"label": "原创性", "text": "聚焦被忽视疾病，传统医学与现代化学结合"},
                       {"label": "方法创新性", "text": "文献考证 + 低温乙醚提取"},
                       {"label": "系统性", "text": "资源发现→活性筛选→药物提取→机制研究→药效测试→产业转化→全球部署"},
                       {"label": "跨学科性", "text": "中医药学、植物学、药理学、化学、生物学"},
                       {"label": "前瞻性", "text": "WHO 列为一线用药，启发天然产物药物研究"}]},
    "metric-cards": {"type": "metric-cards", "title": "关键指标", "eyebrow": "指标解析 · 约束关系",
                     "width": 1200,
                     "items": [{"label": "纯度", "note": "越高越好", "tone": "note"},
                               {"label": "收率", "note": "受提取条件限制", "tone": "note"},
                               {"label": "活性保留率", "note": "低温是关键", "tone": "note"}],
                     "constraint": "三者可能相互制约"},
    "method-table": {"type": "method-table", "title": "方法对照表", "eyebrow": "方法对照 · 取舍依据",
                     "width": 1200,
                     "columns": [{"key": "m", "title": "方法", "weight": 0.8},
                                 {"key": "role", "title": "作用"},
                                 {"key": "limit", "title": "局限 / 条件"},
                                 {"key": "cost", "title": "代价"}],
                     "rows": [{"m": "文献溯源", "role": "提供线索", "limit": "不能替代验证",
                               "tone": "input"},
                              {"m": "实验筛选与药效验证", "role": "确认有效",
                               "limit": "需要对照与判定标准", "tone": "process"},
                              {"m": "低温乙醚提取", "role": "保住活性成分",
                               "limit": "低温与溶剂选择", "cost": "效率与安全", "tone": "result"}]},
}
