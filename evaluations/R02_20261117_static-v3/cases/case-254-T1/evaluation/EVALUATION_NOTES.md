# case-254 R02 评测记录（2026-12-22）

执行：Claude（云端容器，无 GPU）。规则 `rules_drafts/manual_v1/eval_rules.json`，188 条，用户 09:16Z 冻结（原话：“可以，请你继续进行完整的自动化评测流程……”）。

## 准备（preparation/）

- 从 case-243 复制准备脚本，改成本案：视口 1280×900（wide）和 1600×900（wide2）；静止检查 dr_still（截图、等 2 秒、再截图）；悬停点击检查。
- `swiftshader_launch.py`：所有 Chromium 启动都带软件渲染参数。
- `case_page_facts.py`、`case_program_proofs.py`：由程序判三条：SR-01.C9 滚动条，DR-01.C1 静置 2 秒，DR-01.C2 悬停和点击。`test_program_proofs.py` 自测全过：GT、可滚动、动画、悬停变化四种变体（technical_tests_program_proofs.json）。
- 去冗余（沿用 case-236/243 的讨论）：每个静态状态只发一张整页图和一张 2 倍区域放大图，放大区域取 region_fraction [0.10, 0.28, 0.60, 1.0]，覆盖灯塔、礁石和帆船；不用伪截图；判档只给单一理由；多状态只发裁剪；批次固定（12 批）。

## 预算（用户原话）

- “GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元”
- “每份输出评测额度3元，不是生成额度”；协调会话转达“每份案例输出的生成额度为2元”。生成三份都在 2 元以内。
- 09:41Z “接口已经恢复。用接口判”；09:51Z “按没计费，继续接口判”。

## 运行

| 运行 | 发布包 | 内容 | 花费（元） |
|---|---|---|---:|
| GT | rc01 | 接口判 26 条，下一批预留超过 1 元后停 | 0.422 |
| kimi-k3 | rc01 | 18 批，147 条 PASS；第 19 批预留超过 3 元 | 2.434 |
| qwen3.8-max | rc01 | 前 8 批正常，第 9 批 HTTP 400（同时段 case-249、237 也遇到） | 0.688 |
| deepseek-v4-pro-0813 | rc01 | 第 1 批 HTTP 400 | 0 |
| deepseek-v4-pro-0813_retry02 | rc01 | 重发，仍是 400 | 0 |
| deepseek-v4-pro-0813_retry03 | rc01 | 补判 185 条，到上限停 | 0.960 |
| qwen3.8-max_retry02 | rc01 | 补判 121 条，到上限停 | 1.013 |
| qwen3.8-max_retry03 | rc02 | 补判 31 条；含两个视口的那批预留超过上限，没发出 | 0.393 |
| deepseek-v4-pro-0813_retry04 | rc02 | 补判 105 条 | 1.241 |

- 补判清单：`preparation/supplement_<model>.json`、`supplement2_<model>.json`，只列没得到 Judge 答复的条件。Judge 自己答了 UNRESOLVED 的条件不重发，由复核决定。
- release_candidate_02 与 rc01 只差 run_paid_evaluation.py：`REJECTED_UNBILLED` 列出三次被 400 拒绝的请求（qwen 第 9 次、deepseek 首轮第 1 次、deepseek_retry02 第 1 次），算预算时按 0 元计。账本里这三条仍是 BILLING_UNKNOWN，没有改动。
- 生成：`generation/case-254_3models_non_thinking_20261222_01`，kimi 0.645、qwen 0.219、deepseek 0.132，共 0.997 元，均为 COMPLETE。

## GT 自测

接口判 26 条、程序判 3 条，全部 PASS；其余 159 条由 Claude 判，全部 PASS。每条的依据见 `agent_judge_gt/gt_supplement.json`，依据包括采证截图、3 倍重渲染和 review_20261222/measurements.json。

## 复核

`adjudicate_round_score.py` 合并各运行的结果，写入改判并算分，输出 `round_final_score.json`。依据：整页图（两个视口）、3 倍重渲染、输出源码。口径与 case-243 第二遍相同：看不见的不因此单独扣；确认缺失的部件才连带判下游（取轻档下沿 0.25）；同一事实只扣一次。

- **kimi：** 41 条未判全部由复核定（8 条 FAIL），另有 13 条 PASS 改为 FAIL。
- **qwen：** 17 条未判由复核定，8 条 PASS 改 FAIL，6 条 FAIL 改 PASS（多为同一事实重复扣分，或 Judge 漏看了水痕和水波纹），6 条改档。
- **deepseek：** 9 条未判由复核定，14 条 PASS 改 FAIL，3 条 FAIL 改 PASS，19 条改档。其中远山缺失的 18 条下游从 1.3 改为 0.25。
- 模块扣分超过上限后，没有再逐条复查其余 PASS；这些不影响得分。

得分（复核后 / 只看流水线）：kimi 1.25 / 10.0，qwen 6.0 / 5.2，deepseek 0 / 1.9。用户 11:13Z 回复“确认分数”，分数和改判定下。
