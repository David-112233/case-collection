# Interactive mammalian cell anatomy example using svg - desktop only

来源：<https://codepen.io/ckhammas/pen/LYGRNKM>（作者 ckhammas，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C190；档位：T3（按 GT 判定：点击列表项突出对应细胞器并保持，按难度模型 v2.1 为 T3）。
- 特色：细胞器嵌套／核仁强调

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
| 把 19 段 jQuery 点击代码改写成一段内联脚本，效果不变 | 外链脚本会使门禁 G4 不通过 |
| 不足 900px 宽时整页等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 左边是一枚斜放的细胞剖面，膜、核、内质网、线粒体等层层相套；右边是 19 行名称列表。
- **保留的交互：** 点一项，对应的细胞器保持原色，其余变淡到 20%，该行文字加粗；点 Show all 全部恢复。
- **外部资源：** Google Fonts 的 Quicksand 字体样式表。
- **窄屏：** 不足 900px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
