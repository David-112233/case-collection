# A Pure CSS Game - You Must Build a Lighthouse.

来源：<https://codepen.io/ivorjetski/pen/OJXbvdL>（作者 ivorjetski，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C367；档位：T1（按 GT 判定：GT 去掉了动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：湖心岛两棵大树和树屋，带水面倒影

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
| 昼夜循环、树屋搭建、冒烟和水波的动画写成第 5 秒的静态值，此时是白天，树屋已经搭好 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除游戏操作：建造格子、按钮、画质菜单、胜负文字、作者签名 | GT 只保留一个静态场景；游戏靠限时昼夜循环推进，不能按状态评测 |
| 删除没有用到的约 6500 条样式规则 | 来源 1.6 MB，绝大多数是其他格子和其他画质的样式，删除后画面不变 |
| 窗口又窄又高时等比缩小，水面铺到窗口底部 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 灰到粉白渐变的天空下一座细长小岛，岛上一高一矮两棵大树，树干分叉、有明暗竖纹，树冠由多片重叠的橙黄椭圆组成；矮树干上挂着一间木屋：条纹屋顶、木板墙、门上小窗、带栏杆的露台、斜撑和冒烟的烟囱，一架长梯通到岛面；下半部是水面，树、木屋和梯子的倒影在水里渐渐变淡，水面有一圈浅浅的波纹；顶上露出半个发光的太阳，四周有暗角。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 窗口宽高比小于约 0.81 时按宽度等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
