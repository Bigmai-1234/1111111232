#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_svg.py —— svp 渲染引擎回归测试

覆盖"改造不能破坏旧能力"与"新规范必须落到代码"两条底线：

  T01 契约        render(spec) -> (str, int)，签名不变（render_video.py / render_batch.py 依赖）
  T02 画布        全部输出精确 16:9，viewBox 与 width/height 一致
  T03 旧 spec     18 条真实 spec + 10 个 DEMOS 全部渲染成功
  T04 字段消费    逐个文本字段注入标记，要求标记必须出现在 SVG 里（静默丢字段即失败）
  T05 字段登记    未登记字段必须报错，而不是被忽略
  T06 语义色      6 主题 × 10 语义槽位：语义色不被主题改写，且文字对比度 ≥ 4.5
  T07 深色色相    深色主题下 10 个语义槽位的色相彼此可辨
  T08 glyph       未知 kind 必须报错（旧引擎会静默落到默认图形）
  T09 动画分组    class="k-node|k-edge|k-label" 契约不变（capture.mjs / render_video.py 依赖）
  T10 构图回退    序列关系不回退 grid；空间/数据关系不回退 split
  T11 密度梯度    收紧间距时字号不得低于下限
  T12 文字        文字不越出画布、字号不低于下限
  T13 留白        正文上下留白差 < 60px（按实测墨迹范围）
  T14 清单        --list-themes / --list-layouts / --list-components 与实际导出一致
  T15 纯函数      render() 不得改动传入的 spec（否则会污染 DEMOS 等共享对象）

用法：
  python test_svg.py              # 跑全部
  python test_svg.py T04 T06      # 只跑指定项
  python test_svg.py -v           # 打印每条断言
