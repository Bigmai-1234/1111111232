# D 档：本地确定性出片（视频为主时走这条）

在"要真正的视频文件、可离线、每帧文字与配色精确"时使用。产出 MP4（H.264 + AAC 背景音），**不联网、不调 AI 视频 API、无 npm 依赖**。若本机缺 Chrome/ffmpeg/Node，**不要安装**，退回 C 档提示词。

> 默认即合规（2026-12 起）：**所有 D 档视频统一 1280×720 画布，自带 `assets/media1.wav` 背景音，并以 0.5x 慢放**。这三个是硬要求，出片命令无需额外参数；不要改成静音、常速、删除音轨或其它尺寸。

## 依赖门槛（缺一即退回 C 档）

| 依赖 | 要求 | 检查 |
|---|---|---|
| Node | ≥ 22（内置 WebSocket 与 fetch） | `node -v` |
| Chrome / Edge | 任意新版，脚本自动探测两处默认安装路径 | `--chrome` 可指定 |
| ffmpeg | 在 PATH 或 `--ffmpeg` 指定（需含 libx264、aac、atempo） | `ffmpeg -version` |
| 背景音 | skill 内置 `assets/media1.wav`（缺失即报错，需从项目 `media-factory/视频成品/media1.wav` 复制回来） | `ls assets/media1.wav` |

## 管线

```
spec.json ──render_svg.render()──▶ 静态 SVG（科技感版式 + 50 色卡，网格底/渐变卡/徽章/矢量小图）
          ──render_video.build_html()──▶ 动画单文件 HTML（内联 SVG 装入 1280×720 舞台等比居中，原生 JS seek(t)，时间轴按 0.5x 拉长）
          ──capture.mjs（Chrome 无头 + CDP 逐帧截图 PNG 管道）──▶ ffmpeg 编码 H.264 并混入 AAC 背景音
```

## 输出规格（硬规格：1280×720）

| 项 | 规则 |
|---|---|
| 画布 | **1280×720**（16:9，偶数尺寸），`render_video.py` 默认 `--size 1280x720` |
| 适配 | spec 的 SVG（默认 1200 宽、高度随内容 386–665）整体等比缩放（当前为 1.067×，宽铺满 1280），垂直居中，上下不足处纯白留边；不裁切、不拉伸、不改版式 |
| 例外 | 仅当用户明确要求其它尺寸才可 `--size WxH`（偶数）或 `--size native`（保持 SVG 原尺寸） |
| 校验 | `ffprobe` 必须读到 `width=1280 height=720`；批跑后用一条命令核对全部成品 |

## 视觉版式规范（由 render_svg.py 内建，spec 只填内容）

| 要素 | 实现（保证"层次分明、色彩丰富、科技感强、图文并茂"） |
|---|---|
| 背景与顶栏 | 纯白底 + 浅蓝 26px 网格底纹 + 顶部 6px 多彩渐变条（蓝→青→青绿→绿） |
| 标题区 | `eyebrow` 语境眉题（圆点 + 13px 加粗）+ 34px 大标题 + 右侧图例药丸（自动取条目 label/tone） |
| 卡片 | 同标签「浅底→白」极淡渐变 + 同色系描边 + 左侧 5px 深色条 + 大圆角 |
| 层次 | `layers`/`evidence` 带左侧进度轨编号徽章（01/02/03）、栏目标题（层级维度 / 核心对照内容 / 关联图示 / 依据来源）、层内"第一层"小 chip + 大字标签 + 竖向分隔线 |
| 色彩 | 语义槽位用不同色系（input 橙 / process 青 / result 绿 / cost 橄榄 / obstacle 棕红 / focus 粉红…），单图 4–5 色系；同系用 1–5 级深浅 |
| 图文并茂 | `layers` 每行右侧"关联图示"白底圆角小图（`glyph`: trend/network/target/flask/bars/cycle/book/layers，配 `figure_label` ≤8 字）；`evidence` 右侧为虚线依据栏；其它模块带药丸旁注、编号圆徽、箭头与渐变节点卡 |
| 禁止 | 退回纯白底单色矩形纯文字版式；手写 SVG；色卡外颜色/阴影/发光/照片贴图 |

