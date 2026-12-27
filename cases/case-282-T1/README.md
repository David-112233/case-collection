# Pure CSS Monument Valley II (not for mobile Safari)

来源：<https://codepen.io/miocene/pen/NWRWQpX>（作者 miocene，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C087；档位：T1（按 GT 判定：GT 去掉了全部动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：纪念碑谷桥塔、悬梁阶梯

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
| 删除约 116 段动画，把第 12 秒各部件的位置、颜色、透明度写成静态值 | 准静态要求去掉动画 |
| 不足 454px 宽时画框等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 固定在来源 90 秒动画的第 12 秒：标题遮罩已消失，第一座建筑（桥塔、悬梁、阶梯、尖顶塔楼）完整可见。
- **保留的交互：** 无。
- **外部资源：** 只有 Google Fonts 的 Prompt 字体样式表（标题在这一刻已隐去）。
- **窄屏：** 不足 454px 时等比缩小。
- **来源自带、未改：** 场景取自游戏《纪念碑谷》，写需求时要避免点名原作。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
