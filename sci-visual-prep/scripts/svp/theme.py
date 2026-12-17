# -*- coding: utf-8 -*-
"""
theme.py —— 视觉主题系统

主题 = 一整套设计决策的集合：配色角色、字体层级、背景、图形语言、排版方式、禁忌。
渲染器只认主题给出的 token，不再自带任何写死的版式常量。

六套主题（定义与适用场景见 references/visual-system.md）：
  journal    科学期刊风    机制 / 因果 / 结构层次（物理、化学、生物机制）
  editorial  编辑出版风    时间演进 / 人物 / 综述（科学史、背景叙事）
  dark-lab   深色科学风    抽象原理 / 场 / 能量 / 复杂系统（物理、计算机）
  atlas      科学图鉴风    分类 / 形态结构 / 空间剖面（生物形态、地理、地质）
  data-story 数据叙事风    数据 / 指标 / 趋势 / 因果与相关（经济、公共卫生、气候）
  concept    概念解释风    抽象概念 / 定义—原理—实例（数学、逻辑、认知）

硬规则：
  * 主题可以覆盖中性色、背景、品牌色与图形语言，但**不得改写语义槽位到色系的映射**
    （见 palette.TONES）。语义色由 spec 的 tone / tag 决定，主题只负责"怎么画"，不负责"画什么色"。
  * 主题不得引入色卡与角色色之外的颜色（见 palette.role_hex_set）。
  * 主题的禁忌（forbid）在渲染时作为硬校验，违反即报错，不静默降级。
"""

from . import palette as P

# ---------------------------------------------------------------- 主题定义
# 字号统一按 1200 画布设计；实际渲染时按画布宽度等比缩放（见 tokens.scale_for）。
#   h1 主标题 / h2 模块标题 / h3 关键结论 / body 正文 / cap 注释
_BASE_TYPE = {"h1": 26, "h2": 19, "h3": 17, "body": 16, "cap": 13}

