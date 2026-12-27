# CSS Gamejam jar

来源：<https://codepen.io/creme/pen/bXNoQv>（作者 creme，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C083；档位：T2（按 GT 判定：GT 没有动画和脚本；标题悬停时只改自身，按难度模型 v2.1 为 T2）。
- 特色：透明游戏罐、液面与手柄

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
| 删除入场、液面晃动、手柄漂浮、气泡共 5 段动画，把第 2 秒的状态写成静态值 | 准静态要求去掉动画 |
| 删除右下角作者的推广标志 | 与作品无关 |
| 删除标题悬停的过渡 | 直接到终态 |

- **静止状态：** 固定在来源动画第 2 秒：标题和罐子已入场，液面接近水平，手柄悬在果酱中间。
- **保留的交互：** 两行标题悬停时轻微旋转放大；标题是外部链接。
- **外部资源：** 只有 Google Fonts 的字体样式表（Luckiest Guy、Raleway）。
- **窄屏：** 全部尺寸用 vmin，窄屏自动缩小，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