## 动画规范（内建，勿改写；已含 0.5x 慢放）

时间轴按 `slow = 1 / speed`（默认 `speed=0.5` → `slow=2`）整体拉长，动画页与 MP4 同速：

| 项 | 规则（默认 speed 0.5 的实际值） |
|---|---|
| 顺序 | 按 SVG 中分组出现顺序（= 阅读顺序：标题 → 各节点 → 箭头 → 下一节点）逐个显现 |
| 粒度 | **逐节点**：链的每个节点卡、每条箭头（含标注）、时间轴每个节点、网络每条关系、机制每个部件、表格每行、证据卡每张、指标卡每张都是独立分组；禁止把整条链 / 整条时间轴塞进一个分组一次性出现 |
| 起始 | 第一个元素在 `0.45×slow` 秒出现（默认 0.90s） |
| 间隔 | `gap = min(0.42×slow, 4.2×slow/(N-1))` 秒（默认封顶 0.84s，步数多时自动收紧；18 步约 0.49s） |
| 单体时长 | `0.5×slow` 秒（默认 1.0s），缓动 easeOutCubic |
| 节点类 | 透明度 0→1 + 上移 14px→0 |
| 连线类 | 线用 `stroke-dashoffset` 描出，多边形箭头在进度 72% 后弹入 |
| 总时长 | `max(7.0×slow, 显现结束 + 2.4×slow 停留)`；逐节点后一般 14–15.5s；末帧 = 完整图（可当封面） |
| 运镜 | 画布内不做运镜、不缩放、不做循环动效；无字幕（低成本边界） |

DOM 顺序即阅读顺序，也是动画播放顺序。写 spec 时节点数组必须按叙事顺序排列；不要指望渲染器替你重排。分组的产生在组件里（`comp_chain` / `comp_timeline` / `comp_network` / `comp_mechanism` / `comp_compare` / `comp_table` / `comp_metrics` / `comp_section` / `comp_zoom` / `comp_evidence`），逐段调用 `cv.add(frag, kind)`；测试 T18 锁死「节点逐个成组、组序=阅读顺序、相邻节点间有独立箭头步」。

## 背景音规范（内建，勿删）

| 项 | 规则 |
|---|---|
| 音源 | `assets/media1.wav`（`--audio` 可换其他 wav；缺失直接报错不出片） |
| 铺底 | `-stream_loop -1` 循环，`-shortest` 裁到与视频等长 |
| 变速 | 与画面同步：`atempo=speed`（默认 `atempo=0.5`，即音频也放慢 2 倍、音高不变） |
| 淡出 | 结尾 0.6s `afade=t=out`，避免硬切 |
| 编码 | AAC 192kbps / 48kHz / 立体声；`--volume` 默认 1.0 |
| 音量自检 | `ffmpeg -hide_banner -i x.mp4 -af volumedetect -vn -f null - 2>&1 | grep mean_volume`（应明显高于 -90dB，非静音） |

## 命令

```bash
# 出片（默认：1280×720 + 0.5x 慢放 + assets/media1.wav 背景音，同时写动画页 HTML 与 .mp4）
python scripts/render_video.py spec.json --out 01_xxx.mp4 --html 动画页/01_xxx.html

# 只出可交互动画页（浏览器打开自动播一次；?static 直接看终态；动画页同为 0.5x 速度，无音频）
python scripts/render_video.py spec.json --html-only --html 01_xxx.html

# 可选参数：--size 1280x720（默认，勿改）  --fps 30  --crf 20  --volume 0.8  --audio 其他.wav
# --hold / --max-reveal 以 1x 计，脚本自动乘 1/speed；--speed 默认 0.5，非用户明确要求不要改
# --preset 默认 medium；实测换 veryfast 不提速还降画质，不要动
```

动画页在浏览器里也可直接播放（打开即自动播一遍，播完停在完整图），适合放在文章或 PPT 里做"可点开看"的版本。

## 批量流程

