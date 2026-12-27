# Impossible Staircase

来源：<https://codepen.io/jkantner/pen/vXBPLV>（作者 jkantner，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C059；档位：T3（按 GT 判定：GT 没有动画和脚本；点击楼梯后视角保持在另一侧，再点恢复，按难度模型 v2.1 为 T3）。
- 特色：闭环楼梯、红球与缺口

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
| 删除红球的 `rollBall` 和传送带的 `runBelt` 循环动画及其 `@keyframes` | 准静态要求去掉循环动画 |
| 删除视角旋转和侧面变色的 0.6 秒过渡、`will-change` | 点击后直接到终态 |
| 不足 480px 宽时根据宽度缩小字号（楼梯全部用 em），箭头宽度由 118px 改为等值的 2.36em 一起缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 红球停在来源动画 42.857% 的关键帧，也就是正好压在一级台阶正中（`translate3d(3em, 5em, 3.889em)`）；连接缺口的传送带停在起始位置。
- **保留的交互：** 点击楼梯切换两个视角，另一侧能看到缺口和传送带；指针在楼梯上时，下方显示转向箭头。切换由隐藏的复选框实现，没有脚本。
- **外部资源：** 无。
- **窄屏：** 不足 480px 时等比缩小。
- **来源自带、未改：** 页面比视口高 16px，但 `body` 是 `overflow: hidden`，不能滚动，未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
