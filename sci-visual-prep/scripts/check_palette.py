#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_palette.py —— 校验文件中的颜色是否全部来自 50 色卡（+ 纯白画布）。

扫描 .svg / .html / .md / .txt / .json 中的 #RGB/#RRGGBB 与 rgb()/rgba() 写法。
违规即 exit 1，并逐条给出文件内位置与所属色系建议。

用法： python check_palette.py a.svg b.html
"""
import re
import sys

PALETTE = {
    "#E5EDF5": 1, "#24476B": 1, "#E3EDF7": 2, "#1D4772": 2, "#E2EDF9": 3, "#154779": 3,
    "#E0EDFB": 4, "#0E4781": 4, "#DEEDFC": 5, "#0B4784": 5,
    "#E5F1F5": 6, "#24596B": 6, "#E3F2F7": 7, "#1D5D72": 7, "#E2F3F9": 8, "#156079": 8,
    "#E0F4FB": 9, "#0E6481": 9, "#DEF5FC": 10, "#0B6684": 10,
    "#E5F5F4": 11, "#246B65": 11, "#E3F7F5": 12, "#1D726B": 12, "#E2F9F7": 13, "#157971": 13,
    "#E0FBF8": 14, "#0E8177": 14, "#DEFCFA": 15, "#0B847A": 15,
    "#E5F5ED": 16, "#246B47": 16, "#E3F7ED": 17, "#1D7247": 17, "#E2F9ED": 18, "#157947": 18,
    "#E0FBED": 19, "#0E8147": 19, "#DEFCED": 20, "#0B8447": 20,
    "#E5F5E6": 21, "#246B2A": 21, "#E3F7E5": 22, "#1D7224": 22, "#E2F9E3": 23, "#15791E": 23,
    "#E0FBE2": 24, "#0E8118": 24, "#DEFCE1": 25, "#0B8415": 25,
    "#ECF5E5": 26, "#416B24": 26, "#ECF7E3": 27, "#40721D": 27, "#EBF9E2": 28, "#3F7915": 28,
    "#EBFBE0": 29, "#3E810E": 29, "#EBFCDE": 30, "#3D840B": 30,
    "#F4F5E5": 31, "#656B24": 31, "#F5F7E3": 32, "#6B721D": 32, "#F7F9E2": 33, "#717915": 33,
    "#F8FBE0": 34, "#77810E": 34, "#FAFCDE": 35, "#7A840B": 35,
    "#F5F1E5": 36, "#6B5924": 36, "#F7F2E3": 37, "#725D1D": 37, "#F9F3E2": 38, "#796015": 38,
    "#FBF4E0": 39, "#81640E": 39, "#FCF5DE": 40, "#84660B": 40,
    "#F5ECE5": 41, "#6B4124": 41, "#F7ECE3": 42, "#72401D": 42, "#F9EBE2": 43, "#793F15": 43,
    "#FBEBE0": 44, "#813E0E": 44, "#FCEBDE": 45, "#843D0B": 45,
    "#F5E5E8": 46, "#6B2430": 46, "#F7E3E7": 47, "#721D2B": 47, "#F9E2E5": 48, "#791526": 48,
    "#FBE0E4": 49, "#810E21": 49, "#FCDEE3": 50, "#840B1F": 50,
}
ALLOW = {"#FFFFFF": "画布/留白"}
FAMILY = {1: "蓝色系", 6: "青色系", 11: "青绿色系", 16: "绿色系", 21: "黄绿色系",
          26: "橄榄绿系", 31: "黄色系", 36: "橙色系", 41: "棕红色系", 46: "粉红色系"}

HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
RGB = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", re.I)


def norm(h):
    h = h.upper()
    if len(h) == 4:
        h = "#" + "".join(ch * 2 for ch in h[1:])
    if len(h) == 9:
        h = h[:7]
    if len(h) == 5:
        h = "#" + "".join(ch * 2 for ch in h[1:5])
    return h


def scan(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
    bad, used = [], set()
    for i, line in enumerate(lines, 1):
        for m in HEX.findall(line):
            h = norm(m)
            if h in PALETTE:
                used.add(PALETTE[h])
            elif h in ALLOW:
                used.add("white")
            else:
                bad.append((i, m, "不在 50 色卡内"))
        for r, g, b in RGB.findall(line):
            h = "#%02X%02X%02X" % (int(r), int(g), int(b))
            if h in PALETTE:
                used.add(PALETTE[h])
            elif h in ALLOW:
                used.add("white")
            else:
                bad.append((i, "rgb(%s,%s,%s)" % (r, g, b), "不在 50 色卡内"))
    return bad, used


def main():
    if len(sys.argv) < 2:
        print("用法: python check_palette.py <文件...>")
        sys.exit(2)
    fail = False
    for p in sys.argv[1:]:
        bad, used = scan(p)
        tags = sorted(t for t in used if t != "white")
        fams = sorted({FAMILY[max(k for k in FAMILY if k <= t)] for t in tags})
        if bad:
            fail = True
            print("✗ %s —— %d 处违规" % (p, len(bad)))
            for i, c, why in bad:
                print("    第 %d 行  %s  %s" % (i, c, why))
        else:
            print("✓ %s —— 全部合规（用到标签 %s；色系 %s%s）"
                  % (p, ",".join(map(str, tags)) or "-", "、".join(fams) or "-",
                     "；含纯白画布" if "white" in used else ""))
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