```bash
# 目录下全部 spec → 统一 1280×720 成品（并发 3、临时文件写完后原子替换、末尾打印成功/失败汇总）
python scripts/render_batch.py specs --out-dir 已加音频 --html-dir 动画页 --jobs 3 --size 1280x720

# 未变化的 spec 自动跳过（指纹一致）；要强制全量重跑加 --force
python scripts/render_batch.py specs --out-dir 已加音频 --html-dir 动画页 --jobs 3 --force

# 单条串行（等价，慢）
for f in specs/*.json; do b=$(basename "$f" .json);
  python scripts/render_video.py "$f" --out "视频成品/$b.mp4" --html "视频成品/动画页/$b.html";
done
```

绑定到演示 HTML 时，成品文件名保持与 spec 同名（`01_xxx.mp4`…`18_xxx.mp4`），构建脚本按文件名前缀 `01`→`m01` 内嵌即可，无需改映射表。

## 成本与提速（2026-12-16 实测）

D 档的成本是**时间**不是钱（纯本地、不调任何付费 API）。单条 1280×720、30fps、约 19.7s 的视频约 590 帧，实测耗时与降本手段如下。

### 帧数分布：约 29% 的帧画面完全相同

以 17 步、19.69s 的三层结构对照表为例（`start=0.9s`、`gap=0.8125s`、`sd_eff=1.0s`、`reveal_end=14.9s`）：

| 区间 | 帧数 | 画面 |
|---|---|---|
| 0 ~ 0.9s | 27 | 空白背景，**完全静止** |
| 0.9 ~ 14.9s | 420 | 逐项显现，每帧都在变 |
| 14.9 ~ 19.7s | 144 | 完整图停留，**完全静止** |

头尾共 171 帧（29%）逐像素相同，却各自走了一遍 seek → PNG 截图 → base64 传输 → ffmpeg 解码。

### 已内建的两条无损提速

**① 静止帧复用**（`render_video.py` 的 `window.__key` + `capture.mjs` 逐帧比对）

动画页导出状态键 `key(t)` = 各元素 p 值的字符串；画面完全由 p 值决定，**键相同即逐像素相同**。`capture.mjs` 每帧先取键，键与上一帧相同就复用上一个 PNG buffer，不截图。

| | 耗时 | 截图 | 复用 | SSIM vs 优化前 | 文件字节 |
|---|---|---|---|---|---|
| 优化前 | 41.1s | 591 | 0 | — | 914175 |
| 优化后 | **29.3s** | 421 | 170（29%） | **1.000000（inf）** | 914175 |

**严格无损**：SSIM = 1.0（inf）、文件字节数完全一致。

**② 增量缓存**（`render_batch.py` 的 `.fp` 指纹文件）

指纹 = spec 内容 + `render_video.py` / `capture.mjs` / `render_svg.py` 三个脚本内容 + `size/fps/crf/speed/preset` 参数的 SHA-256。指纹一致且成品存在 → 跳过。

| 场景 | 耗时 |
|---|---|
| 18 条全量首跑 | 215s |
| 18 条未变化重跑 | **0.1s**（全部跳过） |
| 改 1 条 spec 后重跑 | **15.4s**（17 条跳过，只重跑改的那条） |

改版式、调参数、升级渲染器都会让指纹变化并自动重跑，不会用到过期成品。要强制全量重跑加 `--force`。

### 禁止的"提速"手段（实测会降画质或不提速）

| 手段 | 实测结果 | 结论 |
|---|---|---|
| `--preset veryfast` | 29.4s vs medium 28.9s（**反而略慢**），SSIM 掉到 0.9969 | ❌ 瓶颈在截图不在编码，白丢画质 |
| 降 `--fps`（30→24） | 帧数省 20% | ❌ 缓动流畅度可见下降，收益不值 |
| JPEG 中间格式 | 截图与传输快 40–60% | ❌ 4:2:0 色度抽样会糊掉细线文字与色块边缘 |
| 调高 `--crf` | 体积变小、编码略快 | ❌ 文字边缘出现压缩振铃 |
| 缩短停留 `--hold` | 尾部静止帧变少 | ❌ 停留是留给读者看完整图的时间，属内容而非浪费 |

