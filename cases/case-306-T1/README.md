# Paper craft SVG animation

来源：<https://codepen.io/UMi101618/pen/BarNVNY>（作者 UMi101618，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C137；档位：T1（按 GT 判定：GT 去掉了动画和跟随鼠标的视差，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：剪纸鱼池／内凹色阶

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
| 删除两条鱼游动的循环动画，位置写成静态值 | 准静态要求去掉循环动画 |
| 删除各层跟随鼠标移动的脚本和过渡 | 跟随鼠标的连续联动属于复杂交互 |

- **静止状态：** 两条鱼停在动画第 14 秒，大鱼有一部分压在上层水纹之上，各层投影清楚。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 图形约 330px 宽，窄屏放得下，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
