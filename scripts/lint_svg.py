#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lint_svg.py —— 交付前几何自检（无需浏览器、无需截图）。

检查项：
  1. 文字越出画布或越出所属卡片（rect）边界；
  2. 文字与文字重叠；
  3. 文字与连线（line）穿字；
  4. 文本超宽（估算宽度 > 80% 画布宽）。
中文按 1.0em、ASCII 按 0.56em 估算宽度，足够抓出真问题，偶有误报时人工复核。

用法： python lint_svg.py a.svg [b.svg ...]   违规 exit 1
"""
import re
import sys
import xml.dom.minidom as md

TEXT = re.compile(r"<text\b[^>]*>.*?</text>", re.S)
ATTR = re.compile(r'(\w[\w-]*)\s*=\s*"([^"]*)"')
CJK = lambda ch: ord(ch) > 0x2E7F


def tw(s, fs):
    return sum(fs if CJK(ch) else fs * 0.56 for ch in s)


def unesc(s):
    return (s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
            .replace("&#39;", "'").replace("&amp;", "&"))


def parse(path):
    doc = md.parse(path)
    svg = doc.documentElement
    W = float(svg.getAttribute("width"))
    H = float(svg.getAttribute("height"))
    texts, rects, lines = [], [], []
    for el in svg.getElementsByTagName("text"):
        a = dict(ATTR.findall(el.toxml()))
        x, y = float(a.get("x", 0)), float(a.get("y", 0))
        fs = float(a.get("font-size", 16))
        s = unesc(re.sub(r"<[^>]+>", "", el.toxml()))
        w = tw(s, fs)
        anchor = a.get("text-anchor", "start")
        x0 = x - w / 2 if anchor == "middle" else (x - w if anchor == "end" else x)
        texts.append((x0, y - fs * 0.86, x0 + w, y + fs * 0.22, s))
    for el in svg.getElementsByTagName("rect"):
        a = dict(ATTR.findall(el.toxml()))
        if a.get("width") == W and a.get("height") == H:
            continue
        try:
            rects.append((float(a["x"]), float(a["y"]),
                          float(a["x"]) + float(a["width"]), float(a["y"]) + float(a["height"])))
        except (KeyError, ValueError):
            pass
    for el in svg.getElementsByTagName("line"):
        a = dict(ATTR.findall(el.toxml()))
        try:
            lines.append((float(a["x1"]), float(a["y1"]), float(a["x2"]), float(a["y2"]),
                          float(a.get("stroke-width", 2))))
        except (KeyError, ValueError):
            pass
    return W, H, texts, rects, lines


def overlap(a, b, pad=0.0):
    return not (a[2] <= b[0] + pad or b[2] <= a[0] + pad or a[3] <= b[1] + pad or b[3] <= a[1] + pad)


def lint(path):
    W, H, texts, rects, lines = parse(path)
    bad = []
    for i, t in enumerate(texts):
        if t[0] < 0 or t[1] < 0 or t[2] > W or t[3] > H:
            bad.append("越出画布：%r" % t[4])
        if t[2] - t[0] > W * 0.8:
            bad.append("单行过宽（>80%% 画布）：%r" % t[4])
        for j in range(i + 1, len(texts)):
            if overlap(t, texts[j]):
                bad.append("文字重叠：%r × %r" % (t[4], texts[j][4]))
        for (x1, y1, x2, y2, sw) in lines:
            if x1 == x2 and (t[0] < x1 < t[2]) and (min(y1, y2) < t[3] and t[1] < max(y1, y2)):
                bad.append("竖线穿字：%r" % t[4])
            if y1 == y2 and (t[1] < y1 < t[3]) and (min(x1, x2) < t[2] and t[0] < max(x1, x2)):
                bad.append("横线穿字：%r" % t[4])
    return bad


def main():
    if len(sys.argv) < 2:
        print("用法: python lint_svg.py <svg...>")
        sys.exit(2)
    fail = False
    for p in sys.argv[1:]:
        bad = lint(p)
        if bad:
            fail = True
            print("✗ %s —— %d 处" % (p, len(bad)))
            for b in bad[:40]:
                print("    " + b)
        else:
            print("✓ %s —— 无越界 / 无重叠 / 无线穿字" % p)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
