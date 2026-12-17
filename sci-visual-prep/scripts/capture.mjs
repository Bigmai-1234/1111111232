#!/usr/bin/env node
// capture.mjs —— 本地确定性出片：Chrome 无头 + CDP 逐帧截取动画 HTML，管道送 ffmpeg 编码 MP4 并混入背景音
// 无 npm 依赖（Node 22 内置 WebSocket / fetch），不联网。
//
// 用法：node capture.mjs <anim.html> <out.mp4> <width> <height> <fps> <duration秒>
//       --audio <背景音wav> [--speed 0.5] [--volume 1.0] [--crf 20] [--chrome <路径>] [--ffmpeg <路径>]
// 硬要求：必须带背景音（默认由 render_video.py 传入 assets/media1.wav）；speed 默认 0.5（半速慢放），
//         音频用 atempo 同步放缓并循环铺满全片，结尾 0.6s 淡出。

import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const argv = process.argv.slice(2);
if (argv.length < 6) {
  console.error("用法: node capture.mjs <anim.html> <out.mp4> <width> <height> <fps> <duration> --audio <wav>");
  process.exit(2);
}
const [htmlPath, outPath, W, H, FPS, DUR] = [argv[0], argv[1], +argv[2], +argv[3], +argv[4], +argv[5]];
const opt = (k, d) => { const i = argv.indexOf(k); return i > 0 ? argv[i + 1] : d; };
const CHROME = opt("--chrome", process.env.CHROME
  || ["C:/Program Files/Google/Chrome/Application/chrome.exe",
      "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"].find(p => existsSync(p)));
const FFMPEG = opt("--ffmpeg", process.env.FFMPEG || "ffmpeg");
const CRF = opt("--crf", "20");
const FMT = opt("--format", "png");
const AUDIO = opt("--audio", "");
const SPEED = Math.max(0.01, parseFloat(opt("--speed", "0.5")));
const VOLUME = Math.max(0, parseFloat(opt("--volume", "1.0")));
if (!CHROME || !existsSync(CHROME)) { console.error("找不到 Chrome/Edge，可用 --chrome 指定"); process.exit(2); }
if (!existsSync(htmlPath)) { console.error("找不到 HTML: " + htmlPath); process.exit(2); }
if (!AUDIO || !existsSync(AUDIO)) { console.error("背景音缺失：必须通过 --audio 提供 media1.wav（D 档不可静音出片）"); process.exit(2); }

const sleep = ms => new Promise(r => setTimeout(r, ms));
const PORT = 9300 + Math.floor(Math.random() * 500);
const profile = mkdtempSync(join(tmpdir(), "svp-chrome-"));

const chrome = spawn(CHROME, [
  "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
  "--no-default-browser-check", "--disable-extensions", "--mute-audio",
  "--force-device-scale-factor=1", "--allow-file-access-from-files",
  `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  "--window-size=1280,800", "about:blank",
], { stdio: "ignore" });

// Windows 下 chrome.kill() 只杀主进程，GPU/渲染子进程会变成孤儿继续占用内存与句柄，
// 批量渲染时越积越多会把后续 capture 卡死（2026-12-16 实测 12 号卡住 12 分钟）。
// 统一走进程树强杀，并在退出前删掉本次 profile 目录。
function killChrome() {
  try {
    if (process.platform === "win32") spawnSync("taskkill", ["/PID", String(chrome.pid), "/T", "/F"], { stdio: "ignore" });
    else chrome.kill("SIGKILL");
  } catch { try { chrome.kill(); } catch {} }
}

async function getJSON(path) {
  const r = await fetch(`http://127.0.0.1:${PORT}${path}`);
  return r.json();
}

let target = null;
for (let i = 0; i < 80 && !target; i++) {
  try {
    const list = await getJSON("/json/list");
    target = list.find(t => t.type === "page" && t.webSocketDebuggerUrl);
  } catch { /* 还没起来 */ }
  if (!target) await sleep(150);
}
if (!target) { killChrome(); console.error("Chrome 调试端口未就绪"); process.exit(3); }

const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error("WS 连接失败")); });

let seq = 0;
const pending = new Map();
ws.onmessage = ev => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) {
    const p = pending.get(m.id); pending.delete(m.id);
    m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result);
  }
};
const send = (method, params = {}) => new Promise((res, rej) => {
  const id = ++seq; pending.set(id, { res, rej });
  ws.send(JSON.stringify({ id, method, params }));
});

