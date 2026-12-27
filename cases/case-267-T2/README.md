# Pure CSS Sandwich - Hover Animation #cpc-sandwich

来源：<https://codepen.io/rafaelavlucas/pen/WBWxwv>（作者 rafaelavlucas，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C068；档位：T2（按 GT 判定：GT 没有动画和脚本；指针移到三明治上各层分开，移开即还原，按难度模型 v2.1 为 T2）。
- 特色：三明治拆层、镂空奶酪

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
| 删除右下角作者的社交链接菜单（主页、Dribbble、LinkedIn，含 4 张外链图标） | 作者推广入口，与作品无关 |
| 删除各层分开、合拢的过渡，以及没有对应关键帧的 `animation: anime` | 悬停后直接到终态 |
| 不足 720px 宽时整个画面等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 三明治合拢的默认状态；悬停时的分层状态取来源过渡的终态。
- **保留的交互：** 指针移到三明治上，顶层面包、奶酪、番茄、生菜分开；移开合拢。
- **外部资源：** 只有 Google Fonts 的 Kalam 字体样式表（`@import`）。
- **窄屏：** 不足 720px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