THEMES = {
    # ------------------------------------------------------------ 科学期刊风
    "journal": {
        "name": "科学期刊风",
        "en": "journal",
        "disciplines": ["物理", "化学", "生物（机制）", "医学"],
        "knowledge": ["机制", "因果链", "结构层次", "证据链"],
        "summary": "白底、细线、近直角、描边卡片、无装饰。追求期刊插图的克制与精确。",
        "colors": {
            "bg": "#FFFFFF", "surface": "#FAFBFD", "surface2": "#F5F6FA",
            "line": "#E6E8F0", "line2": "#EEF0F6", "lineStrong": "#C8CCDA",
            "ink": "#1B1F2B", "ink2": "#333A4B", "ink3": "#5A6275", "ink4": "#8A91A3",
            "brand": "#24476B", "brandSoft": "#E5EDF5", "brandDeep": "#0B4784",
            "accent": "#840B1F", "accentSoft": "#F5E5E8",
        },
        "type": {"h1": 26, "h2": 19, "h3": 17, "body": 16, "cap": 13,
                 "wH1": 700, "wH2": 700, "wH3": 600, "wBody": 400, "wCap": 400,
                 "lsH1": 0, "lsH2": 0, "lh": 1.5, "titleAlign": "start"},
        "background": {"kind": "plain"},
        "graphic": {"radius": 4, "radiusChip": 3, "lineWidth": 1.2, "lineWidthStrong": 1.8,
                    "card": "outlined", "accentBar": False, "topRule": False,
                    "arrow": "thin", "arrowHead": 8, "badge": "square",
                    "glyphStroke": 1.4, "shadow": False, "gradient": False},
        "layout": {"margin": 44, "gap": 18, "pad": 16, "titleRule": "single",
                   "legendPos": "under-title", "legendStyle": "plain",
                   "footnote": "left", "density": "medium"},
        "forbid": ["网格底纹", "渐变", "圆角 > 6", "彩色顶条", "装饰性色条", "阴影", "发光"],
    },
    # ------------------------------------------------------------ 编辑出版风
    "editorial": {
        "name": "编辑出版风",
        "en": "editorial",
        "disciplines": ["科学史", "人物", "综述", "科技政策"],
        "knowledge": ["时间演进", "人物", "背景叙事", "阶段划分"],
        "summary": "米白底、直角、顶线卡片、居中大标题、汉字序号。追求杂志跨页的叙事感。",
        "colors": {
            "bg": "#FAFBFD", "surface": "#FFFFFF", "surface2": "#F5F6FA",
            "line": "#E6E8F0", "line2": "#EEF0F6", "lineStrong": "#C8CCDA",
            "ink": "#1B1F2B", "ink2": "#333A4B", "ink3": "#5A6275", "ink4": "#8A91A3",
            "brand": "#4338CA", "brandSoft": "#EEF0FF", "brandDeep": "#3730A3",
            "accent": "#E6A23C", "accentSoft": "#FDF3E3",
        },
        "type": {"h1": 32, "h2": 20, "h3": 17, "body": 16, "cap": 13,
                 "wH1": 700, "wH2": 700, "wH3": 600, "wBody": 400, "wCap": 400,
                 "lsH1": 1, "lsH2": 0, "lh": 1.55, "titleAlign": "middle"},
        "background": {"kind": "plain"},
        "graphic": {"radius": 0, "radiusChip": 0, "lineWidth": 1.6, "lineWidthStrong": 2.2,
                    "card": "top-rule", "accentBar": False, "topRule": True,
                    "arrow": "hollow", "arrowHead": 9, "badge": "cn-num",
                    "glyphStroke": 1.6, "shadow": False, "gradient": False},
        "layout": {"margin": 48, "gap": 22, "pad": 18, "titleRule": "double",
                   "legendPos": "under-title", "legendStyle": "plain",
                   "footnote": "middle", "density": "airy"},
        "forbid": ["圆角", "渐变", "网格底纹", "彩色色条", "圆形徽章", "阴影"],
    },
    # ------------------------------------------------------------ 深色科学风
    "dark-lab": {
        "name": "深色科学风",
        "en": "dark-lab",
        "disciplines": ["物理（电磁/量子/天文）", "计算机", "工程"],
        "knowledge": ["抽象原理", "场", "能量", "复杂系统", "信号与信息"],
        "summary": "深色底、细描边、半透明卡片、亮色强调。适合本身就'看不见'的抽象对象。",
        "colors": {
            "bg": "#1C2033", "surface": "#262B42", "surface2": "#2E334D",
            "line": "#3A415C", "line2": "#333A52", "lineStrong": "#4A5273",
            "ink": "#E8EBF5", "ink2": "#C7CCE0", "ink3": "#A9B0C6", "ink4": "#8A91A3",
            "brand": "#6366F1", "brandSoft": "#2E3350", "brandDeep": "#818CF8",
            "accent": "#A8E62E", "accentSoft": "#2F3A2E",
        },
        "type": {"h1": 28, "h2": 19, "h3": 17, "body": 16, "cap": 13,
                 "wH1": 700, "wH2": 700, "wH3": 600, "wBody": 400, "wCap": 400,
                 "lsH1": 0, "lsH2": 0, "lh": 1.5, "titleAlign": "start"},
        "background": {"kind": "dots", "color": "#262B42", "step": 28, "r": 1.1},
        "graphic": {"radius": 10, "radiusChip": 6, "lineWidth": 1.4, "lineWidthStrong": 2.0,
                    "card": "outlined-translucent", "accentBar": False, "topRule": False,
                    "arrow": "thin", "arrowHead": 9, "badge": "ring",
                    "glyphStroke": 1.5, "shadow": False, "gradient": False},
        "layout": {"margin": 44, "gap": 20, "pad": 18, "titleRule": "brand",
                   "legendPos": "under-title", "legendStyle": "plain",
                   "footnote": "left", "density": "medium"},
        "forbid": ["大面积浅底色块", "阴影", "发光特效", "照片贴图", "纯白卡片", "渐变"],
    },
    # ------------------------------------------------------------ 科学图鉴风
    "atlas": {
        "name": "科学图鉴风",
        "en": "atlas",
        "disciplines": ["生物（形态/分类）", "地理", "地质", "植物学"],
        "knowledge": ["分类", "形态结构", "空间剖面", "层级嵌套"],
        "summary": "浅灰底、线稿感、描边 + 内框、圆圈编号。追求博物图鉴的准确与秩序。",
        "colors": {
            "bg": "#F5F6FA", "surface": "#FFFFFF", "surface2": "#FAFBFD",
            "line": "#C8CCDA", "line2": "#E6E8F0", "lineStrong": "#A9AFC0",
            "ink": "#333A4B", "ink2": "#414859", "ink3": "#5A6275", "ink4": "#8A91A3",
            "brand": "#246B47", "brandSoft": "#E5F5ED", "brandDeep": "#0B8447",
            "accent": "#6B4124", "accentSoft": "#F5ECE5",
        },
        "type": {"h1": 26, "h2": 18, "h3": 16, "body": 15, "cap": 12.5,
                 "wH1": 700, "wH2": 700, "wH3": 600, "wBody": 400, "wCap": 400,
                 "lsH1": 1, "lsH2": 0, "lh": 1.5, "titleAlign": "start"},
        "background": {"kind": "dots", "color": "#E6E8F0", "step": 22, "r": 0.9},
        "graphic": {"radius": 2, "radiusChip": 2, "lineWidth": 1.8, "lineWidthStrong": 2.4,
                    "card": "outlined-framed", "accentBar": False, "topRule": False,
                    "arrow": "solid", "arrowHead": 9, "badge": "circle",
                    "glyphStroke": 1.8, "shadow": False, "gradient": False},
        "layout": {"margin": 44, "gap": 18, "pad": 16, "titleRule": "double",
                   "legendPos": "right-of-title", "legendStyle": "plain",
                   "footnote": "left", "density": "medium"},
        "forbid": ["渐变", "阴影", "霓虹色", "无描边的色块堆叠", "圆角 > 4"],
    },
    # ------------------------------------------------------------ 数据叙事风
    "data-story": {
        "name": "数据叙事风",
        "en": "data-story",
        "disciplines": ["经济", "公共卫生", "气候", "社会统计"],
        "knowledge": ["数据", "指标", "趋势", "因果与相关", "对比"],
        "summary": "白底、无框卡片 + 底部细线、图表占主区、关键数字外置。数据优先，装饰为零。",
        "colors": {
            "bg": "#FFFFFF", "surface": "#FAFBFD", "surface2": "#F5F6FA",
            "line": "#E6E8F0", "line2": "#EEF0F6", "lineStrong": "#C8CCDA",
            "ink": "#1B1F2B", "ink2": "#333A4B", "ink3": "#5A6275", "ink4": "#8A91A3",
            "brand": "#1A8CFF", "brandSoft": "#F0F7FF", "brandDeep": "#0E6FD1",
            "accent": "#E0384B", "accentSoft": "#FDECEC",
        },
        "type": {"h1": 26, "h2": 18, "h3": 16, "body": 15, "cap": 12.5,
                 "wH1": 700, "wH2": 700, "wH3": 600, "wBody": 400, "wCap": 400,
                 "lsH1": 0, "lsH2": 0, "lh": 1.5, "titleAlign": "start"},
        "background": {"kind": "plain"},
        "graphic": {"radius": 6, "radiusChip": 4, "lineWidth": 1.6, "lineWidthStrong": 2.2,
                    "card": "under-line", "accentBar": False, "topRule": False,
                    "arrow": "solid", "arrowHead": 9, "badge": "rounded-square",
                    "glyphStroke": 1.6, "shadow": False, "gradient": False},
        "layout": {"margin": 44, "gap": 20, "pad": 16, "titleRule": "single",
                   "legendPos": "right-of-title", "legendStyle": "swatch",
                   "footnote": "left", "density": "medium"},
        "forbid": ["无数据的装饰图", "3D 图表", "饼图超过 3 类", "把示意图伪装成数据图", "阴影", "渐变"],
    },
    # ------------------------------------------------------------ 科技蓝风
    "tech": {
        "name": "科技蓝风",
        "en": "tech",
        "disciplines": ["工程", "计算机", "跨学科", "科研项目汇报", "科普视频"],
        "knowledge": ["流程", "对照", "指标", "体系"],
        "summary": "冷灰底 + 细网格底纹、半透明卡片、电光蓝品牌色、环形徽章、短蓝titleRule。清晰的现代科技气质，不靠发光与渐变。",
        "colors": {
            "bg": "#F4F7FC", "surface": "#FFFFFF", "surface2": "#EDF3FB",
            "line": "#DCE6F4", "line2": "#E7EFF9", "lineStrong": "#B4C6E0",
            "ink": "#0B1A2F", "ink2": "#23364F", "ink3": "#4B5F7A", "ink4": "#7C8FA8",
            "brand": "#1F6FEB", "brandSoft": "#E8F1FF", "brandDeep": "#0B4FC4",
            "accent": "#0891B2", "accentSoft": "#DFF4F9",
        },
        "type": {"h1": 27, "h2": 19, "h3": 17, "body": 16, "cap": 13,
                 "wH1": 700, "wH2": 700, "wH3": 600, "wBody": 400, "wCap": 400,
                 "lsH1": 0.5, "lsH2": 0, "lh": 1.52, "titleAlign": "start"},
        "background": {"kind": "grid", "color": "#E4ECF8", "step": 30, "width": 0.7},
        "graphic": {"radius": 10, "radiusChip": 6, "lineWidth": 1.4, "lineWidthStrong": 2.0,
                    "card": "outlined-translucent", "accentBar": False, "topRule": False,
                    "arrow": "thin", "arrowHead": 9, "badge": "ring",
                    "glyphStroke": 1.5, "shadow": False, "gradient": False},
        "layout": {"margin": 44, "gap": 20, "pad": 18, "titleRule": "brand",
                   "legendPos": "under-title", "legendStyle": "plain",
                   "footnote": "left", "density": "medium"},
        "forbid": ["渐变", "阴影", "发光特效", "照片贴图", "高饱和撞色", "圆角 > 12"],
    },
    # ------------------------------------------------------------ 概念解释风
    "concept": {
        "name": "概念解释风",
        "en": "concept",
        "disciplines": ["数学", "逻辑", "认知", "哲学"],
        "knowledge": ["抽象概念", "定义—原理—实例", "关系", "推理"],
        "summary": "白底、柔和圆角、浅底填充无描边、大留白、中心式优先。降低抽象概念的压迫感。",
        "colors": {
            "bg": "#FFFFFF", "surface": "#F5F6FA", "surface2": "#EEF0F6",
            "line": "#E6E8F0", "line2": "#EEF0F6", "lineStrong": "#C8CCDA",
            "ink": "#1B1F2B", "ink2": "#333A4B", "ink3": "#5A6275", "ink4": "#8A91A3",
            "brand": "#4F46E5", "brandSoft": "#EEF0FF", "brandDeep": "#4338CA",
            "accent": "#E6A23C", "accentSoft": "#FDF3E3",
        },
        "type": {"h1": 28, "h2": 20, "h3": 18, "body": 17, "cap": 13.5,
                 "wH1": 700, "wH2": 700, "wH3": 600, "wBody": 400, "wCap": 400,
                 "lsH1": 0, "lsH2": 0, "lh": 1.6, "titleAlign": "middle"},
        "background": {"kind": "plain"},
        "graphic": {"radius": 16, "radiusChip": 12, "lineWidth": 2.0, "lineWidthStrong": 2.6,
                    "card": "filled", "accentBar": False, "topRule": False,
                    "arrow": "bold", "arrowHead": 11, "badge": "circle-lg",
                    "glyphStroke": 2.0, "shadow": False, "gradient": False},
        "layout": {"margin": 52, "gap": 26, "pad": 22, "titleRule": "none",
                   "legendPos": "under-title", "legendStyle": "plain",
                   "footnote": "middle", "density": "airy"},
        "forbid": ["密集网格", "细碎线条", "色系超过 3 个", "阴影", "渐变"],
    },
}

