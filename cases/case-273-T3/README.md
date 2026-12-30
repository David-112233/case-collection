# CSS 3D Treasures

来源：<https://codepen.io/rukh/pen/jbMrmo>（作者 rukh，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C078；档位：T3（按 GT 判定：GT 没有动画和脚本；点击宝箱后箱盖保持打开，再点合上，按难度模型 v2.1 为 T3）。
- 特色：霓虹宝箱、三排互挡

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，用户 2026-12-28 已通过（“通过，按建议改 GT”） |
| `rules_drafts/manual_v1/` | 第二步：`eval_rules.json`、`review.md` 和生成脚本，用户 2026-12-28 已通过（“通过，按建议分值”） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照，用户 2026-12-28 已通过（“通过，开始第四步”） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：一致性检查；用户 2026-12-28 “都按清单改”，input 2 句、规则 18 条已改 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 要求开始构建（“请你新开10个对话，继续按顺序进行案例构建。四步走”）。第一步已通过，GT 按同意的改法改成上下居中。第二、三步已通过。四步已全部完成，用户 2026-12-28 冻结 GT、`input.json` 和规则（“冻结，做到 GT 自检停”）。下一步：评测准备、发布包和 GT 自检，做到获取被测模型输出之前停下。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 来源用脚本生成宝箱的样式和结构，改为把生成结果直接写成静态 HTML 和 CSS | 结果固定不变，不需要脚本 |
| 删除箱盖翻开的 0.4 秒过渡 | 点击后直接到终态 |
| 不足 980px 宽时整个场景等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |
| 场景改为在页面中上下居中，不足 720px 高时也等比缩小 | 来源固定贴着页面上方，高屏下方空一大片，矮窗口会切掉地面前角且不能滚动；用户 2026-12-28 同意修改（“通过，按建议改 GT”） |

- **静止状态：** 九个宝箱全部合上（来源默认状态）。
- **保留的交互：** 点击任一宝箱，箱盖向后翻开；再点合上。由隐藏的复选框实现，没有脚本。
- **外部资源：** 无。
- **窄屏、矮屏：** 宽不足 980px 或高不足 720px 时等比缩小。
- **来源自带、未改：** 无（位置问题已修，见上表）。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第二步：规则（2026-12-28）

见 [rules_drafts/manual_v1/review.md](rules_drafts/manual_v1/review.md)：13 条 Requirement、70 条条件，其中 13 条是合并条件。模块上限由用户 2026-12-28 定为 0.5、2、7.5。

## 第三步：`input.json`（2026-12-28）

见 [input_condense.md](input_condense.md)。规则条件没有改动，70 条都能在 `input.json` 里找到来源。

## 第四步：一致性检查（2026-12-28）

见 [consistency_review.md](rules_drafts/manual_v1/consistency_review.md)。GT 不用改；input 2 句、规则 18 条已按用户“都按清单改”改完，条数仍是 70 条，来源换成最终 `input.json`。

## 冻结与评测准备（2026-12-28）

用户原话“冻结，做到 GT 自检停”，GT、`input.json` 和规则已冻结。评测准备见 [EVALUATION_NOTES.md](../../evaluations/R02_20261117_static-v3/cases/case-273-T3/evaluation/EVALUATION_NOTES.md)：准备、发布包和 GT 自检已在 2026-12-30 完成，70 条全过，规则没有改，没有调用付费接口。停在生成模型输出之前。
