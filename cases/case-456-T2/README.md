# Peeling sticky notes

来源：<https://css3dlab.edgarasneverdauskas.com/models/stickynotes/>（作者 Edgaras Neverdauskas (Evirtual)，CSS 3D Lab 公开作品；页面注明代码片段为 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C724；档位：T2（按 GT 判定：没有点击状态；悬停或聚焦只改变那一张便签自身，按难度模型 v2.1 为 T2）。
- 特色：斜看的软木板和六张便签，便签下沿翘起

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
| 删除便签翘起、阴影展开、高光出现的全部过渡和延迟 | 悬停变化保留，去掉过渡 |
| 改写一处说明先后顺序的源码注释 | 注释要和代码一致 |
| 内嵌 Inter 粗体（SIL OFL 1.1，只含六张便签正文用到的字），字体名、字号和字距都不变 | 来源指定了 Inter 但没有附带。电脑没装时换成较宽的系统字体，“Water the plants” 的 “plants” 会被裁掉。用户 2026-12-30：“都按建议做” |

- **静止状态：** 浅灰紫底中央一块斜看的软木板，棕色木框，软木面上有细密的深浅圆点；板上两行三列六张便签，各自略微歪斜：黄色 TODO（Buy oat milk）、粉色 MON（Call Mia at 6:30）、薄荷绿 WORK（Ship v2 Friday）、浅蓝 HOME（Water the plants）、橙色 TUE（Dentist at 9am）、淡紫 IDEA（Peel me, gently）；每张上沿是小号等宽字标题，下面是粗体正文，底边颜色略深，后面有淡影。
- **保留的交互：** 悬停或用键盘聚焦某张便签，它的下沿直接向外卷起，露出高光，下方出现更深的阴影；文字和上半张不动，其余五张不变。键盘聚焦时另有紫色描边。
- **外部资源：** 无。便签正文的 Inter 已内嵌；小标题指定的 JetBrains Mono 没有附带，电脑没装时用系统等宽字体，字形会略有不同，不影响显示完整。
- **窄屏：** 全部尺寸随窗口短边等比缩放，不需要处理。
- **来源自带、未改：** 木框正面与顶边、右边的深色厚度之间有一条很细的浅色缝，在浅底上看得出来。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。2026-12-30 已渲染核对：通过，便签文字已显示完整。
