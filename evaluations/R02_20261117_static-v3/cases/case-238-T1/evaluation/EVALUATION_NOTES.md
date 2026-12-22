# case-238 评测流程记录（R02，2026-12-22）

1. 规则修订：用户 12-22 批准按 16 条不可推出的条件修改规则（input 也可改），目标是检验模型能否凭需求、常识和可查资料完成任务。新规则 `rules_drafts/manual_v2/`，check_rules 通过。
2. 冻结：用户要求直接开始完整评测，规则与 12-08 提议的模块上限按原样冻结（registry 阶段 input_approved → rules_draft → ready_for_review → frozen）。冻结前没有读任何模型输出。
3. 生成：`generation/case-238_3models_non_thinking_20261222_01/`，kimi-k3、qwen3.8-max、deepseek-v4-pro-0813 各一次，思考关闭，提示词只含 input.json，不含规则。费用 0.5359 元，五个案例合计 3.44 元，在用户 20 元总上限内。
4. 采证：`evaluation/preparation/collect_agent_judge.py`，云端 Chromium 152 headless、Playwright 1.62.0、ANGLE SwiftShader；每个视口截取加载后 1 秒、3 秒和整页图，比较静置差异，记录滚动、背景、外部资源、字体和控制台错误；有交互要求的另做悬停、点击探测。结果在 `evaluation/agent_judge_01/<主体>/`。
5. 判定：Claude 看截图、局部放大和取色，结合源码，逐条判 PASS / FAIL / UNRESOLVED 并判档，写在 `evaluation/agent_verdicts.py`。GT 用同样口径先判，作为规则自检。
6. 计分：`evaluation/preparation/score_agent_judge.py` 按模块封底算分，写 `evaluation/round_final_score.json`。
7. 未做：没有走 release 包和 Judge API 流水线，所以没有 paid_runs、validation_01、release_ready_01。
