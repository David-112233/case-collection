# 3d-animated-house-CSS

来源：<https://codepen.io/DanSmaR/pen/jOrNeWK>（作者 DanSmaR，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C054；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：木屋前廊、屋檐与围栏

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `input_full.json` | 第一步：由 GT 写的完整版需求 |
| `input.json`、`input_condense.md` | 第三步：最终需求和删句对照表 |
| `rules_drafts/manual_v1/` | 第二步：规则 `eval_rules.json`、审核稿 `review.md`、生成脚本 |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 冻结 input、GT 和规则（“仿照case-255继续进行下一步评测。”）。评测准备、发布包和 GT 自检已完成，没有调用接口：164 条全过；自检时给 SR-13.C17 补了画面方向，要求不变，见 [评测记录](../../evaluations/R02_20261117_static-v3/cases/case-257-T1/evaluation/EVALUATION_NOTES.md)。下一步：等用户说有额度，再生成三个模型的输出（顺序见 [AGENTS.md](../../AGENTS.md) 4.5）。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 房子是固定大小，页面变窄时左侧会被切到页面外且滚动不到。不足 1280px 时整个场景等比缩小 | 用户 2026-12-27 原话：“窄屏改称等比缩小可以” |

- **静止状态：** 来源本身就是静态的（标题里的 animated 没有对应代码），不需要另选。
- **保留的交互：** 无（来源没有）。
- **外部资源：** 无。
- **来源自带、未改：** 页面比视口高 16px，可以轻微上下滚动（来源如此），未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：input_full.json（2026-12-27）

GT 用户原话：“没问题”。[input_full.json](input_full.json) 按“页面整体 → 小人 → 木屋整体 → 地台 → 门前楼梯 → 围栏 → 主屋”写，左右以房子自身为准（面朝门外，左手边为左）。比例和角度按 1280×900 的渲染画面量取。没有动画和交互，`motion_constraints` 留空。

写作时没有写进需求、留给用户定的地方：

- 页面比视口高 16px，可以轻微滚动（来源如此），需求里没有提滚动。
- 近看的小瑕疵没有写：楼梯最上一级踢面的下边缘有一处小错位，围栏横木和扶手的转角处有小尖角。

用户 2026-12-27 通过第一步，原话：“可以开始第二步”。立柱渐变和门洞颜色用户没有说删，保留；页面滚动没有写进需求，GT 不改。

## 第二步：规则草稿 manual_v1（2026-12-27）

[eval_rules.json](rules_drafts/manual_v1/eval_rules.json) 共 13 条 Requirement、167 条 mandatory Evidence，全部静态，其中 33 条是并列合一。模块上限用户定为：页面与小人 1、地台与楼梯 2、围栏 2.5、主屋与整体视角 4.5。合并了哪些、没有合并哪些、较难判定的见 [review.md](rules_drafts/manual_v1/review.md)。

## 第三步：最终 input（2026-12-27）

用户原话：“按建议上限，开始第三步”。[input.json](input.json) 由 input_full 改写成 16 个自然段，删掉的句子和推断依据见 [input_condense.md](input_condense.md)。规则未改，拿 167 条逐条对照过；推断较弱的一处（右边门廊立柱的下端被围栏挡住）按用户的话补回。

## 第四步：三方一致性检查（2026-12-27）

用户原话：“补上这句，开始第四步”。列出 7 处不一致和改法，见 [consistency_review.md](rules_drafts/manual_v1/consistency_review.md)，用户原话：“按方案修改”，已改完：规则由 167 条变为 164 条，来源改到最终 input.json 的段落，input_full 与 input 同步，GT 和模块上限未动。冻结见上。
