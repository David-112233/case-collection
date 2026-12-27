# Another circular menu (SO) 2024 update

来源：<https://codepen.io/thebabydino/pen/nKzaPQ>（作者 thebabydino，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C589；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：半圆转盘菜单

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
| 删除选中和悬停的过渡，直接到位 | 准静态要求去掉过渡 |
| 修好点击脚本：变量名 a 改回 A，点扇格能切换选中 | 来源写错，点击只会报错；用户 2026-12-27：“两个都修” |
| 删除脚本里按 Esc 的一段 | 来源没写完，按了没有任何效果 |

- **静止状态：** 米色带细噪点的底上，窗口下沿露出半个圆形转盘：浅灰扇环分成三格，左边耳机、中间天气、右边山林图标，中间一格选中，外缘橙色、分隔线橙色、橙色图标和字 “WEATHER”；转盘中心是橙色渐变圆钮；上方一块带小尖角的白色气泡，排着雨伞、雨云、齿轮三个灰色凹陷图标，气泡底边有一道深色厚边。
- **保留的交互：** 点左格或右格，选中移到那一格：外缘变橙色，图标缩小变橙色，下面出现文字 “MUSIC” 或 “NATURE”，中间一格变回灰色大图标，上方气泡消失；点回中间一格，气泡重新出现。指针移到某个扇格或气泡图标上，灰色图标变成橙红色渐变。
- **外部资源：** 无。图标是系统自带的表情符号经滤镜处理而成，换系统图标形状会不同。
- **窄屏：** 尺寸随窗口短边变化，375px 宽时完整。
- **来源自带、未改：** 点气泡里的图标后，它会一直保持橙色，点到别处才恢复。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
