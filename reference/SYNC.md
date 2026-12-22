# 参考资料同步记录

同步日期：2026-12-22　方向：主仓库 → 本仓库，单向。**只有 Claude 在本地同步；云端智能体不得修改 `reference/`。**
主仓库文件后来有更新时，这里不会自动变，以主仓库为准；发现矛盾时写进备注并告诉用户，不要自行改口径。
评测代码（`scripts/`）与评测轮次（`evaluations/`）不在这里，是与主仓库同路径的逐字节副本。

| 主仓库路径 | 本仓库路径 | 源文件 SHA-256（前 16 位） | 说明 |
|---|---|---|---|
| `docs/output_contract_v2.md` | `reference/docs/output_contract_v2.md` | `5a55237d5b42bd7c` | 链接保留 4，改为纯文字 0 |
| `docs/scoring_rubric_v6.md` | `reference/docs/scoring_rubric_v6.md` | `69e904cf200d68bd` | 链接保留 5，改为纯文字 0 |
| `docs/evaluation_pipeline_v6.md` | `reference/docs/evaluation_pipeline_v6.md` | `0e7cab1fd8331f6b` | 链接保留 5，改为纯文字 3 |
| `docs/difficulty_model_v2_1.md` | `reference/docs/difficulty_model_v2_1.md` | `bd97fb0e20194152` | 链接保留 2，改为纯文字 1 |
| `docs/repository_layout.md` | `reference/docs/repository_layout.md` | `a3a3202f54561d1f` | 链接保留 5，改为纯文字 2 |
| `TASK_DEFINITION_v5_2_synced.md` | `reference/docs/TASK_DEFINITION_v5_2_synced.md` | `e1aab034f03575bd` | 链接保留 8，改为纯文字 0 |
| `project_state/DECISIONS.md` | `reference/docs/DECISIONS.md` | `1ef7e72fd0884c75` | 链接保留 2，改为纯文字 18 |
| `.agents/skills/case-construction/SKILL.md` | `reference/skills/case-construction/SKILL.md` | `243332085735b73b` | 链接保留 3，改为纯文字 1 |
| `.agents/skills/eval-rules-refinement/SKILL.md` | `reference/skills/eval-rules-refinement/SKILL.md` | `2631e73300349be9` | 链接保留 5，改为纯文字 3 |
| `.agents/skills/input-sharpening/SKILL.md` | `reference/skills/input-sharpening/SKILL.md` | `786a4c091c03a63e` | 链接保留 5，改为纯文字 5 |
| `.agents/skills/input-sharpening/scroll_trace_probe.py` | `reference/skills/input-sharpening/scroll_trace_probe.py` | `49147f8a60de2886` | 原样复制 |
| `cases/case-231-T3/ground_truth.html` | `reference/examples_finished/case-231-T3/ground_truth.html` | `8aa91eda0869a475` | 原样复制（完成态样板） |
| `cases/case-231-T3/input.json` | `reference/examples_finished/case-231-T3/input.json` | `1643e1b3033f5a6e` | 原样复制（完成态样板） |
| `cases/case-231-T3/rules_drafts/manual_v1/eval_rules.json` | `reference/examples_finished/case-231-T3/rules_drafts/manual_v1/eval_rules.json` | `746573c9ef8599f2` | 原样复制（完成态样板） |
| `cases/case-231-T3/rules_drafts/manual_v1/review.md` | `reference/examples_finished/case-231-T3/rules_drafts/manual_v1/review.md` | `7cd0c45f20d1fcb5` | 原样复制（完成态样板） |
| `cases/case-227-T1/ground_truth.html` | `reference/examples_finished/case-227-T1/ground_truth.html` | `3d76d1a5e533d987` | 原样复制（完成态样板） |
| `cases/case-227-T1/input.json` | `reference/examples_finished/case-227-T1/input.json` | `8aaa972efd799f71` | 原样复制（完成态样板） |
| `cases/case-227-T1/rules_drafts/manual_v1/eval_rules.json` | `reference/examples_finished/case-227-T1/rules_drafts/manual_v1/eval_rules.json` | `0b6129e6fb1cb94b` | 原样复制（完成态样板） |
| `cases/case-227-T1/rules_drafts/manual_v1/review.md` | `reference/examples_finished/case-227-T1/rules_drafts/manual_v1/review.md` | `4cc5cc00a5d72406` | 原样复制（完成态样板） |
| `cases/case-232-T2/ground_truth.html` | `reference/examples_finished/case-232-T2/ground_truth.html` | `22fcbaa8eec08162` | 原样复制（完成态样板） |
| `cases/case-232-T2/input.json` | `reference/examples_finished/case-232-T2/input.json` | `0651957372d8fd00` | 原样复制（完成态样板） |
| `cases/case-232-T2/rules_drafts/manual_v1/eval_rules.json` | `reference/examples_finished/case-232-T2/rules_drafts/manual_v1/eval_rules.json` | `a3b2e4d06a50be83` | 原样复制（完成态样板） |
| `cases/case-232-T2/rules_drafts/manual_v1/review.md` | `reference/examples_finished/case-232-T2/rules_drafts/manual_v1/review.md` | `4339158e4ca8d44b` | 原样复制（完成态样板） |
| `cases/case-217-T1/ground_truth.html` | `reference/examples_finished/case-217-T1/ground_truth.html` | `6f1583604e7fd6ad` | 原样复制（完成态样板） |
| `cases/case-217-T1/input.json` | `reference/examples_finished/case-217-T1/input.json` | `d78afc395ad0201a` | 原样复制（完成态样板） |
| `cases/case-217-T1/rules_drafts/manual_v3/eval_rules.json` | `reference/examples_finished/case-217-T1/rules_drafts/manual_v3/eval_rules.json` | `b7d0987da9b6c224` | 原样复制（完成态样板） |
| `cases/case-217-T1/rules_drafts/manual_v3/review.md` | `reference/examples_finished/case-217-T1/rules_drafts/manual_v3/review.md` | `2dc16a83cfdf177f` | 原样复制（完成态样板） |
| `cases/case-231-T3/input_full.json` | `reference/examples_finished/case-231-T3/input_full.json` | `c40760d5ce376957` | 原样复制（完成态样板） |
| `cases/case-231-T3/input_condense.md` | `reference/examples_finished/case-231-T3/input_condense.md` | `baea56bcde866b48` | 原样复制（完成态样板） |
| `cases/case-231-T3/rules_drafts/manual_v1/build_rules.py` | `reference/examples_finished/case-231-T3/rules_drafts/manual_v1/build_rules.py` | `b1980ef5762a4133` | 原样复制（完成态样板） |
| `cases/case-227-T1/rules_drafts/manual_v1/gt_selfcheck.py` | `reference/examples_finished/case-227-T1/rules_drafts/manual_v1/gt_selfcheck.py` | `76ebb9cf1bc0fcde` | 原样复制（完成态样板） |

`dedupe_index.csv`：主仓库 `cases/` 全部 236 例的编号、档位、来源链接，供去重。
