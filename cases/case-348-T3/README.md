# Interactive Cardboard Box (CSS 3D)

来源：<https://codepen.io/JapperCat/pen/ZEMVbMJ>（作者 JapperCat，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C214；档位：T3（按 GT 判定：五根滑杆改变纸箱并保持，按难度模型 v2.1 为 T3）。
- 特色：纸箱翻盖／角度滑杆／内壁显露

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
| 把 jQuery 的滑杆代码改写成一段内联脚本，效果不变；删除 prefixfree 外链脚本 | 外链脚本会使门禁 G4 不通过 |
| 删除形变的过渡 | 准静态要求去掉过渡 |
| 删除一段被注释掉的砝码图标 | 没有任何作用 |
| 不足 450px 宽时等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 半开的牛皮纸箱斜放在青粉两色背景上，能看到内外箱盖、胶带、运输标志和内壁。
- **保留的交互：** 五根滑杆分别调纸箱的高、宽、深、水平转角和箱盖打开角度，纸箱直接变到对应形状；高度低于 220px 时侧面的 “HEAVY” 等标志隐藏。
- **外部资源：** 无。
- **窄屏：** 不足 450px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
