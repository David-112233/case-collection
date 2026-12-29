# Pull lever switch

来源：<https://css3dlab.edgarasneverdauskas.com/models/lever/>（作者 Edgaras Neverdauskas (Evirtual)，CSS 3D Lab 公开作品；页面注明代码片段为 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C721；档位：T3（按 GT 判定：点击后进入会保持的开启状态，拉杆角度和指示灯都变，再点恢复，按难度模型 v2.1 为 T3）。
- 特色：墙面拉杆开关，粉色球头和指示灯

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
| 删除拉杆、粉色球头的 0.55 秒摆动过渡 | 点击后的变化去掉过渡，直接到位 |
| 删除指示灯和光晕的 0.3 秒淡入及 0.38 秒延迟 | 同上 |
| 改写三处说明过渡的源码注释 | 注释要和代码一致 |

- **静止状态：** 浅灰紫底中央立着一块深蓝灰色的金属面板，从右上方斜看，露出顶边和右侧的厚度；四角各有一颗浅色螺丝；左侧一道竖直黑槽，槽中段有两片半圆形耳板夹着轴，一根银色方杆从轴向左上方伸出，顶端是带高光的粉色圆球；右侧上方写 OFF，下方写 ON，ON 下面是一盏熄灭的暗褐色圆灯。
- **保留的交互：** 点面板任意位置，拉杆直接落到左下方，圆球停在面板左下角外侧，圆灯变成亮橙色，周围有一圈光晕；再点恢复。键盘聚焦后按空格效果相同，并在面板外出现一圈描边。
- **外部资源：** 无。样式里写了 Inter 字体但来源没有附带字体文件，电脑没装时用系统字体，字形和字宽会略有不同。
- **窄屏：** 全部尺寸随窗口短边等比缩放，不需要处理。
- **来源自带、未改：** 没有发现。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。GT 文件本身还没有在浏览器里打开核对过。
