# case-256 R02 评测记录

执行：Claude（云端容器，无 GPU）。规则 `rules_drafts/manual_v1/eval_rules.json`，79 条，全部静态；模块上限 1 / 0.5 / 8.5。用户 2026-12-27 09:41Z 冻结（“好的，可以冻结”），09:46Z 同意评测（“开始，做到自检停”）。

**现状：准备、发布包和 GT 自检已完成，停在生成模型输出之前，等用户说有生成额度。**

## 准备（preparation/）

- 从 case-254 复制准备脚本，改成本案：视口 1280×900（wide，全部条件）和 768×1024（narrow，只用于占满宽度、宽高比、等比缩放、横向滚动四条）；没有动效，不做连续采证。
- `case_page_facts.py`、`case_program_proofs.py`：由程序判 7 条（SR-01.C1、C2、C4、C5，SR-02.C2–C4），只看整页截图的边框颜色和页面滚动范围，不用任何选择器；拿不准的交给 Judge。
- `test_program_proofs.py`：GT 和 9 种变体全部符合预期（`technical_tests_program_proofs.json`），其中一种用内阴影画边框，确认换一种实现也能通过。
- 去冗余：每个视口一张整页图，加两块固定区域的 2 倍放大图（两行字母交界处、K 的顶端）；`light_output_token_multiplier` 为 1.3；79 条分 5 批。
- `run_paid_evaluation.py`：预算占用改用 `held_reserved_cny`；GT 上限为 0，并禁止发送请求。模型输出每份 Judge 上限 3 元。`GENERATION` 和 `generate_batch.py` 等用户同意生成时再补。

## GT 自检（不调接口）

- 运行：`paid_runs/GT`，发布包 `runtime/release_candidate_01.json`，发出的 API 请求 0 次，花费 0 元。
- 门禁 G1–G5 全部通过。
- 79 条全部通过：程序判 7 条，Claude 对着截图和像素测量逐条判 72 条，依据见 `agent_judge_gt/gt_self_check.json`。
- **规则没有发现错误，没有修改。** 规则、input、GT 与 `cases/case-256-T1/` 冻结时一致。
- 流水线自己的 `score_result.json` 显示 PARTIAL，是因为 72 条没有交给接口，不代表没通过；`release_ready_01` 因此不写（发布包只作运行记录）。

## 看模型输出时要留意（写在生成之前）

- O 的正面与 K 的侧面同为明黄，O 的侧面与 Y 的正面同为橙红，相接处没有分界。
- SR-10.C6 在 GT 上只重叠几个像素，只判有没有碰到。
