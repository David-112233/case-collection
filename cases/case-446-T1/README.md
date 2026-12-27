# Single div CSS surreal landscape

来源：<https://codepen.io/lynnandtonic/pen/poVxNMy>（作者 lynnandtonic，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C711；档位：T1（按 GT 判定：GT 去掉了动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：超现实风景：星空拱门和放射线地面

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
| 地面颜色来回流动的动画写成第 2.5 秒的静态值，此时颜色最丰富 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除只有注释的脚本 | 没有任何作用 |
| 不足 560px 宽时等比缩小拱门和云 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 超现实风景：上方蓝到浅青的天空，右上一轮白色月亮；地平线上悬着一扇黑色拱门，门里是带星点的夜空，门下有一道扁扁的影子；左右各一朵粉色云，云下地面有淡影；下半部地面是从地平线中心放射出来的黑色线条，底色从淡黄、绿到青，中间一团品红。整幅画只用一个元素的多层渐变画成。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 不足 560px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
