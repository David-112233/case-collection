# Sleeping (Pure CSS | No Image, SVG, Canvas!)

来源：<https://codepen.io/Alireza29675/pen/YVMBOg>（作者 Alireza29675，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C559；档位：T1（按 GT 判定：GT 去掉了动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：阳光斜照的俯视卧室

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
| 打哈欠、猫转头和手机亮屏的动画停在起点 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除页面里隐藏的作者信息和注释脚本 | 看不见，与作品无关 |
| 不足 860px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 深紫底上俯视的卧室：一张床上睡着一个男孩，脸和头发由圆形和圆角块拼成，盖着灰紫色被子；窗外的橙红色阳光斜射进来，被窗格切成几块平行四边形，落在被子、枕头、床头柜和地上，照到的地方颜色变亮，地上的光里还有一只猫的影子；左边床头柜上有台灯和手机，床边一双拖鞋。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 不足 860px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
