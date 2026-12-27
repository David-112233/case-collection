# 茶田剪纸山景

来源：<https://motion.rujilabs.com/patterns/paper/>（作者 None，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C264；档位：T1（按 GT 判定：GT 直接显示搭好的画面，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：剪纸茶田／层层投影／屋树夹层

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
| 删除逐层搭建的入场动画和触发它的脚本，直接显示完成画面 | 一次性动画去掉时长，直接到终态 |
| 删除云的漂移 | 准静态要求去掉循环动画 |
| 多个本地样式表内联到页面里，去掉没有随源码保存的字体文件 | 外链页面样式表会使门禁 G4 不通过 |

- **静止状态：** 一张旅行卡片，上半是剪纸风景：米色天空、橙色太阳、三层绿色山坡（中间两层带茶田条纹）、红顶小屋、三棵尖树和一朵云，每一层都在下一层上投出偏下的影子，整体带纸纹颗粒；下方是标题和一行说明。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 卡片宽度随窗口收缩，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