**判断原则**：先测瓶颈在哪，再动参数。本管线瓶颈是 Chrome 逐帧 PNG 截图与 base64 传输（约 70ms/帧），不是 ffmpeg 编码——所以调编码参数一律无效，唯一的无损空间是"不重复截相同的画面"。

### 流程层面的降本（收益最大）

1. **先判要不要视频**：静态结构（对照表、评价卡、证据卡）用 B 档 SVG/PNG 即可，脚本渲染秒级、零成本。要升 D 必须满足决策门的三条判据。
2. **先出 1 条验证再批量**：单条 30s 就能发现版式/配色/文字问题，避免 18 条跑完才发现要整批返工。
3. **只改动的 spec 才重跑**：靠增量缓存，改 1 条只需 15s 而不是 215s。
4. **不重复出片**：同一套 spec 不要为了"换个文件名"重跑。



1. **先过静态关**：`render_svg.py` + `check_palette.py` + `lint_svg.py` 全绿，再出片（静态都不合规，视频必然不合规）。
2. **版式目视**：打开 SVG 或末帧确认层次/配色/科技感/图文（网格底、渐变顶条、眉题+图例、徽章、色条、layers 矢量小图）齐全，不是朴素白底版。
3. **出片后核对音视频轨**：
   ```bash
   ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels -show_entries format=duration -of default=noprint_wrappers=1 x.mp4
   ```
   必须同时看到 `h264` 视频轨（**width=1280 height=720**、帧数=时长×fps）与 `aac` 音频轨（48000Hz、2 声道）；`format.duration` 应约为同 spec 常速时长的 2 倍（0.5x 慢放）。
4. **非静音确认**：`volumedetect` 的 mean_volume > -50dB 即可（背景音通常约 -20~-32dB）。
5. **抽帧目视**：`ffmpeg -i x.mp4 -vf "select='eq(n\,0)+eq(n\,half)+eq(n\,last)',tile=1x3" -frames:v 1 check.png`，看首帧非空、中段在按序显现、末帧完整。
6. 记下每条时长与体积（1280×720、0.5x 慢放下一般 14–22s、0.5–1.5MB）。

## 常见故障

| 现象 | 原因 | 处理 |
|---|---|---|
| `背景音缺失` 退出 | `assets/media1.wav` 被删或 `--audio` 路径错 | 从 `E:\programs\0000_norbel\0006_个性化教学\media-factory\视频成品\media1.wav` 复制到 `assets/media1.wav` |
| 成片无声音 | 绕过脚本直接调 capture.mjs 未传 `--audio` | 用 `render_video.py` 出片；capture.mjs 缺音频会直接报错拒出 |
| 速度没变慢 | 有人传了 `--speed 1` | 去掉该参数，默认 0.5 |
| 页面未就绪：`window.__seek 不存在` | 动画页 JS 语法错或文件路径含特殊字符 | 用浏览器打开该 HTML 看控制台；确认 `--html` 路径存在 |
| 视频全白 | 自动播放与外部 seek 抢占时间轴 | 确认 HTML 里有 `window.__CAPTURE_MODE` 判断（脚本已内建，勿删） |
| 动画节奏乱 | 浏览器里手动改过 HTML 脚本 | 重跑 `render_video.py` 重新生成，不改生成物 |
| Chrome 找不到 | 非默认安装位置 | `--chrome "路径"` 或设环境变量 `CHROME` |
| ffmpeg 找不到 | 不在 PATH | `--ffmpeg "路径"` 或设 `FFMPEG` |
| 高度为奇数导致编码失败 | 画布高奇数 | 脚本已用 `scale=trunc(iw/2)*2:trunc(ih/2)*2` 处理 |

## 与其他档位的关系

- 视频是"主交付"时：A（逻辑稿）→ D（视频）→ 可选 B（用末帧或 `render_svg.py` 出静态图作封面/文章插图）。
- 本机没有 Chrome/ffmpeg：不装工具，转 C 档给提示词，由用户在外部 App 生成。
