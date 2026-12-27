# Pure CSS Range Rover Truck 😅 (Enter value higher than 5)

来源：<https://codepen.io/jh3y/pen/MWWowEb>（作者 jh3y，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C342；档位：T3（按 GT 判定：输入数值后车身变化并保持，按难度模型 v2.1 为 T3）。
- 特色：越野车与大脚车切换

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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 删除车身抖动的循环动画 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除换挡时的过渡，直接到位 | 准静态要求去掉过渡 |
| 删除页内脚本 | 脚本不影响默认画面和输入变化 |
| 不足 540px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 浅灰底上一辆紫色老式越野车的侧前视图：车身、车窗里的司机、格栅、车灯、保险杠、天线和行李架都由图形拼成，车轮有轮毂细节；下方标题 “Level of Terrain” 和一个绿框数字输入框，值为 0。
- **保留的交互：** 输入框的数值大于 5 时变成大脚车：车身抬高，车轮变大，露出底盘和悬架，引擎盖上多出一排进气管，车顶多出一排灯，输入框由绿框变红框；改回 0 到 5 恢复。
- **外部资源：** Google Fonts 的 Fredoka One 字体样式表。
- **窄屏：** 不足 540px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
