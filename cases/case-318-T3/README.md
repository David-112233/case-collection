# Pure CSS Hidden Content Inside an Sci-Fi Opening Gate

来源：<https://codepen.io/Avoloch/pen/jENJZGy>（作者 Avoloch，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C157；档位：T3（按 GT 判定：点按钮打开金属门并保持，再点关上，按难度模型 v2.1 为 T3）。
- 特色：互补斜边滑门／内文揭露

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
| 删除指示灯闪烁和电量格的循环动画，写成第 3 秒的静态值 | 准静态要求去掉循环动画 |
| 删除开门的过渡，点击后直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 两扇金属门闭合，指示灯亮起，电量格从下往上由亮到暗。
- **保留的交互：** 点左侧红色开关，上下两扇门直接滑开，露出门后的文字；再点一次直接合上。
- **外部资源：** 无。
- **窄屏：** 全部尺寸用视口单位，窄屏随窗口变化，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
