# 3D waterfall chart from JSON

来源：<https://css3dlab.edgarasneverdauskas.com/models/waterfall/>（作者 Edgaras Neverdauskas (Evirtual)，CSS 3D Lab 公开作品；页面注明代码片段为 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C723；档位：T3（按 GT 判定：点击月份按钮会改变并保持整张图、刻度和说明文字，按难度模型 v2.1 为 T3）。
- 特色：半透明立体瀑布图，按月切换数据

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 来源副本，不改。代码逐段抄自来源页面公开的代码框，外面只加了居中和底色的最小外壳 |
| `source.html` | 来源预览，与上一个文件相同 |
| `source_original.html` | 修改前的来源副本，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261229/` | GT 与来源的差异、画面和检查记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-29，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261229/source_to_gt.diff](review_20261229/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除柱体升降、连接虚线、提示框移动和淡入、柱面变色的全部过渡 | 点击和悬停后的变化去掉过渡，直接到位 |
| 脚本删除“提示框首次出现时临时关掉过渡”的两段（`wasOn` 相关 6 行） | 过渡已删，这两段不再有作用 |
| 改写或删除四处说明过渡的源码注释 | 注释要和代码一致 |

- **静止状态：** 深蓝黑底。上方是斜看的立体瀑布图：紫色网格地面，后方三条灰色刻度线，右端标 0、110、220；七个半透明发光柱体依次是 Start（紫，落地）、Sales（青，悬空）、Refunds、Salaries、Ads（粉，逐级下降）、Grants（青）、End（紫，落地），相邻柱体之间有短虚线相连，下方是斜排的名称；图下方写 $120k to $131k · +9%，再下面是 Aug、Sep 两个圆角按钮，Aug 为紫到粉渐变的选中样式。
- **保留的交互：** 点 Sep，柱体高低直接变成九月数据，刻度变 0、120、240，文字变 $131k to $105k · −20%，选中样式移到 Sep；点 Aug 恢复。悬停或聚焦任一柱体，该柱体变实，上方出现提示框（如 Sales · +$85k, to $205k），移开后 0.15 秒消失（来源为避免在柱体之间移动时闪烁而设，不是动画，保留）。
- **外部资源：** 无。样式里写了 Inter 字体但来源没有附带字体文件，电脑没装时用系统字体，字形和字宽会略有不同。
- **窄屏：** 全部尺寸随窗口短边等比缩放，不需要处理。
- **来源自带、未改：** 没有发现。背景按作者全屏页的深色 `#0b0d19` 设，因为刻度线和虚线在浅底上看不清。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。2026-12-30 已渲染核对：通过，与来源逐像素相同。
