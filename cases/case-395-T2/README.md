# Penrose Granite Triangle Illusion - CSS

来源：<https://codepen.io/josetxu/pen/RwOrooX>（作者 josetxu，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C284；档位：T2（按 GT 判定：悬停只改变物体自身，按难度模型 v2.1 为 T2）。
- 特色：石质不可能三角／错位拼接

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
| 删除进场时来回转动和明暗变化的动画，直接显示结束后的样子 | 准静态要求去掉动画 |
| 删除转动和变色的过渡，直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 墨绿色渐变底上，三段带石材颗粒的浅绿方柱拼成一个看上去首尾相接的不可能三角形，三个朝向的面明暗不同，左下有淡影。
- **保留的交互：** 指针移到图形上，直接转到另一个角度，看出三段其实前后错开、并不相连；移开后恢复。
- **外部资源：** 无。
- **窄屏：** 尺寸随窗口短边缩放，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
