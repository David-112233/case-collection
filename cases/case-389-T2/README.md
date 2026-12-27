# Foldable phone

来源：<https://css3dlab.edgarasneverdauskas.com/models/foldphone/>（作者 Edgaras Neverdauskas (Evirtual)，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C277；档位：T2（按 GT 判定：悬停只改变物体自身，按难度模型 v2.1 为 T2）。
- 特色：折叠手机／展开屏幕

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
| 删除展开、转向和亮屏的过渡与延迟，直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 浅灰紫底上一部竖着的折叠手机，折起后略微侧转：外屏深紫蓝，显示 “10:08” 和青粉两色圆环，左侧看得见两片机身的厚度和折轴。
- **保留的交互：** 指针移到手机上，直接展开成方形内屏，左半是时间和一张卡片，右半是九个彩色图标，中间有折痕；移开后直接合上。点一下会一直开着，点别处恢复。
- **外部资源：** 无。
- **窄屏：** 尺寸随窗口短边缩放，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
