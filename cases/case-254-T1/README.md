# CSS Lighthouse Scene

> **2026-12-22 起按案例构建流程重做（DEC-054）。** 沿用现有 `ground_truth.html`（本次核对未改动；窄屏遮挡用户定为保留现状，另两处视口相关的现象待用户看，见下面“GT 核对（2026-12-22）”）。旧流程的 `input.json`、`input_problem.md` 和规则草稿（`versions/pre-dec054/`）已删除（git 历史里可查），**不要参照它们写新版**；入库时的核对记录 `review_20261124/` 也已按用户要求删除（用户原话：旧记录可以删掉）。第一步 [input_full.json](input_full.json) 用户已通过（用户原话：可以，开始第二步）；第二步规则草稿见 [rules_drafts/manual_v1/](rules_drafts/manual_v1/review.md)，模块上限用户已定，等用户审核规则。下文“GT 核对（2026-12-22）”之前的各节是 2026-11-24 入库时的记录，其中提到的 input 与 input_problem.md 已过时。

来源：<https://codepen.io/agathaco/pen/JaGQPr>（作者 agathaco，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C048；档位：T1（入库时按来源源码暂定为 T2，GT 完成后复核改为 T1，见下文“档位复核”）。
- 特色：夜景灯塔、光束与远山

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做，每步做完停下等用户。

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 由 `source.html` 复制后只做以下改动，场景结构、颜色、尺寸、位置都不动（完整差异原在 `review_20261124/source_to_gt.diff`，已删除，git 历史可查）：

| 改动 | 原因 |
|---|---|
| 删除 `apple-touch-icon`、`apple-mobile-web-app-title`、`icon`、`mask-icon` 四个 CodePen 图标与元信息，删除 `<link rel="canonical">`、`stopExecutionOnTimeout` 脚本和 `//# sourceURL=pen.js`，`<body translate="no">` 改为 `<body>` | CodePen 页面样板，与评分无关（用户同意删除）。脚本块里作者的教程链接注释保留 |
| 删除星星的 `twinkle`（闪烁）、水波纹的 `wave`（左右晃动）两组循环动画，以及 90 条只供它们错开节奏的 `animation-delay` | 持续循环动画。删除后停在关键帧的起止状态，即样式本身的状态：星星完全不透明，波纹在原位 |
| 删除光束的 `lightRotate`（20 秒来回扫动）和灯笼光晕的 `lightGlow`（20 秒明灭） | 持续循环动画。删除后停在样式本身的状态，也就是这两个动画在每个 20 秒周期开头（0%）的状态：光束容器 `rotateY(0)`，光束向右斜伸、远端渐隐；光晕 `.glow` 透明不可见（灯笼本身的常亮光晕来自 `.middle::before`，不受影响） |
| 删除帆船的 `boat`（100 秒从右向左驶过）和船影的 `boatShadow`，改为固定的 `transform`：帆船 `translateX(47.5vw) scale(0.8)`，船影 `skewX(-37deg) translateX(-29px)` | 持续循环动画。帆船在动画开头位于画面右侧之外（`120vw`），若只删动画，帆船会停在画面最左端、按原尺寸显示，这是来源里从未出现的样子；所以按来源关键帧线性插值，取第 40 秒的值：帆船驶到画面中部的海面（47.5vw），船影随之倾斜。第 40 秒恰好是光束、光晕的第三个周期开头，与上一条的状态属于同一时刻 |
| 删除不再使用的六组 `@keyframes` | 动画已删除 |

- **静止状态：** 选来源第 40 秒这一时刻：光束处于周期开头的位置，向右斜伸，覆盖月亮附近的天空；灯笼常亮；帆船在海面中部；星星和波纹为样式本身的状态。理由：这一时刻所有主要元素（灯塔、光束、远山、月亮、帆船、星星、波纹）都在画面内，光束、光晕两个动画在这一刻恰好回到样式本身的值，改动最少；帆船只能另取一个在画面内的时刻。
- **作品价值提醒：** 来源的看点之一是灯塔光束来回扫动、帆船驶过的持续动画，GT 去掉后只剩静态夜景（灯塔、光束、远山交叠、海面、月亮、帆船的前后层次）。按“能做的照做”处理，是否仍收录请用户定，见 [input_problem.md](input_problem.md)。
- **交互：** 来源没有任何交互，GT 也没有。
- **档位复核：** GT 无任何动态、没有交互，按难度模型 v2.1 为 **T1**，已用 `registry.py retier` 由暂定 T2 改为 T1（目录名随之改为 `case-254-T1`），`classification.json` 的 `tier_status`、`tier_basis`、`tier_note` 已手动同步。
- **渲染核对：** 云端浏览器 1280、500 宽截图，画面静止、无渲染问题；500 宽时灯塔按固定像素占去大半画面（来源如此，未改）。原记录 `review_20261124/` 已删除；新的核对见 [review_20261222/static_check.md](review_20261222/static_check.md)。

## GT 核对（2026-12-22）

按 case-construction 准备步重新核对，GT 未改：无外部资源、无动画、无交互、无滚动条，3D 部分在各宽度下渲染稳定。窄屏时灯塔挡住帆船和月亮（固定像素尺寸，来源如此），用户 2026-12-22 定为“保留现状”，GT 不改。另两点待用户看：光束与月亮的上下关系随页面高度变化；页面高度低于约 620 时塔顶被切。记录见 [review_20261222/static_check.md](review_20261222/static_check.md)，截图脚本 [review_20261222/shot_gt.py](review_20261222/shot_gt.py)。

## 第一步：input_full.json（2026-12-22）

[input_full.json](input_full.json) 按“页面整体 → 星星、月亮、远山、海面、礁石、帆船、灯塔、光束”写，大小以约 1280×900 的页面为准，并写明哪些部分固定大小、哪些随页面宽度变化。没有交互，画面始终静止。取舍留给用户在审核和第三步决定。

## 第二步：规则草稿 manual_v1（2026-12-22）

[rules_drafts/manual_v1/eval_rules.json](rules_drafts/manual_v1/eval_rules.json) 由同目录的 `build_rules.py` 从 input_full.json 生成：14 条 Requirement、188 条 mandatory Evidence，按能独立失败的事实划分，并列对象的同一事实合为一条。模块上限由用户定为 4 组：页面与背景 0.5、灯塔光束和礁石 3、海面水波纹与帆船 3、星星月亮和远山 3.5。审核要点见 [review.md](rules_drafts/manual_v1/review.md)。

## 第三步：最终 input（2026-12-22）

用户原话：“可以开始第三步”。[input.json](input.json) 由 input_full 改写成 15 个自然段，删掉的句子和换成大致说法的数值见 [input_condense.md](input_condense.md)。规则未改，拿 188 条逐条对照过，没有需要补回的。

## 第四步：三方一致性检查（2026-12-22）

用户原话：“按方案修改”。改了 5 处：塔身深色条纹改为三道、灯室高宽比改为三分之一（按 GT 实测，input_full、input、规则同步）；SR-10.C4 放宽到 input 的说法；SR-01.C6 只判明显多余的标题、说明和按钮；SR-09.C8 与 C12 去重。规则来源已改到最终 input 的段落。详见 [review.md](rules_drafts/manual_v1/review.md)。冻结由用户做。

