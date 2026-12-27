# Fishbowl - Save the fish

来源：<https://codepen.io/Pedro-Ondiviela/pen/ZEPOJjj>（作者 Pedro-Ondiviela，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C719；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：鱼缸和水龙头，点击加水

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
| 来源的水每 0.2 秒自动漏掉 1%，GT 改成水位不自动变化，从 30% 开始 | 属于连续变化，见用户 2026-12-27 的动效规则；30% 是来源漏水途中会经过的状态 |
| 小鱼游动和水面波纹写成动画第 3.6 秒的静态值，此时小鱼在水草左边 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除水漏光后小鱼死亡的状态 | 水位不会再低于 30%，这个状态到不了 |
| 删除水位、小鱼和出水的过渡和动画，点击后直接到位 | 准静态要求去掉过渡 |
| 不足 900px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 粉色底上一只透明圆鱼缸，缸里约三成水，水面是一圈椭圆，缸底有浅黄绿的沙地、三根高低不同的水草和一条沉在底部、带影子的橙色小鱼；缸身有白色边光和缸口椭圆；左边一根银灰色水管带弯头伸到缸口上方，水管上有菱形旋钮和 Click to refill 标注；水管向左投下长长的模糊影子，缸底右侧有一小滩水。
- **保留的交互：** 每点一次水龙头，水位升高 20%，从 30% 到 50%、70%，最高 90%；水位到一半后小鱼从缸底游起来。
- **外部资源：** 无。
- **窄屏：** 不足 900px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
