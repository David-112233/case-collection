# case-246 评测记录（R02，2026-12-22）

1. 规则冻结 08:57:57Z（commit e9ef3c3），之后生成：`generation/case-246_3models_non_thinking_20261222_01`（generate_batch.py，三模型关推理，0.509 元，全部 COMPLETE、finish=stop）。生成提示词只含 input.json。
2. 准备（preparation/）：build_case.py ab/c/d、collect_gt.py（gt_local_01，SwiftShader 启动参数）、case_page_facts.py 与 case_program_proofs.py（SR-01.C8 不滚动、DR-01.C1 静止、DR-01.C2 悬停点击无变化），test_program_proofs.py 五种变体全部符合预期。light_content_zoom.py 新增 only_state_templates，只放大 1280×900 默认态。build_light_plan.py：5 批固定分批，去冗余设置同 case-236/243。
3. run_paid_evaluation.py 从 case-243 改来：去掉 20 元总额和其他案例账本，只留每个主体自己的上限（GT 1 元、每份输出 3 元）。release_candidate_01 RUNNABLE。
4. GT：0.529 元、4 次请求后下一批预留会超 1 元，停在 35 PASS / 43 UNRESOLVED。Claude 按用户许可补判 43 条，用同一采集图和 3 倍渲染（agent_judge_gt/render_zoom.py），全部通过（agent_judge_gt/gt_supplement.json）。左墙内部有几个单像素暗点，是 SwiftShader 下 3D 接缝漏点，不在页面边缘。
5. 三个模型依次运行，各自账本都在 3 元以内，没有因预留停批。
6. 复核：adjudicate_round_score.py 记下 Judge 漏判和未决条件的改判建议（状态 PROPOSED_AWAITING_USER），流水线分和建议分都写进 round_final_score.json。运行目录未改动。
7. 用户 09:29Z “用建议分”：13 处改判确认，最终 kimi 5.75、qwen 0.75、deepseek 1.0；阶段 reported。
