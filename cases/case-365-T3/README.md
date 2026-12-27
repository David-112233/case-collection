# Cube ↔ Cone  ↔ Cylinder  ↔ Pyramid ⟲ a 3D CSS-only morphing solid

来源：<https://codepen.io/MackFitz/pen/MWdjWrd>（作者 MackFitz，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C243；档位：T3（按 GT 判定：点击图标后主体形状切换并保持，按难度模型 v2.1 为 T3）。
- 特色：棋盘格／圆锥立方体／形态切换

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
| 删除左上角播放按钮和它控制的旋转、滚动、明暗动画，停在起点姿态 | 准静态要求去掉循环动画 |
| 删除过渡 | 准静态要求去掉过渡 |
| 删除指针放在弧线上时主体在两种立体之间渐变的规则，也删除指针放在图标上时主体跟着变的规则 | 用户 2026-12-27：“不保留连续变化的动效……截取一帧比较有代表性的、或是比较复杂的画面固定下来” |

- **静止状态：** 黑底正中一个橙黄与暗红相间的棋盘格圆锥，明暗随侧面转动变化；四周一圈断开的金色弧线，上右下左分别是三棱锥、圆锥、圆柱、立方体图标。
- **保留的交互：** 点图标，中间的主体直接换成对应的立体并保持；指针放在图标上只让图标变亮。
- **外部资源：** 无。
- **窄屏：** 来源自带竖屏规则，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
