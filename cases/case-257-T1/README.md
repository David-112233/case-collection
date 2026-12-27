# 3d-animated-house-CSS

来源：<https://codepen.io/DanSmaR/pen/jOrNeWK>（作者 DanSmaR，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C054；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：木屋前廊、屋檐与围栏

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户在本地看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 房子是固定大小，页面变窄时左侧会被切到页面外且滚动不到。不足 1280px 时整个场景等比缩小 | 用户 2026-12-27 原话：“窄屏改称等比缩小可以” |

- **静止状态：** 来源本身就是静态的（标题里的 animated 没有对应代码），不需要另选。
- **保留的交互：** 无（来源没有）。
- **外部资源：** 无。
- **来源自带、未改：** 页面比视口高 16px，可以轻微上下滚动（来源如此），未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
