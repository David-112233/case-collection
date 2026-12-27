# Drum Machine (React, ToneJS)

来源：<https://codepen.io/bbx/pen/zLybde>（作者 bbx，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C405；档位：T2（按 GT 判定：悬停只改变被指向的按键自身，按难度模型 v2.1 为 T2）。
- 特色：BBX 合成器面板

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
| 把 React 渲染好的结构直接写进页面，删除 React、Tone.js 和页内脚本 | 外链页面脚本和样式表会使门禁 G4 不通过 |
| 不再发声，不再能录音、上传、下载和切换菜单 | 声音和乐曲编辑不能分成清晰的静止状态 |
| 电平表里的空画布换成同样大小的黑色块 | 画布内容由脚本绘制，静止时就是全黑 |
| 图标字体的样式表改成只声明用到的 6 个图标 | 外链页面脚本和样式表会使门禁 G4 不通过 |
| 删除一张已经打不开的背景图，写成来源脚本换上的渐变背景 | 来源的图片地址返回 403 |
| 删除开机画面的动画样式 | 用不到 |
| 来源在 1024px 和 800px 以下的改版会裁掉内容，改为不足 1180px 时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 紫色到蓝绿的渐变底上一台深灰拉丝金属合成器：左上是 BBX 标志，蓝色液晶屏上三行三列共九个菜单，第一项按下，右边一只带蓝点的大旋钮、小按键、播放和录音键、一条竖直电平表；中间一行分三个带边框标题的区域和三只小旋钮；下面一排黑白琴键。
- **保留的交互：** 指针移到琴键上，琴键变橙色；移到小按键上，图标或文字变橙色。
- **外部资源：** Google Fonts 的 Audiowide、Sarpanch 字体样式表，use.fontawesome.com 的图标字体文件。
- **窄屏：** 不足 1180px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
