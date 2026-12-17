#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_batch.py —— 批量出片：目录下所有 spec JSON → 统一规格 MP4（+ 可选动画 HTML）

统一规格（硬要求）：1280×720、30fps、H.264 + AAC 背景音、0.5x 慢放。
真正渲染由 render_video.py 完成；本脚本只做并发调度、临时文件原子替换与结果汇总。

用法：
  python render_batch.py <specs_dir> --out-dir DIR [--html-dir DIR] [--jobs 3]
                         [--size 1280x720] [--fps 30] [--crf 20] [--speed 0.5]
"""
import argparse
import glob
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(HERE, "render_video.py")


def fingerprint(spec, a):
    """出片结果只取决于：spec 内容 + 渲染器版本 + 影响画面的参数。
    指纹一致且成品已存在 → 跳过重跑（批量改 1 条时不必 18 条全重来）。"""
    import hashlib
    h = hashlib.sha256()
    with open(spec, "rb") as f:
        h.update(f.read())
    # 引擎本体是 svp/ 包：任何模块改动都必须让缓存失效，否则会拿旧行李出片
    svp_dir = os.path.join(HERE, "svp")
    engine = [os.path.join(HERE, "render_svg.py"), RENDER,
              os.path.join(HERE, "capture.mjs")]
    try:
        engine += sorted(os.path.join(svp_dir, x) for x in os.listdir(svp_dir)
                         if x.endswith(".py"))
    except OSError:
        pass
    for p in engine:
        try:
            with open(p, "rb") as f:
                h.update(f.read())
        except OSError:
            pass
    h.update(("|%s|%s|%s|%s|%s" % (a.size, a.fps, a.crf, a.speed, a.preset)).encode("utf-8"))
    return h.hexdigest()


def one(spec, a):
    name = os.path.splitext(os.path.basename(spec))[0]
    out_mp4 = os.path.join(a.out_dir, name + ".mp4")
    tmp_mp4 = out_mp4 + ".part.mp4"
    stamp = os.path.join(a.out_dir, name + ".fp")
    html_out = os.path.join(a.html_dir, name + ".html") if a.html_dir else os.devnull
    fp = fingerprint(spec, a)
    if not a.force and os.path.isfile(out_mp4) and os.path.isfile(stamp):
        try:
            with open(stamp, encoding="utf-8") as f:
                if f.read().strip() == fp:
                    return name, True, 0.0, "跳过（未变化）"
        except OSError:
            pass
    cmd = [sys.executable, RENDER, spec, "--out", tmp_mp4,
           "--html", html_out,
           "--size", a.size, "--fps", str(a.fps), "--crf", a.crf,
           "--preset", a.preset, "--speed", str(a.speed)]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return name, False, time.time() - t0, (r.stdout + r.stderr).strip()[-400:]
    os.replace(tmp_mp4, out_mp4)
    try:
        with open(stamp, "w", encoding="utf-8") as f:
            f.write(fp)
    except OSError:
        pass
    return name, True, time.time() - t0, "%d KB" % (os.path.getsize(out_mp4) // 1024)


def main():
    ap = argparse.ArgumentParser(description="批量出片（统一 1280×720）")
    ap.add_argument("specs_dir")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--html-dir", default=None)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--crf", default="20")
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--speed", type=float, default=0.5)
    ap.add_argument("--force", action="store_true", help="忽略缓存，全部重跑")
    a = ap.parse_args()

    specs = sorted(glob.glob(os.path.join(a.specs_dir, "*.json")))
    if not specs:
        sys.exit("没有找到 spec: %s" % a.specs_dir)
    os.makedirs(a.out_dir, exist_ok=True)
    if a.html_dir:
        os.makedirs(a.html_dir, exist_ok=True)

    t0 = time.time()
    ok, fail, skipped = [], [], []
    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        futs = {ex.submit(one, s, a): s for s in specs}
        for i, f in enumerate(as_completed(futs), 1):
            name, good, dt, info = f.result()
            print("[%2d/%2d] %s %-52s %5.1fs %s" % (i, len(specs), "OK " if good else "FAIL", name, dt, info), flush=True)
            (ok if good else fail).append(name)
            if info.startswith("跳过"):
                skipped.append(name)

    print("完成: 成功 %d（其中跳过 %d）/ 失败 %d，总耗时 %.1fs，规格 %s，输出 %s" % (
        len(ok), len(skipped), len(fail), time.time() - t0, a.size, a.out_dir), flush=True)
    if fail:
        print("失败列表:", ", ".join(fail), flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
