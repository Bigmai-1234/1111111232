# spec JSON 字段（S4 渲染输入）

spec 是逻辑稿到图之间的中间层：一份 spec = 一张图。写 spec 时**不得新增逻辑稿里没有的内容**。

## 通用字段

| 字段 | 必填 | 说明 |
|---|---|---|
| `type` | 是 | 模块类型：`layers` / `evidence` / `compare` / `timeline` / `mapping` / `causal-cards` / `causal-flow` / `dims` / `metric-cards` / `method-table` |
| `eyebrow` | **强烈建议（硬要求）** | 标题上方小眉题，点明语境，≤16 字，如"抗疟研究逻辑 · 递进解析"；省略时脚本给通用默认眉题 |
| `title` | 建议 | 图标题（≤20 字），34px 大字 |
| `subtitle` | 否 | 副标题/一句话说明 |
| `legend` | 否 | 右上角图例药丸数组 `[{"label":"现象","tone":"input"}]`；`layers`/`evidence`/`dims` 默认自动取 items 的 label+tone；传 `false` 可关闭 |
| `footnote` | 否 | 图注：来源、口径、缩略说明 |
| `width` | 否 | 画布宽，默认 1200；窄栏文章用 800 |
| `margin` | 否 | 页边距，默认 44 |

## 颜色字段（任选其一）

| 写法 | 含义 |
|---|---|
| `"tone": "result"` | 语义槽位，第 1 级 |
| `"tone": "result:3"` | 语义槽位，第 3 级（更强） |
| `"tag": 18` | 直接指定色卡标签号（偏离默认映射时用，需在逻辑稿写明理由） |

槽位名：`frame` `input` `process` `result` `growth` `alt` `note` `cost` `obstacle` `focus`（对应色系见 `palette.md`）。

## 各类型字段

### timeline
```json
{"type":"timeline","title":"…","direction":"h|v（可选，>5 节点自动转 v）",
 "items":[{"label":"1967年","text":"523项目启动","tone":"input"}]}
```

### layers / evidence
```json
{"type":"layers","eyebrow":"抗疟研究逻辑 · 递进解析","title":"三层结构对照表",
 "arrows":["现象→机制 · 探明诱因","机制→方向 · 研发转向"],
 "label_header":"层级维度","body_header":"核心对照内容","figure_header":"关联图示",
 "items":[
   {"label":"现象","text":"疟疾流行、常规药物疗效下降","tone":"input",
    "glyph":"trend","figure_label":"常规药效趋势"},
   {"label":"机制","text":"疟原虫对氯喹等药物产生耐药性","tone":"process",
    "glyph":"network","figure_label":"产生耐药屏障"},
   {"label":"方向","text":"寻找作用方式不同的新型抗疟成分","tone":"result",
    "glyph":"target","figure_label":"全新作用靶点"}]}
```
- `items[].glyph`（可选，默认按 tone 推断）：`trend` 趋势曲线 / `network` 机制网络 / `target` 靶点聚焦 / `flask` 实验提取 / `bars` 柱状指标 / `cycle` 循环迭代 / `book` 文献古籍 / `layers` 三层结构。配 `items[].figure_label`（≤8 字）写在图示卡左上角。
- 有 `note_title` 或任意 `items[].note` 时右侧显示依据栏（黄色虚线框），不再显示图示栏；`evidence` 省略 `note_title` 时默认"依据来源"。
- `note_title`、`note_width`、`note_dashed`、`glyphs`（`false` 可关图示栏）、`column_headers`（默认 true）、`label_width`、`row_gap` 均可选。
`evidence` 字段相同，`note_title` 省略时默认"依据来源"，依据栏为虚线待填框。

### compare
```json
{"type":"compare","left_title":"研究问题：要解决什么","right_title":"研究方法：怎么做",
 "rows":[{"left":"…","right":"…","left_tone":"input","right_tone":"process"}]}
```

### mapping
```json
{"type":"mapping","title":"…",
 "chains":[{"title":"链路一","nodes":[{"label":"…","text":"…","tone":"input"}],
            "edges":["决定","实现"]}],
 "metrics":[{"label":"纯度","value":"98.6%","note":"…","tone":"note"}],
 "constraint":"三者可能相互制约"}
```

### causal-cards
```json
{"type":"causal-cards","title":"…",
 "chains":[{"title":"链A","start_type":"思想起点","start_tone":"input",
            "nodes":[{"label":"…","tone":"input"}],"edges":["因为…","所以…"]}]}
```

### causal-flow
```json
{"type":"causal-flow","title":"…",
 "nodes":[{"label":"…","text":"…","tone":"obstacle"}],
 "edges":["因为失效","所以…"]}
```
节点 >4 时自动蛇形折行，跨行连接线旁注使用 `edges` 中对应位置的值。

### dims
```json
{"type":"dims","title":"…","cols":3,
 "items":[{"label":"原创性","text":"…","tone":"input"}]}
```
`tone` 省略时按 input/process/result/growth/focus 轮转。

### metric-cards
```json
{"type":"metric-cards","title":"…",
 "items":[{"label":"纯度","value":"98.6%","note":"…","tone":"note"}],
 "constraint":"三者可能相互制约"}
```

### method-table
```json
{"type":"method-table","title":"…",
 "columns":[{"key":"m","title":"方法","weight":0.8},{"key":"role","title":"作用"},
            {"key":"limit","title":"局限 / 条件"},{"key":"cost","title":"代价"}],
 "rows":[{"m":"文献溯源","role":"提供线索","limit":"不能替代验证","tone":"input"}]}
```
首列自动加粗并用更深一级底色。

## 生成示例与渲染

```bash
python scripts/render_svg.py --list-types            # 列出类型
python scripts/render_svg.py --demo mapping          # 打印某类型示例 spec
python scripts/render_svg.py spec.json --out fig.svg
python scripts/render_svg.py spec.json --out fig.html --html
```

## 写 spec 的注意事项

- 每条 spec 都写 `eyebrow`；`layers` 每层写 `glyph` + `figure_label`，否则默认图示按 tone 推断、画面偏弱。
- 配色靠语义槽位自然出彩（input 橙 / process 青 / result 绿 / cost 橄榄 / obstacle 棕红 / focus 粉红…）；不要为了"丰富"乱套槽位，也不要整图只用 frame 蓝。
- 文本里的换行用 `\n`，脚本会自动折行；不要手动断行。
- 不要在 spec 里写颜色 hex——只写 `tone` 或 `tag`，颜色由脚本从色卡取。
- 数值、公式、单位照原文写；化学式用下标字符或纯文本（如 `H2O`、`CO₂`），不引入 LaTeX。
- 空缺项写「（待填）」，不要留空字符串（空串会渲染出空卡片）。
- 视频出片（D 档）自动带 `assets/media1.wav` 背景音并 0.5x 慢放，spec 不用写任何音频/速度字段。