"""
import colorsys
import copy
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import svp                                                    # noqa: E402
from svp import (DEMOS, LAYOUT_IDS, COMPONENT_KINDS, GLYPH_KINDS,  # noqa: E402
                 THEMES, THEME_IDS, render)
from svp import palette as P                                   # noqa: E402
from svp import primitives as PR                               # noqa: E402
from svp.canvas import Canvas, ink_bounds                      # noqa: E402
from svp.layouts import LAYOUTS                                # noqa: E402
from svp.modules import TYPES, build_blocks, column_header, pick_layout  # noqa: E402
from svp.tokens import Tokens, contrast                        # noqa: E402

SPEC_DIR = os.environ.get(
    "SVP_SPEC_DIR",
    "E:/programs/0000_norbel/0006_个性化教学/media-factory/视频成品/specs")

# ---------------------------------------------------------------- 工具
VERBOSE = "-v" in sys.argv
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    if VERBOSE or not cond:
        print("  %s %s%s" % ("OK  " if cond else "FAIL", name,
                             ("  —— " + detail) if detail else ""))
    return bool(cond)


def load_specs():
    """真实 spec（按文件名排序）+ 内置 DEMOS。"""
    out = []
    for f in sorted(glob.glob(os.path.join(SPEC_DIR, "*.json"))):
        with open(f, encoding="utf-8") as fh:
            out.append((os.path.basename(f)[:2], json.load(fh)))
    for k, v in DEMOS.items():
        out.append(("D-" + k, v))
    return out


def run_canvas(spec):
    """跑一遍求解器，返回 (cv, bottom)；失败返回 (None, 原因)。"""
    blocks = build_blocks(spec)
    lid, _ = pick_layout(spec)
    for cand in svp._fallback_order(lid, blocks):
        for dens in svp.DENSITY_STEPS:
            cv = Canvas(spec, density=dens)
            cv.header()
            column_header(cv, spec)
            cv.mark_body()
            try:
                bottom = LAYOUTS[cand](cv, blocks, spec)
            except SystemExit:
                continue
            if cv.overflow:
                continue
            return cv, bottom
    return None, "所有构图（含间距收紧）都放不下"


GROUP_RE = re.compile(r'<g class="k-(node|edge|label)" style="--i:(\d+)">')


def anim_groups(svg):
    """按文档顺序返回 [(序号, kind, 组内纯文本)]——每个顶层 k-* 分组一项。"""
    import html as _html
    ms = list(GROUP_RE.finditer(svg))
    out = []
    for k, m in enumerate(ms):
        chunk = svg[m.end():ms[k + 1].start() if k + 1 < len(ms) else len(svg)]
        txt = _html.unescape(re.sub(r"<[^>]+>", "", chunk))
        out.append((int(m.group(2)), m.group(1), txt))
    return out


def _norm(s):
    return re.sub(r"\s+", "", str(s))


# ---------------------------------------------------------------- T01 契约
def t01_contract():
    svg, H = render(DEMOS["layers"])
    check("T01 render 返回 (str, int)", isinstance(svg, str) and isinstance(H, int),
          "实际 %s / %s" % (type(svg).__name__, type(H).__name__))
    check("T01 SVG 根元素完整", svg.startswith("<svg ") and svg.rstrip().endswith("</svg>"))
    check("T01 含 xmlns", 'xmlns="http://www.w3.org/2000/svg"' in svg)
    check("T01 含无障碍标题", "<title>" in svg and 'role="img"' in svg)


# ---------------------------------------------------------------- T02 画布
def t02_canvas():
    bad = []
    for name, spec in load_specs():
        svg, H = render(spec)
        W = int(spec.get("width", 1200))
        m = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
        if not m:
            bad.append((name, "无 viewBox"))
            continue
        vw, vh = int(m.group(1)), int(m.group(2))
        if (vw, vh) != (W, H):
            bad.append((name, "viewBox %dx%d != %dx%d" % (vw, vh, W, H)))
        if vh != int(round(vw * 9 / 16.0)):
            bad.append((name, "非 16:9：%dx%d" % (vw, vh)))
    check("T02 全部输出精确 16:9 且 viewBox 一致", not bad, str(bad[:3]))


# ---------------------------------------------------------------- T03 旧 spec 回归
def t03_regression():
    specs = load_specs()
    bad = []
    for name, spec in specs:
        try:
            svg, H = render(spec)
            if not svg or H <= 0:
                bad.append((name, "空输出"))
        except BaseException as e:                      # noqa: BLE001
            bad.append((name, "%s: %s" % (type(e).__name__, str(e)[:70])))
    check("T03 旧 spec + DEMOS 全部渲染成功（%d 条）" % len(specs), not bad, str(bad[:3]))


# ---------------------------------------------------------------- T04 字段消费
TEXT_FIELDS = {
    "label", "text", "title", "subtitle", "eyebrow", "note", "kicker", "figure_label",
    "claim", "source", "caption", "unit", "left", "right", "left_title", "right_title",
    "start_type", "constraint", "footnote", "label_header", "body_header",
    "figure_header", "note_title", "badge", "value", "name",
}
LIST_OF_STR = {"edges", "arrows", "categories"}
WALK_LISTS = ("items", "chains", "nodes", "blocks", "columns", "metrics", "legend",
              "layers", "parts", "annotations", "series", "rows")
ENUM_FIELDS = {"tone", "tag", "left_tone", "right_tone", "left_tag", "right_tag",
               "kind", "type", "layout", "theme", "direction", "side", "glyph",
               "kind_chart", "base_glyph", "zoom_glyph", "base_tone", "zoom_tone",
               "key", "id", "from", "to"}


def text_paths(node, path, out, in_rows=False):
    """收集 spec 中所有"应当被渲染成文字"的叶子字段路径。"""
    if isinstance(node, dict):
        for k, v in node.items():
            p = path + [k]
            if in_rows:
                # 表格行：列键即字段名，只测字符串单元格
                if isinstance(v, str) and k not in ENUM_FIELDS:
                    out.append(p)
                continue
            if k in TEXT_FIELDS and isinstance(v, str):
                out.append(p)
            elif k in LIST_OF_STR and isinstance(v, list):
                for i, e in enumerate(v):
                    if isinstance(e, str):
                        out.append(p + [i])
            elif k in WALK_LISTS and isinstance(v, list):
                for i, e in enumerate(v):
                    if isinstance(e, dict):
                        text_paths(e, p + [i], out, in_rows=(k == "rows"))
            elif isinstance(v, dict):
                text_paths(v, p, out)
    return out


def set_path(spec, path, val):
    node = spec
    for k in path[:-1]:
        node = node[k]
    node[path[-1]] = val


def t04_fields_consumed():
    """逐字段注入标记：标记没出现在 SVG 里 = 该字段被静默丢弃。"""
    total, missing, errored = 0, [], []
    for name, spec in load_specs():
        paths = text_paths(spec, [], [])
        for i, path in enumerate(paths):
            marker = "△%d" % i
            mut = copy.deepcopy(spec)
            try:
                set_path(mut, path, marker)
            except Exception as e:                      # noqa: BLE001
                errored.append((name, ".".join(map(str, path)), str(e)[:40]))
                continue
            total += 1
            try:
                svg, _ = render(mut)
            except SystemExit as e:
                errored.append((name, ".".join(map(str, path)), "渲染失败: " + str(e)[:50]))
                continue
            if marker not in svg:
                missing.append((name, ".".join(map(str, path))))
    check("T04 全部文本字段都被真正渲染（%d 个字段）" % total,
          not missing and not errored,
          "丢失 %s；报错 %s" % (missing[:5], errored[:3]))


# ---------------------------------------------------------------- T05 字段登记
def t05_unknown_fields():
    cases = [
        ("顶层", lambda s: s.__setitem__("__nope__", 1), DEMOS["layers"]),
        ("meta", lambda s: s.setdefault("meta", {}).__setitem__("__nope__", 1), DEMOS["layers"]),
        ("items", lambda s: s["items"][0].__setitem__("__nope__", 1), DEMOS["layers"]),
        ("rows", lambda s: s["rows"][0].__setitem__("__nope__", 1), DEMOS["compare"]),
        ("chains", lambda s: s["chains"][0].__setitem__("__nope__", 1), DEMOS["causal-cards"]),
        ("nodes", lambda s: s["chains"][0]["nodes"][0].__setitem__("__nope__", 1),
         DEMOS["causal-cards"]),
        ("columns", lambda s: s["columns"][0].__setitem__("__nope__", 1), DEMOS["method-table"]),
        ("legend", lambda s: s.__setitem__("legend", [{"label": "x", "__nope__": 1}]),
         DEMOS["layers"]),
        ("blocks", lambda s: s.__setitem__("blocks", [{"kind": "card", "__nope__": 1}]),
         DEMOS["layers"]),
    ]
    bad = []
    for where, mutate, base in cases:
        s = copy.deepcopy(base)
        mutate(s)
        try:
            render(s)
            bad.append(where)
        except SystemExit as e:
            if "字段未登记" not in str(e):
                bad.append("%s（报错信息不对: %s）" % (where, str(e)[:40]))
    check("T05 未登记字段必须报错（%d 个位置）" % len(cases), not bad, str(bad))


# ---------------------------------------------------------------- T06 语义色
def t06_semantic_colors():
    bad, low = [], []
    for tid in THEME_IDS:
        tk = Tokens(THEMES[tid])
        for name, base in P.TONES.items():
            d = PR.sem(tk, base)
            if not tk.is_dark():
                # 浅色主题：语义色必须与 50 色卡成对定义完全一致（主题不得改写）
                if d["ink"] != P.PALETTE[base][1] or d["fill"] != P.PALETTE[base][0]:
                    bad.append((tid, name, d["ink"], d["fill"]))
            m = min(contrast(d["ink"], d["fill"]),
                    contrast(d["ink"], tk.c("surface")),
                    contrast(d["ink"], tk.c("bg")))
            if m < 4.5:
                low.append((tid, name, round(m, 2)))
    check("T06 浅色主题不改写语义色（与 50 色卡一致）", not bad, str(bad[:3]))
    check("T06 6 主题 × 10 槽位文字对比度 ≥ 4.5（60 组）", not low, str(low[:5]))


# ---------------------------------------------------------------- T07 深色色相
def t07_dark_hues():
    tk = Tokens(THEMES["dark-lab"])
    hues = {}
    for name, base in P.TONES.items():
        h = PR.sem(tk, base)["ink"].lstrip("#")
        r, g, b = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
        hh, ss, _ = colorsys.rgb_to_hsv(r, g, b)
        hues[name] = (hh * 360.0, ss)
    names = list(hues)
    closest = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            d = abs(hues[names[i]][0] - hues[names[j]][0])
            d = min(d, 360.0 - d)
            closest.append((round(d, 1), names[i], names[j]))
    closest.sort()
    check("T07 深色主题 10 个语义槽位色相彼此可辨（最小色相差 ≥ 15°）",
          closest[0][0] >= 15.0, "最接近的一对：%s" % (closest[0],))
    check("T07 深色主题语义色饱和度未被洗掉（≥ 0.35）",
          all(v[1] >= 0.35 for v in hues.values()),
          str({k: round(v[1], 2) for k, v in hues.items()}))


# ---------------------------------------------------------------- T08 glyph
def t08_glyph():
    s = copy.deepcopy(DEMOS["layers"])
    s["items"][0]["glyph"] = "不存在的图形"
    try:
        render(s)
        check("T08 未知 glyph 必须报错", False, "静默渲染成功")
    except SystemExit as e:
        check("T08 未知 glyph 必须报错", "未知 glyph" in str(e), str(e)[:60])
    # 全部已登记 glyph 都能画出来
    bad = []
    for kind in GLYPH_KINDS:
        s = copy.deepcopy(DEMOS["layers"])
        s["items"][0]["glyph"] = kind
        try:
            render(s)
        except BaseException as e:                      # noqa: BLE001
            bad.append((kind, str(e)[:40]))
    check("T08 全部 %d 种 glyph 均可渲染" % len(GLYPH_KINDS), not bad, str(bad[:3]))


# ---------------------------------------------------------------- T09 动画分组
def t09_anim_groups():
    bad = []
    for name, spec in load_specs():
        svg, _ = render(spec)
        n = len(re.findall(r'class="k-(?:node|edge|label)"', svg))
        if n == 0:
            bad.append((name, "无 k-* 分组"))
        if re.search(r'class="k-(?!node|edge|label)', svg):
            bad.append((name, "出现未登记的 k-* 分组"))
    check("T09 动画分组契约 class=\"k-node|k-edge|k-label\" 保持不变", not bad, str(bad[:3]))


# ---------------------------------------------------------------- T10 构图回退
def t10_fallback():
    def kinds(b):
        return {x.get("kind") for x in b}

    seq = [{"kind": "chain", "nodes": [{"label": "a"}]}]
    spa = [{"kind": "chart", "categories": ["x"], "series": [{"values": [1]}]}]
    order_seq = svp._fallback_order("stack", seq)
    order_spa = svp._fallback_order("stack", spa)
    check("T10 序列关系（chain/timeline/network/mechanism）禁止回退 grid",
          "grid" not in order_seq, str(order_seq))
    check("T10 空间/数据关系（section/zoom/chart）禁止回退 split",
          "split" not in order_spa, str(order_spa))
    check("T10 首选构图始终排第一",
          order_seq[0] == "stack" and order_spa[0] == "stack")
    check("T10 回退候选不含自身重复",
          len(order_seq) == len(set(order_seq)) and len(order_spa) == len(set(order_spa)))


# ---------------------------------------------------------------- T11 密度梯度
def t11_density():
    check("T11 密度梯度不缩字号（只收紧间距与内边距）",
          all(d is None or d >= 0.80 for d in svp.DENSITY_STEPS),
          str(svp.DENSITY_STEPS))
    bad = []
    for name, spec in load_specs():
        cv, _ = run_canvas(spec)
        if cv is None:
            continue
        if cv.tk.overflow:
            bad.append((name, cv.tk.overflow[:2]))
    check("T11 任何 spec 都未触发字号下限夹取", not bad, str(bad[:3]))


# ---------------------------------------------------------------- T12 文字
def t12_text():
    bad_pos, bad_fs = [], []
    for name, spec in load_specs():
        svg, H = render(spec)
        W = int(spec.get("width", 1200))
        scale = W / 1200.0
        for m in re.finditer(r'<text[^>]*\sx="([-0-9.]+)"[^>]*\sy="([-0-9.]+)"'
                             r'[^>]*font-size="([-0-9.]+)"', svg):
            x, y, fs = float(m.group(1)), float(m.group(2)), float(m.group(3))
            if not (-1 <= x <= W + 1 and 0 <= y <= H + 1):
                bad_pos.append((name, round(x, 1), round(y, 1)))
            if fs < 12.0 * scale - 0.01:
                bad_fs.append((name, fs))
    check("T12 文字基线不越出画布", not bad_pos, str(bad_pos[:3]))
    check("T12 字号不低于下限 12px（按 1200 设计宽度）", not bad_fs, str(bad_fs[:3]))


# ---------------------------------------------------------------- T13 留白
def t13_whitespace():
    worst = []
    for name, spec in load_specs():
        cv, _ = run_canvas(spec)
        if cv is None:
            continue
        head = "".join(cv.out[:cv.body_start])
        body = "".join(cv.out[cv.body_start:])
        hb = ink_bounds(head)
        bb = ink_bounds(body)
        if not hb or not bb:
            continue
        band_top, band_bot = cv.body_y, cv.H - cv.M
        ink_h, band_h = bb[1] - bb[0], band_bot - band_top
        dy = (band_top + (band_h - ink_h) / 2.0 - bb[0]) if band_h - ink_h > 4 else 0.0
        up = bb[0] + dy - hb[1]
        down = cv.H - (bb[1] + dy)
        worst.append((round(abs(up - down), 1), name, round(up, 1), round(down, 1)))
    worst.sort(reverse=True)
    check("T13 正文上下留白差 < 60px（按实测墨迹范围）",
          worst and worst[0][0] < 60.0, "最差：%s" % (worst[0] if worst else None,))


# ---------------------------------------------------------------- T14 清单
def t14_lists():
    check("T14 主题清单非空且唯一", len(THEME_IDS) == len(set(THEME_IDS)) >= 6,
          "%d 套" % len(THEME_IDS))
    check("T14 构图清单非空且唯一", len(LAYOUT_IDS) == len(set(LAYOUT_IDS)) >= 7,
          "%d 种" % len(LAYOUT_IDS))
    check("T14 组件清单覆盖 13 类要求",
          len(COMPONENT_KINDS) >= 13, "%d 类：%s" % (len(COMPONENT_KINDS),
                                                    ",".join(COMPONENT_KINDS)))
    check("T14 模块预设清单与旧 spec 兼容（10 类）", len(TYPES) >= 10, ",".join(TYPES))
    check("T14 DEMOS 覆盖全部模块预设", set(DEMOS) >= set(TYPES),
          str(set(TYPES) - set(DEMOS)))


# ---------------------------------------------------------------- T15 纯函数
def t15_no_mutation():
    """render() 不得改动传入的 spec——否则会污染 DEMOS 等共享对象。"""
    bad = []
    for name, spec in load_specs():
        before = json.dumps(spec, ensure_ascii=False, sort_keys=True)
        try:
            render(spec)
        except BaseException:                           # noqa: BLE001
            continue
        after = json.dumps(spec, ensure_ascii=False, sort_keys=True)
        if before != after:
            bad.append(name)
    check("T15 render() 不改动入参 spec", not bad, str(bad[:5]))


# ---------------------------------------------------------------- T16 因果标注
def t16_causal_notes():
    """因果链的箭头标注必须是写清的「因为…所以…」，不能是占位符，且整句都要画出来。"""
    bad, dropped = [], []
    for name, spec in load_specs():
        if name.startswith("D-"):          # 内置 DEMOS 是引擎样张，不锁内容
            continue
        if spec.get("type") not in ("causal-cards", "causal-flow"):
            continue
        edges = list(spec.get("edges") or [])
        for ch in spec.get("chains") or []:
            edges += list(ch.get("edges") or [])
        if not edges:
            continue
        for e in edges:
            t = str(e or "")
            if "…" in t or "..." in t or len(t) < 14 or "因为" not in t or "所以" not in t:
                bad.append((name, t[:20]))
        if bad:
            continue
        svg, _ = render(copy.deepcopy(spec))
        plain = re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", svg))
        for e in edges:
            core = re.sub(r"\s+", "", str(e))
            if core not in plain:
                dropped.append((name, core[:18]))
    check("T16 因果箭头标注写清「因为…所以…」且无占位符", not bad, str(bad[:4]))
    check("T16 标注整句真的画进了 SVG（折行后仍完整）", not dropped, str(dropped[:4]))


# ---------------------------------------------------------------- T17 无元注释
def t17_no_meta_subtitle():
    """副标题不得是「制作要求」的转述（如「每个箭头写明因为…所以…」），那是给制图者的说明。"""
    import re as _re
    pat = _re.compile(r"标注|写明|写清|逐条|并置|并列|附一|读的时候|每张|每条|每个|每层|右栏|左栏|右侧|下方附")
    bad = []
    for name, spec in load_specs():
        sub = spec.get("subtitle") or ""
        if sub and pat.search(sub):
            bad.append((name, sub[:24]))
    check("T17 真实 spec 不含「制作说明」式副标题", not bad, str(bad[:4]))
    # 科技蓝风主题必须存在且可被自动清单列出
    check("T17 科技蓝风主题已注册并可选", "tech" in THEME_IDS and THEMES["tech"]["background"]["kind"] == "grid",
          str(THEME_IDS))


# ---------------------------------------------------------------- T18 逐节点动画
def t18_node_by_node():
    """逐节点显现：链的节点、时间轴的节点必须各自独立成组，且组顺序 = 阅读顺序。

    反例（改造前）：整条链 / 整条时间轴塞进同一个 k-node 分组，视频里只能整条一起出现。
    这里验证：
      1) 每个节点标签都落在独立的 k-node 分组里；
      2) 分组序号随节点顺序严格递增；
      3) 链上相邻两节点之间至少有一个 k-edge 分组（箭头单独一步）。
    """
    bad, timeline_bad = [], []
    chains_checked = timelines_checked = 0
    stats = {}
    for name, spec in load_specs():
        svg, _ = render(copy.deepcopy(spec))
        groups = anim_groups(svg)
        stats[name] = len(groups)
        # ---- 链（mapping / causal-cards / causal-flow 里的 chains） ----
        for ch in (spec.get("chains") or []):
            nodes = [nd for nd in (ch.get("nodes") or []) if nd.get("label")]
            if len(nodes) < 2:
                continue
            chains_checked += 1
            seq, cur, ok = [], -1, True
            for nd in nodes:
                lab = _norm(nd["label"])
                hit = next((gi for gi in range(cur + 1, len(groups))
                            if groups[gi][1] == "node" and lab in _norm(groups[gi][2])), None)
                if hit is None:
                    bad.append((name, "节点未单独成组或顺序错: " + nd["label"]))
                    ok = False
                    break
                seq.append(hit)
                cur = hit
            if not ok:
                continue
            for i in range(len(seq) - 1):
                if not any(groups[k][1] == "edge" for k in range(seq[i] + 1, seq[i + 1])):
                    bad.append((name, "相邻节点之间缺箭头步: %s→%s" % (nodes[i]["label"],
                                                                     nodes[i + 1]["label"])))
                    break
        # ---- 时间轴 ----
        items = spec.get("items") if spec.get("type") == "timeline" else None
        if items:
            labs = [it.get("label") for it in items if it.get("label")]
            if len(labs) >= 2:
                timelines_checked += 1
                cur = -1
                for lab in labs:
                    l = _norm(lab)
                    hit = next((gi for gi in range(cur + 1, len(groups))
                                if groups[gi][1] == "node" and l in _norm(groups[gi][2])), None)
                    if hit is None:
                        timeline_bad.append((name, "时间轴节点未逐步分组: " + lab))
                        break
                    cur = hit
    check("T18 链的节点逐个成组、相邻节点间有独立箭头步（%d 条链）" % chains_checked,
          chains_checked > 0 and not bad, str(bad[:4]))
    check("T18 时间轴节点逐个成组且按序出现（%d 张时间轴）" % timelines_checked,
          timelines_checked > 0 and not timeline_bad, str(timeline_bad[:4]))
    # 分组步数必须明显多于「块数」：05/11/17 两条 4 节点链至少 14 个分组（2×(1+2×3)）
    multi = [name for name, spec in load_specs()
             if any(len(c.get("nodes") or []) >= 4 for c in (spec.get("chains") or []))]
    thin = [(n, stats.get(n)) for n in multi if stats.get(n, 0) < 14]
    check("T18 逐节点分组显著增加动画步数（4 节点双链 ≥ 14 步）", not thin, str(thin[:4]))


# ---------------------------------------------------------------- T19 视频节奏
def t19_pacing():
    """逐节点分组后视频节奏不失控：步数=分组数，步间隔可读，时长与改造前同量级。"""
    import render_video as rv
    bad, rows = [], []
    for name, spec in load_specs():
        html, meta = rv.build_html(copy.deepcopy(spec))
        cnt = html.count('class="k-')
        rows.append((name, meta["steps"], meta["gap"], meta["duration"]))
        if meta["steps"] != cnt:
            bad.append((name, "steps %d != 分组数 %d" % (meta["steps"], cnt)))
        if not (0.15 <= meta["gap"] <= 0.85):
            bad.append((name, "gap=%.2f 超出可读区间" % meta["gap"]))
            continue
        reveal_end = meta["start"] + (meta["steps"] - 1) * meta["gap"] + 0.5 * (1.0 / meta["speed"])
        if reveal_end > meta["duration"] - 2.0 * meta["speed"] + 0.05:
            bad.append((name, "显现段挤占停留段 reveal=%.1f dur=%.1f" % (reveal_end, meta["duration"])))
        if meta["duration"] > 16.2:
            bad.append((name, "duration=%.1f 过长" % meta["duration"]))
    check("T19 步数=动画分组数、间隔可读、总时长 ≤ 16.2s（%d 条）" % len(rows),
          not bad, str(bad[:4]))


TESTS = [("T01", t01_contract), ("T02", t02_canvas), ("T03", t03_regression),
         ("T04", t04_fields_consumed), ("T05", t05_unknown_fields),
         ("T06", t06_semantic_colors), ("T07", t07_dark_hues), ("T08", t08_glyph),
         ("T09", t09_anim_groups), ("T10", t10_fallback), ("T11", t11_density),
         ("T12", t12_text), ("T13", t13_whitespace), ("T14", t14_lists),
         ("T15", t15_no_mutation), ("T16", t16_causal_notes), ("T17", t17_no_meta_subtitle),
         ("T18", t18_node_by_node), ("T19", t19_pacing)]


def main():
    pick = [a for a in sys.argv[1:] if a.startswith("T")]
    for tid, fn in TESTS:
        if pick and tid not in pick:
            continue
        print("[%s] %s" % (tid, fn.__doc__.strip().splitlines()[0] if fn.__doc__ else fn.__name__))
        try:
            fn()
        except BaseException as e:                      # noqa: BLE001
            check("%s 测试自身异常" % tid, False, "%s: %s" % (type(e).__name__, e))
    failed = [r for r in RESULTS if not r[1]]
    print("\n通过 %d/%d" % (len(RESULTS) - len(failed), len(RESULTS)))
    if failed:
        print("失败项：")
        for name, _, detail in failed:
            print("  - %s%s" % (name, ("  —— " + detail) if detail else ""))
        sys.exit(1)


if __name__ == "__main__":
    main()
