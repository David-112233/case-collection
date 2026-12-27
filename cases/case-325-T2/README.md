# CSS3 + SVG animated conveyor

来源：<https://codepen.io/alexanderisora/pen/QEZBaE>（作者 alexanderisora，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C168；档位：T2（按 GT 判定：只有机器图悬停时自身几个部件变化，按难度模型 v2.1 为 T2）。
- 特色：输送带／机壳遮挡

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
| 删除文件、纸箱、滚轮、指示灯和滑块的循环动画，写成第 12 秒的静态值 | 准静态要求去掉循环动画 |
| 删除悬停过渡，直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 线条画的打包机器：文件从左上方飘入，纸箱从右边沿输送带送出，部分被机壳挡住。
- **保留的交互：** 悬停机器图：烟囱顶盖抬高一点，一小块橙色的烟出现在烟囱右上方。
- **外部资源：** 无。
- **窄屏：** 图形随窗口宽度缩放，不需要处理。
- **来源自带、未改：** 那块烟在不悬停时落在机器左脚边（来源的缩放原点按整张图计算），GT 保持来源。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
