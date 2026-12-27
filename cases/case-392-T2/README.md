# Stairs on Wall - Pure CSS

来源：<https://codepen.io/josetxu/pen/GRMdpRM>（作者 josetxu，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C280；档位：T2（按 GT 判定：悬停只让对应的一级台阶翻起，按难度模型 v2.1 为 T2）。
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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除进场时台阶依次翻动的动画，直接显示放平后的样子 | 准静态要求去掉动画 |
| 删除台阶翻起和放平的过渡，直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 深灰蓝空间里，一道红色台阶从左下一级一级升到右上，每级只露出踏面和一条深红前沿；上方是倒垂的浅色锯齿形天花板，下方是竖条浅灰墙，底部深色木地板。
- **保留的交互：** 画面分成 15 列，指针在哪一列，这一列的台阶就直接翻起成一块竖立的红板；移开后直接放平。
- **外部资源：** 无。
- **窄屏：** 375px 宽时主体仍然完整，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
