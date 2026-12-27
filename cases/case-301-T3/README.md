# Pure CSS drawers using <details> & <summary> 🔨🔩🤓 #CodePenChallenge

来源：<https://codepen.io/jh3y/pen/mLaXRe>（作者 jh3y，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C132；档位：T3（按 GT 判定：点抽屉后抽屉拉出并保持，三个抽屉可任意组合，按难度模型 v2.1 为 T3）。
- 特色：等轴抽屉／平移露出侧壁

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
| 删除只有注释的脚本 | 没有任何作用 |
| 删除抽屉和面板的过渡，直接到达终态 | 准静态要求去掉过渡 |

- **静止状态：** 来源本身就是静态的，不需要另选。
- **保留的交互：** 悬停未打开的抽屉时面板略微前移；点击抽屉直接拉出，露出侧壁、底板和背板上的文字，再点收回。
- **外部资源：** 无。
- **窄屏：** 柜体约 250px 宽，窄屏放得下，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
