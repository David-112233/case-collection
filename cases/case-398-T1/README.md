# case-398-T1

来源：<https://codepen.io/nazarboyko/pen/XJpwmZa>（作者 Nazar Boyko，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C287；档位：T1（按 GT 判定：GT 去掉了循环动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：汤锅／热气／锅沿内壁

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
| 删除食材掉入、汤色变深、气泡和热气的全部动画，直接显示煮好的样子（来源的静止值就是最终画面） | 准静态要求去掉动画 |
| 删除右上角 “Cook it again” 重播按钮 | 去掉动画后没有作用 |

- **静止状态：** 深褐黑背景里一盏暖灯照着的黑色珐琅汤锅：黄铜色锅沿和两侧把手，锅内深红色罗宋汤，浮着土豆块、甜菜条、卷心菜、一勺白色酸奶油和细碎莳萝，左上有高光，上方几缕热气，下方一圈暖光和小字 “CAT. 006 - THE POT”。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 375px 宽时主体仍然完整，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
