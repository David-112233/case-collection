# Animated Borromean Rings (with CSS variables)

来源：<https://codepen.io/pottersson/pen/WNeBLxj>（作者 pottersson，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C285；档位：T1（按 GT 判定：GT 去掉了循环动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：三环互扣／六边形环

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
| 删除三个环边转边画出的进场动画和光晕脉动，直接显示画完的样子，光晕取最亮的一刻 | 准静态要求去掉动画 |
| 删除 React 外链脚本，把它生成的结构直接写进页面 | 外链脚本会使门禁 G4 不通过 |

- **静止状态：** 黑底正中红、绿、蓝三个粗六角环互相穿过、谁也不直接套住谁：每个环在交叠处一上一下，内圈又拼成一个小三角，背后有一团白色光晕。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 尺寸随窗口高度缩放，375px 宽时主体仍然完整。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
