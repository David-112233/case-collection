# case-213 当前版本

当前准备版本为 **v3，规则草稿待审核，未冻结、未评分**（2026-11-17 修订）。

| 职责 | 当前文件 |
|---|---|
| 当前输入 | [input.json](input.json)，基于 [20261115 草稿](review_20261115_draft/input.json)，2026-11-17 用户按审核意见修改 layout_constraints（草稿文件未动） |
| 当前标答 | [ground_truth.html](ground_truth.html)，逐字节复制自 [source.html](source.html)，source 未修改 |
| 当前采分点 | [manual_v3/eval_rules.json](rules_drafts/manual_v3/eval_rules.json) |
| 人可读完整采分点与复核 | [manual_v3/review.md](rules_drafts/manual_v3/review.md)，13 条 Requirement / 118 条 mandatory Evidence |
| 旧 v2 存档 | [versions/v2/ARCHIVE.json](versions/v2/ARCHIVE.json)，替换当前 input/GT 前复制 |
| 通用实现与计分政策 | [输出契约 v2](../../docs/output_contract_v2.md)，规则只引用通用政策，不另立公式 |
| 历史运行 | [R01 案例目录](../../evaluations/R01_20261020_48x8/cases/case-213-T1/)，旧 input/规则/输出及 quickscore 保留 |

根目录 `FREEZE_v2.json`、`input_v2.json`、`generation_prompt_v2.txt`、`input_revision_plan_v2.md`、`input_problem.md` 和 `rules_drafts/manual_v2/` 均为历史 v2 材料；其完整来源在 versions/v2，不代表当前 v3 已冻结。没有创建 `FREEZE_v3.json`。

本案例的准静态/不添加动画范围记录在原 [api_prompt.md](review_20261115_draft/api_prompt.md)，不升级为通用模板约束。该目录既有模型 HTML 本轮未读取，不能宣称在 v3 冻结后生成。

后续评测材料进入 `evaluations/<本轮主题>/cases/case-213-T1/`。轮次公共政策/Judge 留在该轮 config；后续其他案例各建自己的案例子目录，不把 213 条件复制成通用要求。本轮尚未建评测轮次，未迁移历史输出，未调用 API。
