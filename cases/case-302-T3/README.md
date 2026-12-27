# Metal Olympic Rings - Pure CSS

来源：<https://codepen.io/josetxu/pen/OJmZxzX>（作者 josetxu，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C133；档位：T3（按 GT 判定：点奖牌切换五个圆环的材质并保持，按难度模型 v2.1 为 T3）。
- 特色：厚金属五环／交错／材质切换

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
| 删除旋转、摆动和反光移动的动画，固定在摆动的一端 | 准静态要求去掉动画 |
| 删除 prefixfree 外链脚本 | 外链脚本会使门禁 G4 不通过，新浏览器不需要 |
| 删除圆牌的过渡，直接到达终态 | 准静态要求去掉过渡 |

- **静止状态：** 五个圆环停在来源摆动动画的一个端点（向一侧转 60 度）：近大远小、互相套叠，背后有模糊投影。
- **保留的交互：** 点金、银、铜三个圆牌，五个圆环直接换成对应金属材质，被选中的圆牌下沉并发光；悬停圆牌时变亮下沉。
- **外部资源：** 无。
- **窄屏：** 全部尺寸用 vmin，窄屏自动缩小，竖屏自带规则。
- **来源自带、未改：** 图形是奥运五环的造型，写需求时按“五个互相套住的圆环”描述，不点名标志。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
