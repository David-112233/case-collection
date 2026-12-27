# IKEA - KALLFRONT

来源：<https://codepen.io/ricardo21ferreira/pen/eYjQNex>（作者 ricardo21ferreira，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C266；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：-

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
| 删除按窗口缩放的脚本，改成一条 CSS 缩放规则，结果相同 | 去掉脚本 |
| 删除隐藏页头里的作者链接 | 与作品无关 |

- **静止状态：** 浅灰墙前吊着一盏黑色铁丝吊灯：十五组细铁丝从灯头向外弯成灯笼形再收回，内圈铁丝垂成短弧，中间是带棱的黑色灯座和透明灯泡，墙面有两团柔光。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 来源在窗口小于 639×456 时等比缩小，GT 用 CSS 做同样的缩放。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
