# 云端测试说明（2026-12-07）

评测代码（`scripts/eval_rules_generation/`、`scripts/model_output_generation/`、`scripts/evaluation_rounds/`）是主仓库的**逐字节副本**。在本仓库根目录按模块运行测试：

```bash
export PYTHONUTF8=1
python -m unittest scripts.eval_rules_generation.runtime.tests.test_<名字>
python -m unittest scripts.model_output_generation.test_<名字>
```

（测试目录没有 `__init__.py`，不能用 `unittest discover`，也没有安装 pytest。）

复制时共 81 个测试模块：**64 个通过**，**17 个不适用**。不适用的原因都是它们读取**历史案例的材料**（case-004、case-116 的旧评测目录，R01 的 case-004，R02 的 case-213，以及主仓库 `自动化评测流程优化/` 里的实验数据），这些没有带到云端；其中 `preparation/multi_case/tests/test_contracts` 在主仓库里本来就失败。

不适用的模块：`runtime/tests/` 下的 `test_causal_bindings`、`test_context_roles`、`test_gates_scores`、`test_judge_answer_skeleton`、`test_judge_partitions`、`test_judge_release`、`test_light_judge_v1_2_2`、`test_native_dependencies`、`test_native_popup`、`test_optional_view_revalidation`、`test_raw_gate_intake`、`test_relation_partitions`、`test_semantic_font_scopes`、`test_semantic_policy_compatibility`、`test_target_resolver`、`test_target_roles`，以及 `preparation/multi_case/tests/test_contracts`。

云端另需 `pillow`、`tinycss2`、`httpx`（已写进 `requirements.txt`），以及 `scripts/common/llm_client.py`（Judge 和生成都用它，发布包会校验它的哈希）。

**不要改这些共享代码。** 它们要和主仓库保持字节一致，发布包会记录代码指纹。发现缺陷时，写进案例的 `EVALUATION_NOTES.md` 并告诉用户，由 Claude 在主仓库修改后同步。每个案例自己的 `preparation/test_program_proofs.py` 是案例专用测试，要通过。
