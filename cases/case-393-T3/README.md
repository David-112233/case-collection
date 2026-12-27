# Orbit / Explode

来源：<https://orchimada.github.io/assets/diagrams/examples/orbit-explode.html>（作者 orchimada，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C281；档位：T3（按 GT 判定：勾选后电路板打开并保持，按难度模型 v2.1 为 T3）。
- 特色：-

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
| 删除 “Open” 滑杆、拖动旋转和提示文字，固定在完全拉开的一帧 | 用户 2026-12-27：“不保留连续变化的动效……截取一帧比较有代表性的、或是比较复杂的画面固定下来” |
| 删除电路板打开时的缓动，直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 米白方格纸上的技术图页：上方是编号行、大标题 “Orbiting exploded view.” 和说明，下面图框里外壳、电路板、电池三层长方体完全拉开，外壳是虚线透明框，电路板半透明绿色，电池橙黄色，右侧引线标出名称。
- **保留的交互：** 勾选 “Open board”，电路板上方直接升起红色处理器和蓝色接口两个小方块，并多出两条标注；取消后收回。
- **外部资源：** Google Fonts 的 Inter 和 JetBrains Mono 字体样式表。
- **窄屏：** 375px 宽时主体仍然完整，不需要处理。
- **来源自带、未改：** 说明文字里仍提到 “Open” 滑杆，按来源原文保留。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
