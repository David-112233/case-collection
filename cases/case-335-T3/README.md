# 3D 2021 CSS Toggle (Tap! 👇)

来源：<https://codepen.io/jh3y/pen/PoGQgjE>（作者 jh3y，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C187；档位：T3（按 GT 判定：点击后方盒翻面并保持，按难度模型 v2.1 为 T3）。
- 特色：年份棱柱／转面光影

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
| 删除数字跳动和闪烁的动画 | 准静态要求去掉循环动画 |
| 删除翻面和变亮的过渡，点击后直接到位 | 准静态要求去掉过渡 |
| 删除翻面后侧面播放的外链 GIF | 本身是动图，且外链在云端打不开 |

- **静止状态：** 深色背景上一个几乎全黑的长方体，正面是微微发亮的 2020，盒子下方有暗影。
- **保留的交互：** 点击画面任意处，方盒直接翻到 2021 一面：数字带彩色光晕，侧面变亮，地面出现暖色光；再点一次翻回。
- **外部资源：** 无。
- **窄屏：** 全部尺寸用 vmin，窄屏自动缩小，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
