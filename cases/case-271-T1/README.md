# Opening 3D Cardboard Box Animation made with Pure CSS.

来源：<https://codepen.io/eminqasimov/pen/QoJOKY>（作者 eminqasimov，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C075；档位：T1（按 GT 判定：GT 去掉了开箱动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：闭合纸箱、顶盖接缝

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
| 删除纸箱落下、弹跳、开盖共 6 段动画，箱盖角度直接写终态 | 一次性动画去掉时长，直接到终态 |
| 删除点击页面重播动画的脚本 | 没有动画可重播 |
| 删除正面左下角“易碎”贴图（i.imgur.com 外链图片），保留纸箱底色 | 云端访问不到这张图，无法核实它的样子 |
| 不足 420px 宽时纸箱等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 停在来源动画结束后的状态：纸箱落地，四片箱盖完全翻开。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 不足 420px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
