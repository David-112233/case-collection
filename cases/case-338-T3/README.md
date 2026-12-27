# Pure CSS 3D Island

来源：<https://codepen.io/honmanyau/pen/vpzqpr>（作者 honmanyau，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C191；档位：T3（按 GT 判定：四个单选钮切换视角并保持，按难度模型 v2.1 为 T3）。
- 特色：透明水岛／弧形楼梯换向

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
| 删除海面、波纹、玻璃平台和树浮动的循环动画，写成第 1.5 秒的静态值 | 准静态要求去掉循环动画 |
| 删除转视角的过渡，点击后直接到位 | 准静态要求去掉过渡 |
| 删除 “Toggle Animation” 复选框和底部说明文字 | 动画已去掉，留着没有作用 |
| 不足 620px 宽时小岛等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 等轴的半透明水块里立着一座小岛，绿色岛面下是柱状岛脚，岛上弧形白楼梯通向浮空的玻璃平台和小树。
- **保留的交互：** 顶部四个单选钮把整座岛分别转到 0、90、180、270 度，背景光的方向跟着变。
- **外部资源：** 无。
- **窄屏：** 不足 620px 时小岛等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
