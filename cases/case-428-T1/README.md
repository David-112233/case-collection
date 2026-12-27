# Vintage Analog TV

来源：<https://codepen.io/jkantner/pen/ErQNQW>（作者 jkantner，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C656；档位：T1（按 GT 判定：GT 去掉了动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：木壳老式电视雪花屏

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
| 每秒重画的雪花画布换成一张固定的噪点图 | 来源用脚本随机生成，每次都不同 |
| 删除换台功能和它播放的 5 张动图 | 动图是连续播放的，内容里还有知名卡通角色 |
| 旋钮的呼吸光停在动画起点 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 不足 540px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 浅灰粉底上一台木壳老式电视：深色木纹外壳，顶边有高光，屏幕四周是向内收的四块斜面，中间圆角鼓面屏满是黑白雪花，边缘变暗，有三处反光；下面金色小字 “Bush” 铭牌，再下面是带五条横槽的面板，两侧各有螺丝和一只写着 Channel、Volume 的旋钮，Channel 旋钮带一圈黄光，底部两只扁脚。
- **保留的交互：** 无。
- **外部资源：** assets.codepen.io 的一张木纹图片。
- **窄屏：** 不足 540px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
