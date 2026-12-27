# Only CSS: Rainbow Bridge

来源：<https://codepen.io/YusukeNakaya/pen/VVQYdQ>（作者 YusukeNakaya，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C197；档位：T3（按 GT 判定：GT 没有动画和脚本；点击 Wire frame 后线框保持显示，再点关闭，按难度模型 v2.1 为 T3）。
- 特色：白桥／透明体素水／线框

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
| 删除左右、上下两段自动运镜动画及对应的两个 Camera 按钮 | 准静态要求去掉循环动画；按钮只控制这两段动画 |
| 删除按指针所在的 5 个竖向区域旋转模型的悬停控制 | 只在运镜关闭时起作用；整个画面都是感应区，默认画面会随指针位置改变，无法作为固定参考 |
| 删除按钮和镜头的过渡 | 直接到终态 |
| 不足 560px 宽时模型等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 镜头固定在水平转 30°、俯仰 0°：白色方块拼成的桥绕过一格格半透明的蓝色水面，下面是深色底座和铭牌。
- **保留的交互：** Wire frame 按钮：悬停变亮；点击显示或隐藏体素网格线框。
- **外部资源：** 只有 Google Fonts 的 Lato 字体样式表。
- **窄屏：** 不足 560px 时模型等比缩小，按钮不变。
- **来源自带、未改：** 铭牌上写着桥名和作者名，写输入时是否保留由你决定。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
