# MC Escher Cube 23150 with CSS only

> **2026-12-22 起按案例构建流程重做（DEC-054）。** 沿用现有 `ground_truth.html`，2026-12-22 按用户决定加了视口放不下时整块等比缩小（见下面“GT 核对（2026-12-22）”）。旧流程的 `input.json`、`input_problem.md` 和规则草稿已按用户要求删除（git 历史里可查），**不要参照它们写新版**。第一步 [input_full.json](input_full.json) 已通过（2026-12-22），第二步规则已通过（模块上限 1 / 9 由用户定），第三步最终 [input.json](input.json) 与删句对照 [input_condense.md](input_condense.md) 已通过，第四步一致性检查已按用户确认修改，等用户冻结；下文“GT 核对（2026-12-22）”之前的各节是 2026-11-24 入库时的记录。

来源：<https://codepen.io/HunorMarton/pen/BazeOpE>（作者 HunorMarton，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C033；档位：T1（**暂定**，依据入库时的来源源码；`ground_truth.html` 完成后按 GT 的驱动方式重新判定，必要时用 `registry.py retier` 改名）。
- 特色：埃舍尔方块、桥面穿插

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做，每步做完停下等用户。

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 以 `source.html` 为基础，只做删除，立方体图案的结构、选择器、变换和颜色数值都不动。完整差异见 [review_20261124/source_to_gt.diff](review_20261124/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`stopExecutionOnTimeout` 脚本、`<body translate="no">` 的属性、`//# sourceURL=pen.js` | 与作品和评分无关 |
| 删除 `.container` 上的 `zoom-out` 动画（四行 `animation-*`）及其 `@keyframes` | 准静态要求去掉自动播放的动画。它是载入时整幅图案从 2 倍缩到 1 倍的一次性 3 秒入场动画 |
| 删除右下角的 YouTube 徽标链接 `#youtube` 和悬停时弹出的 `#youtube-card` 文案卡片，以及它们的全部样式（含 0.5s 的悬停放大过渡） | 作者为自己的教程视频做的推广入口，链接到站外视频，与作品画面和评分无关。**这是本案唯一的悬停交互，删除后档位从 T2 变为 T1，见下面的档位复核，待用户确认** |

- **静止状态：** 入场动画固定在终态 `scale(1)`。终态与 `.container` 的基础样式（无变换）相同，删掉动画后不需要另写数值；起始的 2 倍放大只是入场过程的一端，图案被裁掉大半，不代表作品。
- **保留：** 作者在脚本面板里的注释（只有注释，没有代码），不影响渲染。
- **外部资源：** GT 不加载任何外部资源。

## 档位复核

GT 无任何动态：入场动画已去掉，唯一的悬停交互（YouTube 推广徽标放大并弹出卡片）随徽标一起删除。按难度模型 v2.1 由暂定 **T2 改为 T1**，已用 `registry.py retier` 改名并同步 classification.json。若用户决定保留徽标，应改回 T2。

## GT 自检

见 [review_20261124/static_check.md](review_20261124/static_check.md)。经 raw.githack.com 在云端浏览器打开 GT，在 1280×800、1280×992、500×800 截图并放大核对，截图未入库；本地可运行 `review_20261124/shot_gt.py` 重新得到截图和测量。

## GT 核对（2026-12-22）

按 case-construction 准备步重新核对：无外部资源、无动画和交互、无滚动条；在评测视口 1280×900 里图案完整居中；格子拼接无可见缝。原来视口更小时四边被裁掉（来源的固定尺寸），用户同意改成整块等比缩小（“可以，按照以上建议改GT”）：

| 改动 | 原因 |
|---|---|
| `.frame` 加 `transform: scale()`，缩放比取 (视口宽 − 104px)/1176px 与 (视口高 − 36px)/864px 中较小的一个，最大为 1 | 视口放不下时整块等比缩小、保持居中，不再裁掉；1280×900 及更大的视口不变 |
| `.frame` 加 `overflow: hidden`、`flex-shrink: 0` | transform 后同色边框不再盖住伸出的格子，改用 overflow 裁切；防止弹性布局把它压窄 |

记录与各视口结果见 [review_20261222/static_check.md](review_20261222/static_check.md)。

## 第一步：input_full.json（2026-12-22）

[input_full.json](input_full.json) 按“页面整体 → 图案区整体 → 组内各格”写：每格是一个房间墙角（左黑墙、右浅驼墙、暗红或条纹地面），花样按 4 排 × 6 格重复，组内 24 格逐一写到。取舍留给用户在审核和第三步决定。
GT 改成整块等比缩小后，1.4 同步改为“视口放得下时保持原大，放不下时整块等比缩小、完整显示”。

## 第二步：规则草稿（2026-12-22）

[rules_drafts/manual_v1/eval_rules.json](rules_drafts/manual_v1/eval_rules.json)：13 条 Requirement、75 条条件，每个能独立失败的事实一条，并列对象（几个格子、几个视口、三处窗洞）只合并同一事实。合并清单、没有合并的和较难判定的见 [review.md](rules_drafts/manual_v1/review.md)。模块按 input_full 1.2 分“页面整体与背景”“图案区”两个，上限由用户定为 1 / 9（“按 1 / 9 定”）。

## 第三步：最终 input.json（2026-12-22）

[input.json](input.json) 由 input_full 精简改写成 11 段自然段（用户 2026-12-22 要求补回三处推断较弱的句子：“三处都补”），删掉的句子、由哪句推出和对应条件见 [input_condense.md](input_condense.md)。规则没有改动（删句不删规则）。

## 第四步：三方一致性检查（2026-12-22）

用户确认方案（“按方案修改”）后改了 4 处：input 与 input_full 的“所有面平涂”加上“除了条纹”；SR-01.C10 去掉像素数；SR-02.C2 只在 1280×900 原大时判；规则来源全部改为最终 input 的段落。详见 [review.md](rules_drafts/manual_v1/review.md)。阶段 consistency_review，冻结由用户做。

