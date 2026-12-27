# Spacecraft SCI-FI Door - Pure CSS

来源：<https://codepen.io/josetxu/pen/xxmyPJo>（作者 josetxu，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C235；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：科幻舱门／交错门缝／走廊纵深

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
| 删除进场时的开关门、灯光闪烁和星空旋转动画 | 准静态要求去掉动画 |
| 删除九宫格视角感应区、悬停和按住开门的规则，视角固定在左上格（上下、左右各转 10 度），两扇门固定在开到约六成的位置，中间的灯用来源开关门时的黄色 | 用户 2026-12-27：“不保留连续变化的动效……截取一帧比较有代表性的、或是比较复杂的画面固定下来” |

- **静止状态：** 固定在舱门开到约六成、视角偏斜的一帧：科幻走廊尽头，左右两扇带锯齿边的门向两侧退开约六成，露出门的厚度、星空和橙色行星边缘；右门上一盏黄灯，墙面是圆点金属板和蜂窝天花板，边角有长条灯。
- **保留的交互：** 无。
- **外部资源：** Google Fonts 的 Black Ops One 字体样式表。
- **窄屏：** 尺寸随窗口短边缩放，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
