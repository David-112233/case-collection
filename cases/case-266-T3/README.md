# CSS Only - Burger Customizer

来源：<https://codepen.io/hernandack/pen/qEEMoxm>（作者 hernandack，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C065；档位：T3（按 GT 判定：GT 没有动画和脚本；点击开关后配料保持显示或隐藏，按难度模型 v2.1 为 T3）。
- 特色：分层汉堡、切换配料

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，用户 2026-12-27 已通过（“通过，两处都修，开始第二步”） |
| `rules_drafts/manual_v1/` | 第二步：`eval_rules.json`、`review.md` 和生成脚本，用户 2026-12-28 已通过（“通过，按建议分值，开始第三步”）；`final_sources.py` 是每条条件在 `input.json` 里的来源 |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照，用户 2026-12-28 已通过（“通过，不补，开始第四步”） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：三方一致性检查的问题清单，用户 2026-12-28 确认“都按清单改”，已改完 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 要求开始构建（原话：“请你新开10个对话，继续按顺序进行案例构建。四步走”）。四步已做完，GT、`input.json` 和规则已冻结（用户 2026-12-28：“冻结，做到 GT 自检停”）。下一步：评测准备、发布包和 GT 自检，做到获取被测模型输出之前停下。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除配料入场的 `filler` 动画及 `@keyframes`，改为终态 `transform: translateX(0)`（保留它是为了不改变各层的遮挡顺序） | 一次性入场动画去掉时长，直接到终态；配料重新打开时也不再播放 |
| 删除开关滑块 0.3 秒的过渡 | 点击后直接到终态 |
| 酸黄瓜右端改成与左端对称（多边形两个点：`90% 30%, 80% 40%` → `95% 30%, 90% 40%`） | 来源右端多一个尖缺口，像被撕掉一块。用户 2026-12-27 原话：“通过，两处都修” |
| 删除番茄酱、芥末酱两段写错的 `clip-path: path(...)` | 浏览器不认，不起作用，删后画面不变。用户同上 |
| 不足 560px 宽时整个页面内容等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 各层配料都已落位（来源入场动画的终态），开关为来源默认值：Patty、Lettuce、Cheese、Tomato、Pickles 打开，Onion、Ketchup、Mustard 关闭。
- **保留的交互：** 8 个开关，点击后对应配料出现或消失，汉堡和卡片高度随之变化。由复选框实现，没有脚本。
- **外部资源：** 无。
- **窄屏：** 不足 560px 时等比缩小。
- **来源自带、未改：** 没有指定字体，使用浏览器默认的衬线字体，未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：input_full.json（2026-12-27）

[input_full.json](input_full.json) 按“页面整体 → 配料开关 → 卡片 → 汉堡”写默认状态，交互和三种默认不显示的配料（洋葱、番茄酱、芥末酱）写在 `motion_constraints`。大小以约 1280×900 的页面为准，对照 GT 代码与截图量取。

- **GT 核对：** 见 [gt_check_step1.md](review_20261227/gt_check_step1.md)。没有残留的动画、过渡、声音和外链；两处来源瑕疵用户同意后已修，4.8.2 和 4.8.3 两句同步改；4 个视口、6 种状态对比，只有酸黄瓜右端变化。

## 第二步：规则（2026-12-27）

见 [rules_drafts/manual_v1/review.md](rules_drafts/manual_v1/review.md)：21 条 Requirement、133 条条件，其中 56 条是合并条件。模块上限用户 2026-12-28 定为页面背景 0.5、配料开关 2、卡片和汉堡 7.5。

## 第三步：input.json（2026-12-28）

正文从约 3260 字减到约 1980 字，删句对照见 [input_condense.md](input_condense.md)。133 条规则逐条对照，每条都有来源，其中 2 条靠推断。

## 第四步：三方一致性检查（2026-12-28）

见 [consistency_review.md](rules_drafts/manual_v1/consistency_review.md)：GT 不用改；用户“都按清单改”后，input 改 2 处说法（input_full 同步），规则改 28 条说法，其中两条合成一条，现为 132 条，来源换到 input.json。

## 第五步：评测准备和 GT 自检（2026-12-30）

规则已冻结。评测准备、发布包和 GT 自检已完成：132 条全过，花费 0 元；自检时给 DR-03.C3、DR-08.C3 各补了一句说明。停在生成模型输出之前，等用户的额度。见 [EVALUATION_NOTES.md](../../evaluations/R02_20261117_static-v3/cases/case-266-T3/evaluation/EVALUATION_NOTES.md)。
