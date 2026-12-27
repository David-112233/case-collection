# Pure CSS 3D Air Ship

来源：<https://codepen.io/YukiyaSassa/pen/vYewpy>（作者 Yukiya Sassa (YukiyaSassa)，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C278；档位：T1（按 GT 判定：视角固定，没有脚本和交互，按难度模型 v2.1 为 T1）。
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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除左上角的视角面板（左右 9 档、上下 9 档）和对应的 100 多条规则，视角固定在左右第 3 档、上下第 3 档 | 用户 2026-12-27：“不保留连续变化的动效……截取一帧比较有代表性的、或是比较复杂的画面固定下来” |
| 删除螺旋桨旋转的开关和动画 | 准静态要求去掉循环动画 |
| 删除视角和星空的过渡 | 准静态要求去掉过渡 |
| 删除只给面板用的 Google Fonts 字体和一段空脚本 | 不再需要 |

- **静止状态：** 深夜星空里一艘飞艇斜向左下：白色和三种蓝绿相间的竖条气囊由许多平面拼成，首尾是红色尖头，尾部有红色三叶螺旋桨，下方六根细绳吊着木色船形吊篮。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 375px 宽时飞艇两端超出窗口，与来源相同。
- **来源自带、未改：** 窄屏时飞艇两端超出窗口。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