THEME_IDS = list(THEMES)

# ---------------------------------------------------------------- 自动选择
# 学科 → 主题（未给知识类型时）
_BY_DISCIPLINE = {
    "bio": "journal", "biology": "journal", "生物": "journal",
    "chem": "journal", "chemistry": "journal", "化学": "journal",
    "med": "journal", "医学": "journal",
    "phys": "dark-lab", "physics": "dark-lab", "物理": "dark-lab",
    "cs": "dark-lab", "计算机": "dark-lab",
    "math": "concept", "数学": "concept", "logic": "concept", "逻辑": "concept",
    "econ": "data-story", "经济": "data-story", "public-health": "data-story",
    "climate": "data-story", "气候": "data-story",
    "history": "editorial", "科学史": "editorial", "人物": "editorial",
    "geo": "atlas", "地理": "atlas", "geology": "atlas", "地质": "atlas",
    "botany": "atlas", "植物学": "atlas",
}

# 知识类型 → 主题（优先于学科）
_BY_KNOWLEDGE = {
    "mechanism": "journal", "机制": "journal",
    "causal": "journal", "因果": "journal",
    "structure": "journal", "结构": "journal",
    "timeline": "editorial", "时间": "editorial", "人物": "editorial",
    "abstract": "concept", "抽象": "concept", "definition": "concept", "定义": "concept",
    "classification": "atlas", "分类": "atlas",
    "morphology": "atlas", "形态": "atlas",
    "section": "atlas", "剖面": "atlas",
    "data": "data-story", "数据": "data-story",
    "metric": "data-story", "指标": "data-story",
    "trend": "data-story", "趋势": "data-story",
    "field": "dark-lab", "场": "dark-lab",
    "energy": "dark-lab", "能量": "dark-lab",
    "system": "dark-lab", "系统": "dark-lab",
}

