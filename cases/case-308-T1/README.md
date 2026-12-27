# Impossible Waterfall Illusion - Pure CSS

来源：<https://codepen.io/josetxu/pen/PoaQMgO>（作者 josetxu，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C144；档位：T1（按 GT 判定：GT 去掉了动画、悬停旋转和按住放大，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：不可能瀑布／交错水槽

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
| 删除水流、水花、水车的循环动画，写成静态值 | 准静态要求去掉循环动画 |
| 删除悬停时整个场景自转和按住放大 | 连续旋转属于动画；按住放大只为配合旋转看细节 |

- **静止状态：** 水流、水花和水车停在动画第 1.5 秒，场景保持默认视角。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 全部尺寸用 vmin，窄屏自动缩小，不需要处理。
- **来源自带、未改：** 造型取自埃舍尔《瀑布》的不可能图形，写需求时按形体描述，不点名原作。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
