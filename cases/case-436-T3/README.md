# Pure CSS Radial Chart

来源：<https://codepen.io/tadaima/pen/QGbBZp>（作者 tadaima，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C588；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：双圆环进度图与切换按钮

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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本 | 与作品和评分无关 |
| 删除圆环、气泡和按钮的过渡，直接到位 | 准静态要求去掉过渡 |
| 删除底部的作者工作室标志、链接和它的动画 | 与作品无关 |

- **静止状态：** 粉红到橙红的渐变底上一大一小两个白色圆环进度图，进度 85：亮段带柔和白光，剩下一段是半透明淡色，弧线末端挂着一个写着 85 的白色圆气泡，环中心是圆角方块图标，环下方有一条椭圆影子；下面三个连在一起的描边按钮 85/100、65/100、15/100，第一个选中发光；背景散布细线三角、圆圈和斜线。
- **保留的交互：** 点三个按钮之一，两个圆环的亮段同时变成对应长度，圆气泡移到弧线末端并换成对应数字，选中的按钮描边变亮。
- **外部资源：** 无。
- **窄屏：** 来源自带响应式，375px 宽时完整，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