# 旧 spec 无 meta 时，按 type 推断（保证旧文件升级后主题合理）
_BY_TYPE = {
    "layers": "journal",
    "evidence": "journal",
    "causal-flow": "journal",
    "causal-cards": "journal",
    "timeline": "editorial",
    "compare": "editorial",
    "method-table": "editorial",
    "mapping": "concept",
    "dims": "data-story",
    "metric-cards": "data-story",
}

DEFAULT_THEME = "journal"


def normalize(theme_id):
    """把用户写法规范化成主题 id；未知主题直接报错，不静默回退。"""
    if theme_id is None:
        return None
    t = str(theme_id).strip().lower().replace("_", "-")
    alias = {"科学期刊风": "journal", "编辑出版风": "editorial", "深色科学风": "dark-lab",
             "科技蓝风": "tech", "科技风": "tech",
             "科学图鉴风": "atlas", "数据叙事风": "data-story", "概念解释风": "concept",
             "darklab": "dark-lab", "dark": "dark-lab", "datastory": "data-story",
             "data": "data-story", "图鉴": "atlas", "期刊": "journal", "出版": "editorial"}
    t = alias.get(t, t)
    if t not in THEMES:
        raise SystemExit("未知主题: %s（可用: %s）" % (theme_id, ", ".join(THEME_IDS)))
    return t


