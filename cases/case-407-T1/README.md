# Old PC css

来源：<https://codepen.io/DalonsoAG/pen/oGzQyo>（作者 DalonsoAG，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C323；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：老式 IBM 台式机与绿色荧光屏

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
| 删除屏幕文字里的作者邮箱 | 个人联系方式，与作品无关 |
| 删除屏幕上 “C:>” 后面的输入框 | 页面打开时光标会一直闪，属于连续变化；去掉后画面其余部分不变 |
| 删除页内注释 | 与作品无关 |
| 删除外链样式表和脚本 | 外链页面脚本和样式表会使门禁 G4 不通过 |
| 不足 900px 宽时整机等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 纯黑底上一台灰色老式 IBM 台式机：上方显示器有斜切边框、内凹的弧面屏幕，屏上绿色荧光字和一行由字符拼成的大字 “WELCOME”，带发光和扫描线；下方主机有散热条、圆形电源键、两个软驱和 “IBM” 字样。
- **保留的交互：** 无。
- **外部资源：** Google Fonts 的 VT323 字体样式表。
- **窄屏：** 不足 900px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
