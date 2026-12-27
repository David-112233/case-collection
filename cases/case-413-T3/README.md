# Vintage Music Player

来源：<https://codepen.io/victory-lucky/pen/JjWGWQQ>（作者 victory-lucky，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C384；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：银灰手提收录机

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
| 删除音乐和按键声 | 用户 2026-12-22：“删去音频这一动效。这种动效很难评测” |
| 播放时喇叭不再不停胀缩，停在来源动画里胀到最大的一帧（放大到 1.05 倍） | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除按键的过渡，直接到位 | 准静态要求去掉过渡 |
| 页内脚本换成一小段，只保留播放和停止互相切换；上一首、下一首原来只弹一下，不留状态，不再处理 | 来源脚本主要用来放音乐 |

- **静止状态：** 白底上一台银灰色手提收录机：顶部横提手和两根立柱，刻度条带红色指针，一排深灰方块，左右两只网纹圆喇叭，中间磁带仓里有一盘磁带，下方四个小按键（红色停止、上一首、播放、下一首），机身有大片柔和投影。
- **保留的交互：** 点播放键，它按下去：阴影变浅，外面多一圈浅灰边，两只喇叭同时变大一点；点停止键，停止键按下、播放键弹起、喇叭恢复原大小。整体变化仍然不大。
- **外部资源：** 无。
- **窄屏：** 来源按窗口宽度自带四档大小，375px 宽时主体完整，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