def auto_select(spec):
    """按 spec 的 meta（学科 / 知识类型）选主题；都没有时按 type 推断。

    优先级：spec.theme 显式 > meta.knowledge > meta.discipline > type 推断 > 默认。
    返回 (theme_id, reason)，reason 用于写进逻辑稿与审查报告。
    """
    explicit = spec.get("theme")
    if explicit:
        return normalize(explicit), "spec 显式指定"
    meta = spec.get("meta") or {}
    k = meta.get("knowledge")
    if k and str(k).strip().lower() in _BY_KNOWLEDGE:
        tid = _BY_KNOWLEDGE[str(k).strip().lower()]
        return tid, "知识类型=%s → %s" % (k, THEMES[tid]["name"])
    d = meta.get("discipline")
    if d and str(d).strip().lower() in _BY_DISCIPLINE:
        tid = _BY_DISCIPLINE[str(d).strip().lower()]
        return tid, "学科=%s → %s" % (d, THEMES[tid]["name"])
    t = spec.get("type")
    if t in _BY_TYPE:
        tid = _BY_TYPE[t]
        return tid, "按模块类型 %s 推断 → %s" % (t, THEMES[tid]["name"])
    return DEFAULT_THEME, "无 meta，按默认主题"


def resolve_theme(spec):
    """返回 (theme_dict, theme_id, reason)。"""
    tid, reason = auto_select(spec)
    return THEMES[tid], tid, reason


def allowed_hex(theme_id):
    """该主题下允许出现的全部色值（大写）：50 色卡 ∪ 角色色 ∪ 主题自定义色。"""
    out = P.palette_hex_set() | P.role_hex_set()
    th = THEMES[theme_id]
    for v in th["colors"].values():
        out.add(str(v).upper())
    bg = th.get("background", {})
    if bg.get("color"):
        out.add(str(bg["color"]).upper())
    return out
