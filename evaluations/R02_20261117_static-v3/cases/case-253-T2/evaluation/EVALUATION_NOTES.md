# case-253 评测记录（R02，2026-12-22）

1. 规则冻结 09:10:12Z（commit 32dbbea），之后生成：`generation/case-253_3models_non_thinking_20261222_01`（generate_batch.py，三模型关推理，1.090 元：kimi 0.819、qwen 0.125、deepseek 0.146，全部 COMPLETE、finish=stop）。生成提示词只含 input.json。
2. 准备（preparation/）：build_case.py ab/c/d、collect_gt.py（gt_local_01，SwiftShader 启动参数）、case_page_facts.py 与 case_program_proofs.py（8 条程序判定：SR-01.C6、C8，DR-01.C3、C5、C7、C8，DR-02.C1、C2），test_program_proofs.py 全部符合预期。key_actions.py 让 press 动作能按住/松开按键，数字区 5 用 CDP 发出 key 5、code Numpad5（NumLock 打开）。light_content_zoom.py 放大小键盘区域一次。build_light_plan.py：5 批固定分批，去冗余设置同 case-243/246。
3. run_paid_evaluation.py：没有总额，只留每个主体自己的上限（GT 1 元、每份输出 3 元）。release_candidate_01 RUNNABLE。
4. GT：0.500 元、4 次请求后下一批预留会超 1 元，停在 32 接口 PASS + 8 程序 PASS / 40 UNRESOLVED。Claude 按用户许可补判 40 条，全部通过（agent_judge_gt/gt_supplement.json）。
5. kimi（1.264 元）、qwen（0.895 元）一次跑完，没有未决。deepseek 第一个请求 BILLING_UNKNOWN（预留 0.770 元记占用），其余请求未发出；用 supplement_deepseek_retry02.json 只补跑没回答的 72 条（retry02，0.832 元），剩 19 条未决由 Claude 判。
6. 复核：adjudicate_round_score.py 记下改判建议（状态 PROPOSED_AWAITING_USER），口径同 case-243 第二遍：确认缺失才连带判下游（0.25），同一事实只扣一次（DUPLICATE），看不见不扣。流水线分 kimi 9.5、qwen 0.5、deepseek 0；建议分 kimi 4.0、qwen 3.25、deepseek 0。运行目录未改动。
7. 用户 09:50Z “用建议分”：51 处改判确认，最终 kimi 4.0、qwen 3.25、deepseek 0；阶段 reported。
