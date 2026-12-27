# 3D CSS Grid Exploding Stack

来源：<https://codepen.io/alexa-barcena/pen/raVbpLV>（作者 alexa-barcena，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C121；档位：T3（按 GT 判定：点“…”按钮打开菜单并保持，悬停还会影响相邻层的阴影，按难度模型 v2.1 为 T3）。
- 特色：数据卡爆炸图／部件拆层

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
| 来源默认是合起来的卡片，GT 固定为“explode”展开后的样子 | 空间、遮挡和阴影都在展开状态里，参照用户对 C051、C055 的取舍 |
| 删除右上角 Tweakpane 参数面板和它的外链脚本 | 调参工具，不属于作品；外链脚本会使门禁 G4 不通过 |
| 外链 normalize.css 改为内联 | 外链样式会使门禁 G4 不通过 |
| 删除左上角作者头像链接 | 作者推广入口，与作品无关 |
| 删除全部过渡，悬停和菜单直接到达终态 | 准静态要求去掉过渡 |
| 不足 640px 宽时整组等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 固定在“爆炸图”展开状态：卡片底板、表格、数据清单三层沿斜向拉开，露出带斜线的底面和各层投影。
- **保留的交互：** 悬停某一层时该层直接前移、下方投影变化；点“…”按钮直接打开或关闭菜单。
- **外部资源：** 无。
- **窄屏：** 不足 640px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
