# -*- coding: utf-8 -*-
"""
palette.py —— 色彩系统

三层结构：
  1. 语义色库（50 色卡，10 色系 × 5 级）—— 语义槽位的唯一来源，语义不可漂移。
  2. 角色色（中性 / 品牌 / 状态 / 深色）—— 来自已固化的《配色与界面风格参考》，
     不新增色值，只把既有色值按"角色"组织起来，供主题取用。
  3. 主题色板（见 theme.py）—— 主题把角色映射到具体色值，可覆盖中性色与背景，
     但不得改动语义槽位到色系的映射。

硬规则：
  * 语义槽位（frame/input/process/result/growth/alt/note/cost/obstacle/focus）
    到色系的映射全局固定，任何主题都不得改写。
  * 底色与前景色必须同标签成对使用；不得浅底配浅字。
  * 层级（1..5）只表达强弱，不表达新语义；新语义必须换色系。
  * 单图语义色系 ≤5（骨架色不占语义槽位）。
"""

import colorsys

# ---------------------------------------------------------------- 1. 语义色库（50 色卡）
# tag -> (浅底色, 深前景色)
PALETTE = {
    1: ("#E5EDF5", "#24476B"), 2: ("#E3EDF7", "#1D4772"), 3: ("#E2EDF9", "#154779"),
    4: ("#E0EDFB", "#0E4781"), 5: ("#DEEDFC", "#0B4784"),
    6: ("#E5F1F5", "#24596B"), 7: ("#E3F2F7", "#1D5D72"), 8: ("#E2F3F9", "#156079"),
    9: ("#E0F4FB", "#0E6481"), 10: ("#DEF5FC", "#0B6684"),
    11: ("#E5F5F4", "#246B65"), 12: ("#E3F7F5", "#1D726B"), 13: ("#E2F9F7", "#157971"),
    14: ("#E0FBF8", "#0E8177"), 15: ("#DEFCFA", "#0B847A"),
    16: ("#E5F5ED", "#246B47"), 17: ("#E3F7ED", "#1D7247"), 18: ("#E2F9ED", "#157947"),
    19: ("#E0FBED", "#0E8147"), 20: ("#DEFCED", "#0B8447"),
    21: ("#E5F5E6", "#246B2A"), 22: ("#E3F7E5", "#1D7224"), 23: ("#E2F9E3", "#15791E"),
    24: ("#E0FBE2", "#0E8118"), 25: ("#DEFCE1", "#0B8415"),
    26: ("#ECF5E5", "#416B24"), 27: ("#ECF7E3", "#40721D"), 28: ("#EBF9E2", "#3F7915"),
    29: ("#EBFBE0", "#3E810E"), 30: ("#EBFCDE", "#3D840B"),
    31: ("#F4F5E5", "#656B24"), 32: ("#F5F7E3", "#6B721D"), 33: ("#F7F9E2", "#717915"),
    34: ("#F8FBE0", "#77810E"), 35: ("#FAFCDE", "#7A840B"),
    36: ("#F5F1E5", "#6B5924"), 37: ("#F7F2E3", "#725D1D"), 38: ("#F9F3E2", "#796015"),
    39: ("#FBF4E0", "#81640E"), 40: ("#FCF5DE", "#84660B"),
    41: ("#F5ECE5", "#6B4124"), 42: ("#F7ECE3", "#72401D"), 43: ("#F9EBE2", "#793F15"),
    44: ("#FBEBE0", "#813E0E"), 45: ("#FCEBDE", "#843D0B"),
    46: ("#F5E5E8", "#6B2430"), 47: ("#F7E3E7", "#721D2B"), 48: ("#F9E2E5", "#791526"),
    49: ("#FBE0E4", "#810E21"), 50: ("#FCDEE3", "#840B1F"),
}

FAMILY = {1: "蓝色系", 6: "青色系", 11: "青绿色系", 16: "绿色系", 21: "黄绿色系",
          26: "橄榄绿系", 31: "黄色系", 36: "橙色系", 41: "棕红色系", 46: "粉红色系"}

# 语义槽位 → 色系起始标签。同色系内 1..5 级表示强弱（1 最弱，5 最强）。
# 全局固定，任何主题不得改写。
TONES = {"frame": 1, "input": 36, "process": 6, "result": 16, "growth": 21,
         "alt": 11, "note": 31, "cost": 26, "obstacle": 41, "focus": 46}

TONE_DESC = {
    "frame": "骨架、标题、表头、中性容器、箭头、轴线（不占语义槽位）",
    "input": "现象、起点、输入、已知条件、待解问题",
    "process": "机制、过程、方法、中间环节",
    "result": "结果、结论、成果、成立、有效",
    "growth": "增长、收益、正向数据、产出规模",
    "alt": "对照项、并列的第二链路、替代方案",
    "note": "提示、指标、依据来源栏、需注意但非负面",
    "cost": "代价、条件、约束、限制、失败尝试",
    "obstacle": "障碍、风险、失效、否定、问题本身",
    "focus": "焦点、强调、关键结论、需要读者停驻处",
}

WHITE = "#FFFFFF"

