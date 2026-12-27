# CSS 3D Print Shop 😁

来源：<https://codepen.io/jh3y/pen/JjEegBK>（作者 jh3y，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C160；档位：T2（按 GT 判定：只有 Print 按钮悬停时改变自身，按难度模型 v2.1 为 T2）。
- 特色：打印机机壳／嵌槽与托盘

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
| 删除按网址抓取图片、播放声音、送纸和出纸动画的脚本与样式 | 准静态要求去掉动画和声音，抓取外部地址也无法评测 |
| 表单外壳改为普通容器 | 避免点按钮后页面刷新 |
| 删除按钮过渡 | 准静态要求去掉过渡 |

- **静止状态：** 等轴打印机停在待机状态，前面有一叠纸、嵌槽和托盘，下方是网址输入框和 Print 按钮。
- **保留的交互：** 悬停 Print 按钮：紫色变深并上移一点；按下时更深并下移一点。
- **外部资源：** Google Fonts 的 Fredoka One 字体样式表；机盖上的小标志图（codepen 图床）。
- **窄屏：** 打印机用 vmin，窄屏自动缩小，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
