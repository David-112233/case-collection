# SVG responsive floor plan

来源：<https://codepen.io/Webmassa/pen/dOvxqN>（作者 Webmassa，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C103；档位：T2（按 GT 判定：悬停只改变被悬停房间自身的颜色，按难度模型 v2.1 为 T2）。
- 特色：彩色住宅规划／倾斜俯视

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
| 删除一段调用未定义 `enquire` 的脚本 | 来源运行时就报错，没有任何作用 |
| 删除全局过渡，悬停直接到达终态 | 准静态要求去掉过渡 |
| 八个指向作者网店的外部链接改为 `#` | 外部网站不属于作品内容 |
| 来源 680px 以下把平面图和图标各自旋转 90 度的规则改为整体等比缩小 | 来源的旋转在窄屏上会让图标脱离房间并超出屏幕；沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 来源本身就是静态的，不需要另选。
- **保留的交互：** 悬停某个房间时，该房间的地面和图标直接变色。
- **外部资源：** 无。
- **窄屏：** 不足 780px 时等比缩小。
- **来源自带、未改：** 来源在 680px 以下图标脱离房间、平面图被裁掉，GT 已改为等比缩小；中央有网店标志 wood facture，写需求时要说明文字。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