# ---------------------------------------------------------------- 2. 角色色
# 全部取自已固化的《配色与界面风格参考》（design-tokens.json），不新增色值。
NEUTRAL = {
    "bg": "#F5F6FA",         # 页面背景
    "card": "#FFFFFF",       # 卡片／面板底
    "sumBg": "#FAFBFD",      # 摘要块底
    "line2": "#EEF0F6",      # 二级描边／浅分隔
    "line": "#E6E8F0",       # 一级描边／分隔线
    "hoverLine": "#C8CCDA",  # 按钮／图标 hover 描边
    "iconIdle": "#C5CAD8",   # 未激活图标
    "prefill": "#A9AFC0",    # 占位文字
    "tertiary": "#8A91A3",   # 三级文字／标签头
    "secondary": "#5A6275",  # 次级文字／说明
    "body": "#333A4B",       # 正文段落
    "primary": "#1B1F2B",    # 正文主色
}

BRAND = {
    "main": "#4F46E5",       # 品牌主色
    "light": "#6366F1",      # 浅一档
    "soft": "#EEF0FF",       # 浅底
    "deep": "#4338CA",       # 深一档
    "tintLine": "#C9CBFB",   # 浅底描边
}

# 状态色：只表达状态，不表达知识语义（与语义槽位不混用）
STATUS = {
    "ok": "#12A150", "okSoft": "#E8F8EF", "okLine": "#C6EBD6", "okInk": "#0B6B36",
    "warn": "#E6A23C", "warnSoft": "#FDF3E3",
    "bad": "#E5484D", "badSoft": "#FDECEC",
}

# 深色系（深色科学风主题用）
DARK = {
    "nav": "#1C2033",        # 深色底
    "btn": "#262B42",        # 深色次级底
    "line": "#3A415C",       # 深色描边
    "text": "#A9B0C6",       # 深色默认文字
    "textStrong": "#C7CCE0", # 深色强调文字
}

# 聚类专用序列（仅数据叙事风在多序列图表里取用，不与语义槽位混用）
SERIES = ["#6D28D9", "#B79CFF", "#A8E62E", "#EE9B00", "#E0384B", "#1A8CFF", "#12A150"]

FONT = ("'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',"
        "'Source Han Sans SC','Segoe UI',system-ui,sans-serif")

# ---------------------------------------------------------------- 3. 解析
def resolve_tag(tone=None, tag=None, shift=0):
    """把 tone / tag 解析成色卡标签号。

    tone 可以是 "result"（第 1 级）、"result:3"（第 3 级）或纯数字字符串。
    tag 显式指定时优先。shift 为同色系内的层级平移。
    """
    if tag is not None:
        t = int(tag)
    elif tone is None:
        t = 1
    else:
        name, _, lv = str(tone).partition(":")
        if name in TONES:
            t = TONES[name] + (int(lv) - 1 if lv else 0)
        elif name.isdigit():
            t = int(name)
        else:
            raise SystemExit("未知 tone: %s（可用: %s）" % (tone, ", ".join(TONES)))
    t += shift
    if t not in PALETTE:
        raise SystemExit("色卡无此标签: %s" % t)
    return t


def resolve(tone=None, tag=None, shift=0):
    """返回 (浅底色, 深前景色)。"""
    return PALETTE[resolve_tag(tone, tag, shift)]


def shift_tag(tag, delta):
    """同色系内平移层级（1..5 内截断），不跨色系。"""
    base = ((tag - 1) // 5) * 5
    lv = (tag - 1) % 5 + delta
    return base + max(0, min(4, lv)) + 1


def mix(c1, c2, k):
    """c1 以比例 k 叠在 c2 上，返回不透明 hex。

    深色主题用它把语义色相压到深底上，得到"同色相、暗底"的卡片底色，
    不引入新的色卡条目，也不依赖多处透明度叠加。
    """
    def _rgb(h):
        h = str(h).lstrip("#")
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    a, b = _rgb(c1), _rgb(c2)
    return "#%02X%02X%02X" % tuple(
        max(0, min(255, int(round(a[i] * k + b[i] * (1 - k))))) for i in range(3))


def tint_for_dark(fg, v=0.86, s=0.44):
    """把色卡的深前景色提到深色主题可用的明度，**保留色相**。

    不能直接与白色混合：10 个色系的浅底色都接近白，混出来饱和度会掉到 0.2 左右，
    深色主题下 10 个语义槽位就分不出来了。这里走 HSV，只动 S / V，不动 H。
    """
    h = str(fg).lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    r, g, b = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    hh, _, _ = colorsys.rgb_to_hsv(r, g, b)
    r2, g2, b2 = colorsys.hsv_to_rgb(hh, s, v)
    return "#%02X%02X%02X" % (round(r2 * 255), round(g2 * 255), round(b2 * 255))


def family_of(tag):
    """返回标签所属色系名。"""
    return FAMILY[max(k for k in FAMILY if k <= tag)]


def tone_name(tag):
    """返回标签对应的语义槽位名（没有则 None）。"""
    for name, base in TONES.items():
        if base <= tag < base + 5:
            return name
    return None


def palette_hex_set():
    """50 色卡全部色值（大写），供校验脚本取用。"""
    out = set()
    for bg, fg in PALETTE.values():
        out.add(bg.upper())
        out.add(fg.upper())
    return out


def role_hex_set():
    """角色色全部色值（大写）。"""
    out = set()
    for group in (NEUTRAL, BRAND, STATUS, DARK):
        out.update(v.upper() for v in group.values())
    out.update(v.upper() for v in SERIES)
    out.add(WHITE)
    return out
