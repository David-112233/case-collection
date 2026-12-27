# Stereo radio cassette recorder WIP

来源：<https://codepen.io/MikUrrey/pen/gOxqzdE>（作者 MikUrrey，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C627；档位：T2（按 GT 判定：悬停只改变被指向的面板自身，按难度模型 v2.1 为 T2）。
- 特色：黑色立体声收录机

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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本 | 与作品和评分无关 |
| 删除仓盖打开的过渡，直接到位 | 准静态要求去掉过渡 |
| 删除顶部两行说明文字和外部链接 | 与作品无关 |
| 删除被注释掉的代码 | 没有任何作用 |
| 不足 1240px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 灰蓝底上一台黑色横式双卡座风格的立体声收录机：左右两只音箱，网布后面各有一大一小两只喇叭；中间面板密集排列着收音机刻度、调谐轮、音量和平衡推子、七段均衡器推子、三组小按键、电平指示灯；下面是透明磁带仓，里面一盘 C-90 磁带，仓盖有斜向反光和 AUTO REVERSE 字样；最底一排带蓝色图标的琴键式按键，播放键按下。
- **保留的交互：** 指针移到磁带仓上，仓盖和磁带向外倾斜打开；移到电平、自动启动或收音机面板上，里面的指示灯变亮；移到按键上，按键按下、图标发光。
- **外部资源：** 无。
- **窄屏：** 不足 1240px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
