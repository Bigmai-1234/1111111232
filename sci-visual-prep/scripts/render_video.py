#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_video.py —— spec(JSON) → 确定性科普视频（MP4，H.264 + AAC 背景音）

路径：spec → 动画单文件 HTML（内联 SVG + 原生 JS seek(t)）→ 本机 Chrome 无头逐帧截图
      → ffmpeg 编码 MP4 并混入背景音乐。不联网、无 npm 依赖、色卡约束与静态图完全一致。

默认（硬要求，勿绕过）：
  * 背景音：assets/media1.wav 循环铺底，随播放速度同步变速，结尾 0.6s 淡出，AAC 192k 48kHz 立体声。
  * 速度：0.5 倍慢放（动画时长与音频 atempo 均按 0.5x 同步放缓）。

依赖（本机已有即可，不需要安装）：Node 22+、Chrome 或 Edge、ffmpeg。
缺任一项时脚本明确报错并返回非零，此时退回 C 档（视频提示词）。

用法：
  python render_video.py spec.json --out out.mp4
  python render_video.py spec.json --out out.mp4 --fps 30 --hold 2.4 --crf 20
  python render_video.py spec.json --out out.mp4 --speed 0.5 --audio assets/media1.wav
  python render_video.py spec.json --out out.html --html-only   # 只出可交互动画页，不编码
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from render_svg import render  # noqa: E402

DEFAULT_AUDIO = os.path.normpath(os.path.join(HERE, "..", "assets", "media1.wav"))
DEFAULT_SPEED = 0.5
STD_SIZE = (1280, 720)  # 统一出片规格：1280×720（不足处等比缩放居中，白底留边）

