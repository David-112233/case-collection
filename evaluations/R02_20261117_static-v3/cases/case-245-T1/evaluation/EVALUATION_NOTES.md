# case-245 评测记录

执行：Claude，2026-12-22。规则冻结（用户 08:53Z 原话：“可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题”；08:55Z：“现在开始没有总额，只有GT自测和单份输出评测花费”；09:36Z 经主对话转达：“每份案例输出的生成额度为2元”）后：生成、评测准备、GT 自测、三份输出 Judge 接口评测、复核改判与模块计分。用户 10:11Z 确认第二遍复核的改判和得分（“确认”）：kimi 0.8、deepseek 0、qwen 0。

## 生成

- 批次 `generation/case-245_3models_non_thinking_20261222_01`，三模型关推理，全部 COMPLETE（finish=stop）。kimi 0.442、qwen 0.196、deepseek 0.161 元，每份都在 2 元以内。规则冻结（提交 a5c513f，08:54:08Z）在派发之前，规则不进生成提示。

## 评测准备（preparation/）

- 由 case-244 的脚本改写：build_case.py（5 个静态视口 + DR 两个状态）、case_page_facts.py（截图取背景、内容框、贴边、滚动、静止）、case_program_proofs.py（10 条程序判定：SR-01.C1/C4/C5/C6/C7/C9/C10/C14、DR-01.C1/C2；不确定时交 Judge，阈值在读任何输出前定）、test_program_proofs.py（GT 全过，11 个改坏的 GT 都判到预期，写 technical_tests_program_proofs.json）。
- 去冗余（用户“注意之前探讨过的提示词冗余问题”）：每个静态状态只发一张整页图（light_document_context_only），只在 1280×900 加一张固定区域 2 倍放大图（第 5–8 排、第 1–6 格，即一整组花样；light_content_zoom.py 加了 `states` 限制），DR 两个状态各发一张视口裁图（light_multistate_crop_only），不发 html/body 采集事实，严重度请求理由只发一次。
- 软件渲染：swiftshader_launch.py 给所有浏览器启动加 ANGLE SwiftShader 参数。
- 预算：run_paid_evaluation.py 每个主体一个上限（GT 1 元、每份输出 3 元），没有总额。
- `runtime/release_candidate_01.json`（RUNNABLE_CANDIDATE），GT 本地采证 `preparation/gt_local_01`（CAPTURE_COMPLETED）。

## 运行（paid_runs/）

| 主体 | 调用 | 费用（元） | PASS / FAIL / UNRESOLVED |
|---|---:|---:|---|
| GT | 4 | 0.469 | 35 / 4 / 36 |
| kimi-k3 | 9 | 1.095 | 71 / 4 / 0 |
| qwen3.8-max | 9 | 0.990 | 5 / 70 / 0 |
| deepseek-v4-pro-0813 | 9 | 0.789 | 70 / 5 / 0 |

- GT 第 5 次请求的预留会超过 1 元，停下；SR-01.C8 一次格式错误重试后仍未决。其余 36 条由 Claude 判，`agent_judge_gt/gt_supplement.py` → `gt_supplement.json`，全部满足；接口判 FAIL 的 4 条复核为满足（读成实心方块）。
- 门禁四个主体全过。

## 复核

依据：输出源码，运行截图，自渲染（同样的 SwiftShader 参数）的整组约 2 倍图和单格 4–8 倍图，与 GT 同位置对照。第一遍（efad462）kimi 0.4、deepseek 0、qwen 0。用户 09:53Z“再次复核，确保评分合理，不要出现过松或过紧现象”后做第二遍：同一事实只扣一次，对象确认缺失才按依赖扣，残缺对象按看得见的判；结果 kimi 0.8、deepseek 0、qwen 0。改判写在 `adjudicate_round_score.py` 的 ADJ，结果在 `round_final_score.json`（状态 USER_CONFIRMED_ADJUDICATIONS）。

## 文件

- `preparation/`：准备脚本与产物；`runtime/`：运行配置与发布候选包；`paid_runs/`：四次运行原样保留；`agent_judge_gt/`：Claude 的 GT 判定；`adjudicate_round_score.py`、`round_final_score.json`：复核与计分。
