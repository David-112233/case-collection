# 3D ring carousel

来源：<https://codepen.io/Enrichr-Dev/pen/gbmZjKd>（作者 Enrichr-Dev，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C258；档位：T3（按 GT 判定：点击按钮后圆环转一格并保持，按难度模型 v2.1 为 T3）。
- 特色：环形卡片／侧卡透视／自动轮转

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
| 删除自动轮播 | 准静态要求去掉自动播放 |
| 删除转动的缓动，点击后直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 墨绿底上六张圆角卡片围成立体圆环，正面一张 “01”，左右两张侧着露出；卡片是绿色渐变加裁切的拼图块图形，下方两个圆形箭头按钮。
- **保留的交互：** 点右箭头，圆环直接转到下一张；点左箭头转回上一张，可以一直转圈。
- **外部资源：** Google Fonts 的字体样式表。
- **窄屏：** 内容居中，375px 时左右两张侧卡略被裁掉，与来源一样，不需要处理。
- **来源自带、未改：** 圆环靠在页面上方，箭头按钮颜色很暗，都是来源自己的效果。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