TPL = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
  html,body{margin:0;padding:0;background:#fff;overflow:hidden}
  svg{display:block}
  .svp-stage{position:relative;overflow:hidden;background:#fff}
  .svp-fit{position:absolute;left:0;top:0;transform-origin:0 0}
  .k-node,.k-edge,.k-label{opacity:0}
</style></head>
<body>__SVG__
<script>
(function(){
  var ELS = Array.prototype.slice.call(document.querySelectorAll('.k-node,.k-edge,.k-label'));
  var N = ELS.length, GAP = __GAP__, DUR = __DUR__, SD = __SD__, START = __START__;
  var EDGE = ELS.map(function(g){
    if(!g.classList.contains('k-edge')) return null;
    var ln = g.querySelector('line'), pg = g.querySelector('polygon'), len = 0;
    if(ln){ len = Math.hypot(ln.x2.baseVal.value - ln.x1.baseVal.value, ln.y2.baseVal.value - ln.y1.baseVal.value); ln.style.strokeDasharray = len; }
    return {ln:ln, pg:pg, len:len};
  });
  function seek(t){
    for(var i=0;i<N;i++){
      var g = ELS[i], p = (t - (START + i*GAP)) / SD;
      p = p < 0 ? 0 : (p > 1 ? 1 : p);
      var e = 1 - Math.pow(1 - p, 3);
      g.style.opacity = e;
      var ed = EDGE[i];
      if(ed){
        if(ed.ln) ed.ln.style.strokeDashoffset = ed.len * (1 - Math.min(1, p * 1.15));
        if(ed.pg) ed.pg.style.opacity = Math.max(0, Math.min(1, (p - 0.72) / 0.28));
      } else {
        g.style.transform = 'translateY(' + ((1 - e) * 14).toFixed(2) + 'px)';
      }
    }
  }
  // 状态键：画面完全由各元素的 p 值决定，键相同即逐像素相同。
  // capture.mjs 用它跳过重复截图（头尾静止段约占 29% 帧），零画质损失地省掉 seek+截图+传输+解码。
  function key(t){
    var s = '';
    for(var i=0;i<N;i++){
      var p = (t - (START + i*GAP)) / SD;
      p = p < 0 ? 0 : (p > 1 ? 1 : p);
      s += p.toFixed(4) + ',';
    }
    return s;
  }
  window.__seek = seek;
  window.__key = key;
  window.__duration = DUR;
  seek(0);
  if(!window.__CAPTURE_MODE && !/[?&]static/.test(location.search) && /^https?:|^file:/.test(location.protocol)){
      var t0 = performance.now();
      (function tick(now){
        var t = (now - t0) / 1000;
        seek(Math.min(t, DUR));
        if(t < DUR) requestAnimationFrame(tick);
      })(t0);
  }
})();
</script></body></html>
"""


def build_html(spec, max_reveal=4.2, hold=2.4, sdur=0.5, min_dur=7.0, speed=DEFAULT_SPEED,
               size=STD_SIZE):
    """speed=0.5 表示半速慢放：所有时间参数按 1/speed 倍拉长（动画页里同样慢放）。
    size=(1280,720) 统一出片画布：SVG 等比缩放居中，四周白底留边；传 None 保持 SVG 原尺寸。

    max_reveal 是「全部元素显现」的最长秒数（按 1x 计）：逐节点分组后步数变多，
    默认 4.2 让 18~30 步的图仍收在 ~15s 内，既不拖长成片，也保证每步间隔可读。"""
    svg, H = render(spec)
    W = int(spec.get("width", 1200))
    ow, oh = (size if size else (W, H))
    if size and (ow, oh) != (W, H):
        sc = min(ow / float(W), oh / float(H))
        dx = (ow - W * sc) / 2.0
        dy = (oh - H * sc) / 2.0
        svg = ('<div class="svp-stage" style="width:%dpx;height:%dpx">'
               '<div class="svp-fit" style="width:%dpx;height:%dpx;transform:translate(%.2fpx,%.2fpx) scale(%.5f)">%s</div></div>'
               % (ow, oh, W, H, dx, dy, sc, svg))
    W, H = ow, oh
    n = svg.count('class="k-')
    if speed <= 0:
        raise SystemExit("--speed 必须 > 0")
    slow = 1.0 / speed
    start = round(0.45 * slow, 3)
    sd_eff = round(sdur * slow, 3)
    gap = round(min(0.42 * slow, (max_reveal * slow) / max(n - 1, 1)), 3)
    reveal_end = start + (n - 1) * gap + sd_eff
    dur = round(max(min_dur * slow, reveal_end + hold * slow), 2)
    html = (TPL.replace("__TITLE__", spec.get("title", "视觉辅助模块"))
               .replace("__SVG__", svg)
               .replace("__GAP__", str(gap))
               .replace("__DUR__", str(dur))
               .replace("__SD__", str(sd_eff))
               .replace("__START__", str(start)))
    return html, {"width": W, "height": H, "steps": n, "gap": gap, "duration": dur,
                  "start": start, "speed": speed}


def main():
    ap = argparse.ArgumentParser(description="spec → 科普视频 MP4（带背景音、0.5x 慢放）")
    ap.add_argument("spec")
    ap.add_argument("--out", help="输出 .mp4（省略时同目录同名）")
    ap.add_argument("--html", help="动画 HTML 输出路径（默认与 mp4 同名 .html）")
    ap.add_argument("--html-only", action="store_true", help="只出 HTML，不编码视频")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--hold", type=float, default=2.4, help="完整图的停留秒数（按 1x 计，随 speed 缩放）")
    ap.add_argument("--max-reveal", type=float, default=4.2,
                    help="全部元素显现的最长秒数（按 1x 计）；逐节点动画步数多，默认收紧到 4.2")
    ap.add_argument("--speed", type=float, default=DEFAULT_SPEED,
                    help="播放速度倍率，默认 0.5（半速慢放）；设为 1 恢复常速")
    ap.add_argument("--size", default="1280x720",
                    help="输出画布 WxH，默认 1280x720（硬规格）；传 native 保持 SVG 原尺寸")
    ap.add_argument("--audio", default=DEFAULT_AUDIO,
                    help="背景音 wav（默认 skill 内 assets/media1.wav）")
    ap.add_argument("--volume", type=float, default=1.0, help="背景音音量倍率，默认 1.0")
    ap.add_argument("--crf", type=str, default="20")
    ap.add_argument("--preset", default="medium",
                    help="x264 preset，默认 medium。实测编码非瓶颈（瓶颈在逐帧截图），"
                         "换 veryfast 无提速（29.4s vs 28.9s）却让 SSIM 降到 0.9969，故保持 medium")
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--ffmpeg", default=None)
    a = ap.parse_args()

    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    if a.size and a.size.lower() != "native":
        try:
            sw, sh = [int(x) for x in a.size.lower().replace("×", "x").split("x")]
            if sw < 16 or sh < 16 or sw % 2 or sh % 2:
                raise ValueError
            size = (sw, sh)
        except Exception:
            sys.exit("--size 格式应为 偶数WxH（如 1280x720）或 native: %r" % a.size)
    else:
        size = None
    html, meta = build_html(spec, a.max_reveal, a.hold, speed=a.speed, size=size)
    base = a.out[:-4] if a.out and a.out.lower().endswith(".mp4") else (a.out or a.spec.rsplit(".", 1)[0])
    html_path = a.html or (base + ".html")
    for d in {os.path.dirname(os.path.abspath(html_path)), os.path.dirname(os.path.abspath(a.out or base + ".mp4"))}:
        if d:
            os.makedirs(d, exist_ok=True)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print("动画页: %s（%d 步, %.2fs, %dx%d, %.1fx 慢放）" % (
        html_path, meta["steps"], meta["duration"], meta["width"], meta["height"], a.speed))
    if a.html_only:
        return
    if not os.path.isfile(a.audio):
        sys.exit("背景音缺失: %s（D 档要求必须带 media1.wav 背景音，不可静音出片）" % a.audio)
    out = a.out or (a.spec.rsplit(".", 1)[0] + ".mp4")
    cap = os.path.join(HERE, "capture.mjs")
    cmd = ["node", cap, html_path, out, str(meta["width"]), str(meta["height"]),
           str(a.fps), str(meta["duration"]), "--crf", a.crf, "--preset", a.preset,
           "--audio", a.audio, "--speed", str(a.speed), "--volume", str(a.volume)]
    if a.chrome:
        cmd += ["--chrome", a.chrome]
    if a.ffmpeg:
        cmd += ["--ffmpeg", a.ffmpeg]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
