# Campfire

来源：<https://css3dlab.edgarasneverdauskas.com/models/campfire/>（作者 None，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C275；档位：T1（按 GT 判定：GT 去掉了循环动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：交叠木柴／交叉火焰／石圈落地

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
| 删除整堆火旋转、火苗、火星、炭光和木头余烬的循环动画，写成第 2.5 秒的静态值 | 准静态要求去掉循环动画 |
| 隐藏横向滚动条 | 固定在旋转中途后，窄窗口右侧会多出一点看不见的宽度 |

- **静止状态：** 浅灰紫底上一堆营火：八根带年轮和树皮纹的木头搭成锥形，橙红火苗从中间升起，火星飘在上方，底部有焦黑地面和炭火光，外面一圈大小不同的灰色石头。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 尺寸随窗口短边缩放，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
