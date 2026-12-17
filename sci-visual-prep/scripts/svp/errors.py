# -*- coding: utf-8 -*-
"""
errors.py —— 异常类型

把"内容放不下（可以换构图 / 收紧间距再试）"与"内容本身有错（必须立刻报错）"分开。
render() 只捕获 Overflow；其它 SystemExit（未知 glyph、未知 tone、未登记字段……）
必须原样抛出，否则真正的错误会被"内容超载"掩盖。
"""


class Overflow(SystemExit):
    """当前构图 / 密度下内容放不下，求解器应当回退。"""
