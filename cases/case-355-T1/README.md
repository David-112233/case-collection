# 3D CSS & SVG T-REX (mousefollower)

来源：<https://codepen.io/noahblon/pen/mRvOzq>（作者 noahblon，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C222；档位：T1（按 GT 判定：GT 去掉了逐层出现的动画和跟随鼠标转动，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：分层霸王龙头／截面深腔／指针转向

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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 删除逐层淡入的动画，直接显示全部切片 | 一次性动画去掉时长，直接到终态 |
| 删除跟随鼠标转动的脚本和两个外链脚本 | 连续跟随鼠标属于复杂交互，外链脚本也会使门禁 G4 不通过 |

- **静止状态：** 黑底上一个张着大嘴的霸王龙头，由二十层墨绿色切片前后叠成，每层都在下一层上投影，喉咙深处最暗。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 宽度不足约 450px 时两侧略被裁掉，与来源一样，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
