# NOTHING phone (1) white

来源：<https://codepen.io/ricardo21ferreira/pen/WNKqQvv>（作者 ricardo21ferreira，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C267；档位：T3（按 GT 判定：点击开关后开关和灯带一起改变并保持，按难度模型 v2.1 为 T3）。
- 特色：-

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
| 删除五组灯带轮流闪烁的循环动画；开关打开时五组灯带都停在各自最亮的一刻 | 准静态要求去掉循环动画 |
| 删除 jQuery 外链脚本和开关、缩放脚本，改用 CSS 实现，效果相同 | 外链脚本会使门禁 G4 不通过 |
| 删除开关的过渡 | 准静态要求去掉过渡 |
| 删除隐藏页头里的作者链接 | 与作品无关 |

- **静止状态：** 灰色径向渐变底上，白色透明后壳手机斜叠在黑色正面手机上：双摄像头、弧形灯带、中间的充电线圈细纹、排线和螺丝都看得见，下方是文字 “NOTHING phone (1) white” 和一个开关。
- **保留的交互：** 点开关，开关变黑、圆点移到右边，五组灯带同时亮起光晕并保持；再点一次恢复。
- **外部资源：** cdn.shopify.com 的两款点阵字体，云端打不开，显示为备用字体。
- **窄屏：** 来源在窗口小于 496×834 时等比缩小，GT 用 CSS 做同样的缩放。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
