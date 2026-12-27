# Habbo Hotel Isometric Perspective - 26.565 degrees (arctangent of 0.5).

来源：<https://codepen.io/PortalPacific/pen/ZEZJKyv>（作者 PortalPacific，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C183；档位：T2（按 GT 判定：只有这组方块悬停时自身明暗变化，按难度模型 v2.1 为 T2）。
- 特色：彩色块体／错层遮挡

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
| 把 d3 每次随机生成的方块固定成其中一组，直接写成 SVG | 来源每次刷新都不同，无法对比；外链脚本也会使门禁 G4 不通过 |
| 删除滚轮缩放和拖动 | 属于复杂交互 |
| 删除第二个空白 SVG | 没有内容 |
| 不足 860px 宽时等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 大大小小的彩色长方体拼满一个菱形底面，高低不一、互相遮挡，每块有亮、中、暗三个面和白色描边。
- **保留的交互：** 悬停某一块时，它保持原色，其余方块变淡。
- **外部资源：** 无。
- **窄屏：** 不足 860px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
