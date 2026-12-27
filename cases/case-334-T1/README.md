# 3D CSS Grid Inverse UV Projection 🤙

来源：<https://codepen.io/jh3y/pen/JoYmpKp>（作者 jh3y，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C186；档位：T1（按 GT 判定：GT 固定在一个指针位置，没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：立方柱阵／升起露网格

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
| 把柱子随鼠标远近升降的脚本去掉，固定为指针停在正中时的高度和颜色 | 连续跟随鼠标属于复杂交互；这一刻最能体现高低和遮挡 |
| 删除右上角调参面板、外链脚本、“hover this” 提示和作者链接 | 外链脚本会使门禁 G4 不通过，其余与画面无关 |
| 固定为浅色主题 | 来源跟随系统深浅色，画面会因电脑而变 |
| 删除显示网格的调试样式 | 只供面板开关使用 |
| 不足 450px 宽时等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 64 根方柱排成一块斜放的厚板，中间一圈柱子由外向内逐级压低，颜色从灰紫变成亮紫。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 不足 450px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
