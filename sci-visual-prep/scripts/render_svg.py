#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_svg.py —— spec(JSON) → SVG / 单文件 HTML（薄入口）

实际实现已迁移到同目录的 svp/ 包（主题 / 构图 / 组件 / 画布四层解耦）。
本文件只保留对外契约与 CLI，**render(spec) -> (svg, height) 签名不变**，
render_video.py 与 render_batch.py 无需修改。

旧引擎完整保留在 scripts/_legacy/render_svg_legacy.py，可用于对照。

用法：
  python render_svg.py spec.json --out fig.svg
  python render_svg.py spec.json --out fig.html --html
  python render_svg.py --list-types                  # 列出模块预设
  python render_svg.py --list-themes                 # 列出视觉主题
  python render_svg.py --list-layouts                # 列出构图
  python render_svg.py --list-components             # 列出组件
  python render_svg.py --demo layers                 # 打印某类型的示例 spec
  python render_svg.py --describe spec.json          # 打印该 spec 的主题 / 构图 / 组件决策
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from svp import (DEMOS, LAYOUT_IDS, PALETTE, THEMES, THEME_IDS, TONES,  # noqa: E402
                 COMPONENT_KINDS, GLYPH_KINDS, render, to_html)
from svp.modules import TYPES, build_blocks, pick_layout  # noqa: E402
from svp.theme import resolve_theme  # noqa: E402

# 兼容旧名字（外部脚本可能引用）
RENDERERS = {t: None for t in TYPES}


def describe(spec):
    """打印一张图的全部设计决策，用于写逻辑稿与审查报告。"""
    from svp import LAST
    render(spec)                      # 触发构图回退，LAST 记录最终决策
    d = dict(LAST)
    th = THEMES[d["theme"]]
    print("主题    : %s（%s）— %s" % (th["name"], d["theme"], d["theme_reason"]))
    print("构图    : %s — %s" % (d["layout"], d["layout_reason"]))
    print("画布    : %d×%d（16:9，视频路径零留边）" % (d["width"], d["height"]))
    print("组件    : %s" % ", ".join(str(c) for c in d["components"]))
    print("禁忌    : %s" % "、".join(th.get("forbid", [])))
    if d.get("tried"):
        print("已尝试  : %s（均放不下或需压缩）" % "、".join(d["tried"]))
    return d


def main():
    ap = argparse.ArgumentParser(description="spec → SVG / HTML（主题 + 构图 + 组件）")
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--html", action="store_true", help="输出单文件 HTML（按阅读顺序渐进显现）")
    ap.add_argument("--list-types", action="store_true")
    ap.add_argument("--list-themes", action="store_true")
    ap.add_argument("--list-layouts", action="store_true")
    ap.add_argument("--list-components", action="store_true")
    ap.add_argument("--demo")
    ap.add_argument("--describe", action="store_true", help="打印该 spec 的设计决策")
    a = ap.parse_args()

    if a.list_types:
        print("\n".join(TYPES))
        return
    if a.list_themes:
        for tid in THEME_IDS:
            t = THEMES[tid]
            print("%-11s %s｜%s" % (tid, t["name"], t["summary"]))
        return
    if a.list_layouts:
        print("\n".join(LAYOUT_IDS))
        return
    if a.list_components:
        print("\n".join(COMPONENT_KINDS))
        return
    if a.demo:
        if a.demo not in DEMOS:
            sys.exit("未知类型: %s（可用: %s）" % (a.demo, ", ".join(DEMOS)))
        print(json.dumps(DEMOS[a.demo], ensure_ascii=False, indent=2))
        return
    if not a.spec:
        ap.print_help()
        return
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    if a.describe:
        describe(spec)
        return
    svg, H = render(spec)
    if a.html:
        out = to_html(spec, svg, svg.count('class="k-'))
        ext = ".html"
    else:
        out, ext = svg, ".svg"
    path = a.out or (a.spec.rsplit(".", 1)[0] + ext)
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    print("已生成 %s（%d 步，%d×%d，%d 字节）"
          % (path, svg.count('class="k-'), int(spec.get("width", 1200)), H,
             len(out.encode("utf-8"))))


if __name__ == "__main__":
    main()
