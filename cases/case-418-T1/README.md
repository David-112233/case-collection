# [CSS Grid] Swiss-style Typography Poster 02

来源：<https://codepen.io/xdesro/pen/XLNgbw>（作者 xdesro，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C374；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：斜排瑞士风格海报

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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 删除只有注释的脚本 | 没有任何作用 |
| 字体由 rsms.me 的 Inter 样式表换成 Google Fonts 的同名字体 | rsms.me 不一定能打开，打不开时会变成系统字体 |

- **静止状态：** 近黑底上一张竖版瑞士风格海报：天蓝底，斜 45 度排着一列绿色方块和一列更大的蓝紫方块，方块之间留细缝，两列重叠处正片叠底变成墨绿黑色；左下角斜排小写黑体标题、三位作曲家名字和两栏极小的节目信息，部分图形被海报边裁掉。
- **保留的交互：** 无。
- **外部资源：** Google Fonts 的 Inter 字体样式表。
- **窄屏：** 尺寸随窗口短边变化，375px 宽时完整。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