// atempo 单次支持 0.5–2.0，超出时链式串联；speed=0.5 即整体再慢 2 倍
function tempoFilters(speed) {
  const out = [];
  let s = speed;
  while (s < 0.5 - 1e-9) { out.push("atempo=0.5"); s /= 0.5; }
  while (s > 2.0 + 1e-9) { out.push("atempo=2.0"); s /= 2.0; }
  if (Math.abs(s - 1) > 1e-6) out.push("atempo=" + s.toFixed(4));
  return out;
}

const t_begin = Date.now();
await send("Page.enable");
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
await send("Page.addScriptToEvaluateOnNewDocument", { source: "window.__CAPTURE_MODE = true;" });
await send("Page.navigate", { url: pathToFileURL(htmlPath).href });

let ready = false;
for (let i = 0; i < 100; i++) {
  const r = await send("Runtime.evaluate", { expression: "!!(window.__seek && document.readyState === 'complete')", returnByValue: true });
  if (r.result && r.result.value) { ready = true; break; }
  await sleep(80);
}
if (!ready) { killChrome(); console.error("页面未就绪：window.__seek 不存在（HTML 加载失败？）"); process.exit(3); }
await send("Runtime.evaluate", { expression: "document.fonts && document.fonts.ready", awaitPromise: true });

const fadeStart = Math.max(0, DUR - 0.6);
const af = [...tempoFilters(SPEED), `volume=${VOLUME.toFixed(3)}`, `afade=t=out:st=${fadeStart.toFixed(3)}:d=0.6`, "aresample=48000"];
const filter = `[0:v]scale=trunc(iw/2)*2:trunc(ih/2)*2[v];[1:a]${af.join(",")}[a]`;

const ff = spawn(FFMPEG, [
  "-y", "-hide_banner", "-loglevel", "error",
  "-f", "image2pipe", "-vcodec", FMT === "png" ? "png" : "mjpeg", "-framerate", String(FPS), "-i", "-",
  "-stream_loop", "-1", "-i", AUDIO,
  "-filter_complex", filter,
  "-map", "[v]", "-map", "[a]",
  "-c:v", "libx264", "-preset", opt("--preset", "medium"), "-crf", CRF, "-pix_fmt", "yuv420p",
  "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
  "-shortest", "-movflags", "+faststart", outPath,
], { stdio: ["pipe", "inherit", "inherit"] });
let ffErr = null;
ff.on("error", e => { ffErr = e; });

const total = Math.round(DUR * FPS);
// --no-reuse 仅供 bench.py 测"优化前"基线用；正常出片不要传（默认复用静止帧，严格无损）
const NO_REUSE = argv.includes("--no-reuse");
let lastKey = null, lastBuf = null, shots = 0, reused = 0;
for (let i = 0; i < total; i++) {
  const t = i / FPS;
  // 一次 evaluate 同时完成 seek 与取状态键
  const r = await send("Runtime.evaluate", {
    expression: `(()=>{window.__seek(${t.toFixed(4)});return window.__key(${t.toFixed(4)});})()`,
    returnByValue: true,
  });
  const k = r.result && r.result.value;
  if (!NO_REUSE && k !== undefined && k === lastKey && lastBuf) {
    // 画面与上一帧逐像素相同：复用 buffer，不截图（零画质损失）
    reused++;
    if (!ff.stdin.write(lastBuf)) await new Promise(r => ff.stdin.once("drain", r));
    continue;
  }
  // optimizeForSpeed：PNG 走快压缩（zlib 级别降低），实测输出逐字节一致（md5 相同）、
  // 抓帧时间 -15%，无损。JPEG 虽再快一点，但有损且体积更大，不用。
  const shot = await send("Page.captureScreenshot",
    FMT === "png" ? { format: "png", fromSurface: true, optimizeForSpeed: true }
                  : { format: "jpeg", quality: 95, fromSurface: true });
  lastBuf = Buffer.from(shot.data, "base64");
  lastKey = k;
  shots++;
  if (!ff.stdin.write(lastBuf)) await new Promise(r => ff.stdin.once("drain", r));
}
ff.stdin.end();
const code = await new Promise(res => ff.on("close", res));
ws.close();
killChrome();
await sleep(200);
try { rmSync(profile, { recursive: true, force: true }); } catch {}

if (ffErr) { console.error("ffmpeg 启动失败: " + ffErr.message); process.exit(4); }
if (code !== 0) { console.error("ffmpeg 编码失败, exit=" + code); process.exit(5); }
const pct = total ? Math.round(reused * 100 / total) : 0;
console.log(`已生成 ${outPath}  ${total} 帧 @${FPS}fps  ${DUR.toFixed(1)}s  音频 ${SPEED}x  截图 ${shots} / 复用 ${reused}（${pct}%）  ${((Date.now() - t_begin) / 1000).toFixed(1)}s 完成`);
process.exit(0);
