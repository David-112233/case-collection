# 参考资料同步记录

同步日期：2026-12-07　方向：主仓库 → 本仓库，单向。**只有 Claude 在本地同步；云端智能体不得修改 `reference/`。**
主仓库文件后来有更新时，这里不会自动变，以主仓库为准；发现与任务矛盾的地方，写进备注并告诉用户，不要自行改口径。
评测代码（`scripts/eval_rules_generation/`、`scripts/model_output_generation/`、`scripts/evaluation_rounds/`）与评测轮次（`evaluations/`）不在这里，是与主仓库**同路径的逐字节副本**。

| 主仓库路径 | 本仓库路径 | 源文件 SHA-256（前 16 位） | 说明 |
|---|---|---|---|
| `docs/output_contract_v2.md` | `reference/docs/output_contract_v2.md` | `5a55237d5b42bd7c` | 链接保留 4，主仓库专有文件的链接已改为纯文字 0 |
| `docs/scoring_rubric_v6.md` | `reference/docs/scoring_rubric_v6.md` | `7affa039ddefbdff` | 链接保留 3，主仓库专有文件的链接已改为纯文字 0 |
| `docs/evaluation_pipeline_v6.md` | `reference/docs/evaluation_pipeline_v6.md` | `9bfa9708d1ba1ae1` | 链接保留 4，主仓库专有文件的链接已改为纯文字 3 |
| `docs/difficulty_model_v2_1.md` | `reference/docs/difficulty_model_v2_1.md` | `bd97fb0e20194152` | 链接保留 2，主仓库专有文件的链接已改为纯文字 1 |
| `docs/repository_layout.md` | `reference/docs/repository_layout.md` | `ed294928ec7590fa` | 链接保留 4，主仓库专有文件的链接已改为纯文字 2 |
| `TASK_DEFINITION_v5_2_synced.md` | `reference/docs/TASK_DEFINITION_v5_2_synced.md` | `cf3e0a54f68e138a` | 链接保留 4，主仓库专有文件的链接已改为纯文字 2 |
| `project_state/DECISIONS.md` | `reference/docs/DECISIONS.md` | `fcdaf0ef62cde4c3` | 链接保留 2，主仓库专有文件的链接已改为纯文字 18 |
| `.agents/skills/input-creator/SKILL.md` | `reference/skills/input-creator/SKILL.md` | `fdf6675e5977fe24` | 链接保留 3，主仓库专有文件的链接已改为纯文字 0 |
| `.agents/skills/input-sharpening/SKILL.md` | `reference/skills/input-sharpening/SKILL.md` | `7d8010051729fe5a` | 链接保留 5，主仓库专有文件的链接已改为纯文字 5 |
| `.agents/skills/input-sharpening/scroll_trace_probe.py` | `reference/skills/input-sharpening/scroll_trace_probe.py` | `49147f8a60de2886` | 原样复制 |
| `.agents/skills/eval-rules-refinement/SKILL.md` | `reference/skills/eval-rules-refinement/SKILL.md` | `5d39290368b1a8e4` | 链接保留 6，主仓库专有文件的链接已改为纯文字 3 |
| `.agents/skills/eval-rules-refinement/references/semantic-review.md` | `reference/skills/eval-rules-refinement/references/semantic-review.md` | `45bc3cf576977aaa` | 链接保留 1，主仓库专有文件的链接已改为纯文字 11 |
| `.agents/skills/eval-rules-refinement/references/scroll-and-capability-review.md` | `reference/skills/eval-rules-refinement/references/scroll-and-capability-review.md` | `3fb7b6a681583e27` | 链接保留 1，主仓库专有文件的链接已改为纯文字 10 |
| `cases/case-227-T1/ground_truth.html` | `reference/examples_finished/case-227-T1/ground_truth.html` | `3d76d1a5e533d987` | 原样复制（完成态样板） |
| `cases/case-227-T1/input.json` | `reference/examples_finished/case-227-T1/input.json` | `8aaa972efd799f71` | 原样复制（完成态样板） |
| `cases/case-227-T1/rules_drafts/manual_v1/eval_rules.json` | `reference/examples_finished/case-227-T1/rules_drafts/manual_v1/eval_rules.json` | `0b6129e6fb1cb94b` | 原样复制（完成态样板） |
| `cases/case-227-T1/rules_drafts/manual_v1/review.md` | `reference/examples_finished/case-227-T1/rules_drafts/manual_v1/review.md` | `4cc5cc00a5d72406` | 原样复制（完成态样板） |
| `cases/case-232-T2/ground_truth.html` | `reference/examples_finished/case-232-T2/ground_truth.html` | `22fcbaa8eec08162` | 原样复制（完成态样板） |
| `cases/case-232-T2/input.json` | `reference/examples_finished/case-232-T2/input.json` | `0651957372d8fd00` | 原样复制（完成态样板） |
| `cases/case-232-T2/rules_drafts/manual_v1/eval_rules.json` | `reference/examples_finished/case-232-T2/rules_drafts/manual_v1/eval_rules.json` | `a3b2e4d06a50be83` | 原样复制（完成态样板） |
| `cases/case-232-T2/rules_drafts/manual_v1/review.md` | `reference/examples_finished/case-232-T2/rules_drafts/manual_v1/review.md` | `4339158e4ca8d44b` | 原样复制（完成态样板） |
| `cases/case-222-T2/ground_truth.html` | `reference/examples_finished/case-222-T2/ground_truth.html` | `1f827dbb37b986a4` | 原样复制（完成态样板） |
| `cases/case-222-T2/input.json` | `reference/examples_finished/case-222-T2/input.json` | `6afe8fab7796db5f` | 原样复制（完成态样板） |
| `cases/case-222-T2/rules_drafts/manual_v1/eval_rules.json` | `reference/examples_finished/case-222-T2/rules_drafts/manual_v1/eval_rules.json` | `31dfd2ee67b1f46c` | 原样复制（完成态样板） |
| `cases/case-222-T2/rules_drafts/manual_v1/review.md` | `reference/examples_finished/case-222-T2/rules_drafts/manual_v1/review.md` | `ca46c7036270a421` | 原样复制（完成态样板） |
| `cases/case-221-T1/ground_truth.html` | `reference/examples_finished/case-221-T1/ground_truth.html` | `e7ab090520448369` | 原样复制（完成态样板） |
| `cases/case-221-T1/input.json` | `reference/examples_finished/case-221-T1/input.json` | `bee4cbeb4b9b6ff0` | 原样复制（完成态样板） |
| `cases/case-221-T1/rules_drafts/manual_v1/eval_rules.json` | `reference/examples_finished/case-221-T1/rules_drafts/manual_v1/eval_rules.json` | `435bbd4d2914c127` | 原样复制（完成态样板） |
| `cases/case-221-T1/rules_drafts/manual_v1/review.md` | `reference/examples_finished/case-221-T1/rules_drafts/manual_v1/review.md` | `bd8381b24ffde115` | 原样复制（完成态样板） |
| `cases/case-217-T1/ground_truth.html` | `reference/examples_finished/case-217-T1/ground_truth.html` | `6f1583604e7fd6ad` | 原样复制（完成态样板） |
| `cases/case-217-T1/input.json` | `reference/examples_finished/case-217-T1/input.json` | `d78afc395ad0201a` | 原样复制（完成态样板） |
| `cases/case-217-T1/rules_drafts/manual_v3/eval_rules.json` | `reference/examples_finished/case-217-T1/rules_drafts/manual_v3/eval_rules.json` | `b7d0987da9b6c224` | 原样复制（完成态样板） |
| `cases/case-217-T1/rules_drafts/manual_v3/review.md` | `reference/examples_finished/case-217-T1/rules_drafts/manual_v3/review.md` | `2dc16a83cfdf177f` | 原样复制（完成态样板） |
| `cases/case-227-T1/rules_drafts/manual_v1/gt_selfcheck.py` | `reference/examples_finished/case-227-T1/rules_drafts/manual_v1/gt_selfcheck.py` | `76ebb9cf1bc0fcde` | 原样复制（完成态样板） |
| `cases/case-222-T2/rules_drafts/manual_v1/gt_selfcheck.py` | `reference/examples_finished/case-222-T2/rules_drafts/manual_v1/gt_selfcheck.py` | `9525db5dcb41da5a` | 原样复制（完成态样板） |
| `cases/case-222-T2/rules_drafts/manual_v1/gt_selfcheck_results.txt` | `reference/examples_finished/case-222-T2/rules_drafts/manual_v1/gt_selfcheck_results.txt` | `b5af395c9180a1cd` | 原样复制（完成态样板） |
| `cases/case-213-T1/README.md` | `reference/examples/case-213-T1/README.md` | `0b52b842ded2b914` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/classification.json` | `reference/examples/case-213-T1/classification.json` | `07c1615fd94e97c3` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/input.json` | `reference/examples/case-213-T1/input.json` | `88250498294fbc3a` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/ground_truth.html` | `reference/examples/case-213-T1/ground_truth.html` | `35b57808ae08e065` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/source.html` | `reference/examples/case-213-T1/source.html` | `35b57808ae08e065` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/input_problem.md` | `reference/examples/case-213-T1/input_problem.md` | `4525329b05042315` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/input_revision_plan_v2.md` | `reference/examples/case-213-T1/input_revision_plan_v2.md` | `17a11ffe29036f7a` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/versions/v1/input.json` | `reference/examples/case-213-T1/versions/v1/input.json` | `e1419c0aa059d330` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/versions/v2/input.json` | `reference/examples/case-213-T1/versions/v2/input.json` | `235515813db13b0f` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/review_20261115_draft/review.md` | `reference/examples/case-213-T1/review_20261115_draft/review.md` | `f2e5be127a56846e` | 原样复制（input-creator 参照） |
| `cases/case-213-T1/review_20261115_draft/input.json` | `reference/examples/case-213-T1/review_20261115_draft/input.json` | `2110d115cbb1bb0a` | 原样复制（input-creator 参照） |
| `cases/case-224-T1/README.md` | `reference/examples/case-224-T1/README.md` | `e8080b34def2f125` | 原样复制（input-creator 参照） |
| `cases/case-224-T1/classification.json` | `reference/examples/case-224-T1/classification.json` | `c489017adb90286b` | 原样复制（input-creator 参照） |
| `cases/case-224-T1/input.json` | `reference/examples/case-224-T1/input.json` | `c93bf1fc16a68428` | 原样复制（input-creator 参照） |
| `cases/case-224-T1/ground_truth.html` | `reference/examples/case-224-T1/ground_truth.html` | `f0fceee437d64920` | 原样复制（input-creator 参照） |
| `cases/case-224-T1/source.html` | `reference/examples/case-224-T1/source.html` | `fae4bd0d0f72ca57` | 原样复制（input-creator 参照） |
| `cases/case-224-T1/review_20261117_draft/review.md` | `reference/examples/case-224-T1/review_20261117_draft/review.md` | `33ad8d9a67e55c8f` | 原样复制（input-creator 参照） |
| `cases/case-226-T1/README.md` | `reference/examples/case-226-T1/README.md` | `6501f42ac5f1eb2e` | 原样复制（input-creator 参照） |
| `cases/case-226-T1/classification.json` | `reference/examples/case-226-T1/classification.json` | `14f8c75e0a06fe1f` | 原样复制（input-creator 参照） |
| `cases/case-226-T1/input.json` | `reference/examples/case-226-T1/input.json` | `c6587e593ccaf14f` | 原样复制（input-creator 参照） |
| `cases/case-226-T1/ground_truth.html` | `reference/examples/case-226-T1/ground_truth.html` | `5c875c75fb6214fb` | 原样复制（input-creator 参照） |
| `cases/case-226-T1/source.html` | `reference/examples/case-226-T1/source.html` | `fd59c8a8736a3e19` | 原样复制（input-creator 参照） |
| `cases/case-226-T1/case-226-input.md` | `reference/examples/case-226-T1/case-226-input.md` | `01239ca2e3fea2f8` | 原样复制（input-creator 参照） |
| `cases/case-226-T1/review_20261117_draft/review.md` | `reference/examples/case-226-T1/review_20261117_draft/review.md` | `135cd57945e5d120` | 原样复制（input-creator 参照） |

`dedupe_index.csv`：主仓库 `cases/` 全部 235 例的编号、档位、来源链接，供去重；其中 200 例有 CodePen 来源链接。
