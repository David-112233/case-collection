# HTML + CSS  + SVG Grandfather Clock

来源：<https://codepen.io/vuild/pen/GXLXjQ>（作者 vuild，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C136；档位：T1（按 GT 判定：GT 去掉了全部动画和走时，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：挂钟叠盘／窗框／壁灯

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 删除约 55 段动画（摆钟、烛光、蜘蛛、窗外昼夜和闪电、雕像眨眼、吊灯晃动、整页淡入），写成第 20.5 秒的静态值 | 准静态要求去掉动画 |
| 原来有动画的七类元素加 `will-change: transform` | 保持来源的分层，否则云端软件渲染会漏画下半页；画面不变 |
| 时钟由读取当前时间改为固定的 10:08:36，删除走时脚本和齿轮转动脚本 | 每次打开画面不同，无法稳定评测 |

- **静止状态：** 固定在同一时刻：时钟指向 10:08:36，摆锤垂直，吊灯静止，窗外是白天，蜘蛛悬在右上方，雕像闭着眼。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 来源自带窄屏规则（1200px 以下隐藏窗户和雕像），不需要另外处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
