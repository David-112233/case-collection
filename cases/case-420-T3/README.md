# JS808

来源：<https://codepen.io/mecarter/pen/KKevor>（作者 mecarter，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C406；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：JS808 鼓机面板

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
| 外部的 jQuery、Underscore、Backbone 换成一小段页内脚本，保留选列、步进键、开关、开始停止和旋钮 | 外链页面脚本和样式表会使门禁 G4 不通过 |
| 不再发声，点开始后不再走拍 | 用户 2026-12-22：“删去音频这一动效。这种动效很难评测” |
| 去掉正文里重复的一套文档外壳 | 来源把整页 HTML 又贴进了正文 |
| 不足 1180px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 深棕底上一台老式鼓机面板：深灰机身，左上一只白色大旋钮，右边十一列音色，每列有竖线分隔、橙色和白色小旋钮、拨动开关和米黄色标签；下面橙色字 “Rhythm Composer JS808” 压在横线上；最底一排十六个步进键，红、橙、黄、白各四个，每个中间有黑点，左边是开始停止键。
- **保留的交互：** 点任意一列，这一列底色变亮，表示选中；选中后点步进键，黑点变成发光的粉红色，再点恢复，每个鼓各记各的；点拨动开关，开关上下切换；点开始停止键，它变成白底黄框并发光；拨旋钮，旋钮转到相应角度。
- **外部资源：** Google Fonts 的 Hammersmith One 字体样式表。
- **窄屏：** 不足 1180px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
