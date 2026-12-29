# Retro game controller

来源：<https://css3dlab.edgarasneverdauskas.com/models/controller/>（作者 Edgaras Neverdauskas (Evirtual)，CSS 3D Lab 公开作品；页面注明代码片段为 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C725；档位：T3（按 GT 判定：点击按键后亮起并保持到焦点移走；悬停不同区域会带动整个手柄倾斜，按难度模型 v2.1 为 T3）。
- 特色：复古灰白手柄，十字键和四色按键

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
| 删除手柄上下浮动和影子缩放的循环动画，定格在循环起点（手柄不上移，影子为原大小、不变淡） | 不保留连续变化的动效 |
| 删除手柄倾斜、按键下陷、按键光圈的过渡 | 点击和悬停后的变化去掉过渡，直接到位 |
| 改写三处说明动画的源码注释 | 注释要和代码一致 |

- **静止状态：** 浅灰紫底中央一个灰白色手柄，两端圆、中间窄，略微俯视，下缘露出由浅到深的厚度，下方有柔和的椭圆影子；左侧浅灰圆盘上是黑色十字键，四个方向各有一个灰色小三角；中间两个斜放的深灰长条键，下面斜写 SELECT、START；右侧深灰紫圆盘上四个带高光的圆键：上蓝 X、左绿 Y、右红 A、下黄 B。
- **保留的交互：** 点四色圆键，该键外出现同色发光圆环；点方向键，箭头变白；点 SELECT 或 START，长条变浅；一直保持到点别处。按住时按键下陷。指针移到手柄的左、中、右和上、下六个区域，整个手柄向指针方向倾斜，移开恢复。
- **外部资源：** 无。样式里写了 Inter 字体但来源没有附带字体文件，电脑没装时用系统字体，字形和字宽会略有不同。
- **窄屏：** 全部尺寸随窗口短边等比缩放，不需要处理。
- **来源自带、未改：** 没有发现。手柄是常见的老式造型，没有品牌名和标志。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。GT 文件本身还没有在浏览器里打开核对过。
