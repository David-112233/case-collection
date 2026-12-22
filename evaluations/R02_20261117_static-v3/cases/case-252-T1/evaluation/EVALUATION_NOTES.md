# case-252 R02 评测记录

执行：Claude，2026-12-22。规则冻结后做 GT 自测、三模型生成与 Judge 接口评测，再由 Claude 复核改判。二次复核后的改判和得分由用户 12-22 09:50Z 确认（“确认”）：kimi 8.75、qwen 2.8、deepseek 0.8（`round_final_score.json` 状态 USER_CONFIRMED_ADJUDICATIONS）。

## 现状

- 规则：`rules_drafts/manual_v1`，9 条 Requirement、98 条证据，用户 2026-12-22 09:11Z 冻结。模块上限（用户确认）：M1 页面背景、排列与静止 1.0，M2 投影 0.5，M3 横幅 8.5。
- 本目录的 input.json、ground_truth.html、rules_drafts 是案例目录的原样副本（不含 consistency_review.md）。
- 发布包只有 `runtime/release_candidate_01.json`（RUNNABLE_CANDIDATE）。GT 门禁全过，但 GT 自测按用户要求只在 1 元内调用 Judge，其余 75 条由 Claude 判，运行记录仍是 PARTIAL，所以 validation_01 和 release_ready_01 没有写。
- 得分在 `round_final_score.json`（由 `adjudicate_round_score.py` 算出），报告在 `../评测报告.md`。

## 时间顺序（UTC，2026-12-22）

| 时间 | 事件 |
|---|---|
| 09:11 | 用户：“可以，请你继续进行完整的自动化评测流程”，GT 自测最多 1 元，其余由 Claude 判；每份输出 Judge 3 元；注意提示词冗余 |
| 09:12:31 | 规则冻结提交（`RULES_WRITTEN_UTC`） |
| 09:16 | 用户（另一任务转来）：“每份输出评测额度3元，不是生成额度” |
| 09:19 | 三个模型生成（批次 `generation/case-252_3models_non_thinking_20261222_01`），全部 COMPLETE、finish=stop |
| 09:19–09:31 | GT、deepseek、kimi、qwen 依次跑 Judge（共用一把执行锁，不能并行） |
| 09:36 | 用户（经主对话转来）：“每份案例输出的生成额度为2元”；本案例三份生成各 0.08–0.19 元，都在额度内 |

## 准备内容

- **采集**：wide 1280×640（主视口）、wide_xl 1920×1080（只看大小不变）、narrow 375×667（手机竖屏）；DR-01 截 dr_still_0 与 dr_still_2s，并在三条横幅上悬停、点击。
- **程序判定**（`preparation/case_program_proofs.py`，8 条）：SR-01.C1 浅灰底（232–252，纯白 ≥254 FAIL）、C5 水平居中（≤0.03 PASS、≥0.12 FAIL）、C8 1280→1920 大小不变、C10 1280 宽时宽度占比（0.5–0.7 PASS，≤0.38 或 ≥0.85 FAIL，贴两边 FAIL）、C11 可滚动且底部留空、SR-08.C16 窄屏无横向滚动、DR-01.C1/C2 静止与悬停点击无变化（≤0.0005 PASS，≥0.01 FAIL）。拿不准交给 Judge。
- **定向测试**（`test_program_proofs.py`，0 API）：GT 全过，合成变体符合预期。
- **Judge 配置**：qwen3.8-max，关推理。冗余控制：每个静态状态只发整页图和一张 2 倍内容放大图（`light_document_context_only`、`case_content_zoom`），不发伪采集图（`include_capture_pseudo=false`），每条一句理由（`light_severity_single_reason=true`）。
- **预算**：GT Judge 上限 1 元，每份输出 Judge 上限 3 元，生成另计（每份 2 元以内），不设总额。

## 费用（元）

| 项目 | 费用 |
|---|---:|
| 生成 kimi-k3 / qwen3.8-max / deepseek-v4-pro-0813（各限 2） | 0.192 / 0.081 / 0.119 |
| Judge GT（上限 1） | 0.261（2 次调用） |
| Judge kimi-k3 / qwen3.8-max / deepseek（上限各 3） | 1.239 / 0.979 / 1.349 |
| 合计 | 约 4.22 |

## Judge 运行

| 主体 | PASS / FAIL / UNRESOLVED | 门禁 |
|---|---|---|
| GT | 23 / 0 / 75 | 全过 |
| kimi-k3 | 94 / 4 / 0 | 全过 |
| qwen3.8-max | 89 / 2 / 7 | 全过 |
| deepseek-v4-pro-0813 | 81 / 8 / 9 | 全过 |

GT 第二批调用的预留（约 0.56–0.75 元）会超过 1 元上限，运行停在 23 条；qwen、deepseek 的未决条件来自预留超批次限额被跳过的批次。

## GT 剩余 75 条

由 Claude 按 GT 源码和 1280 / 1920 / 375 截图判，全部 PASS，每条理由写在 `adjudicate_round_score.py` 的 GT_BASIS（按 Requirement 归类）。

## 复核

依据：输出源码，自渲染的 1280 / 1920 / 375 截图（2 倍），横幅左段放大图，以及文字的计算样式（字号、行高、缩进）。Judge 明显偏松：qwen 窄屏横幅塌陷、deepseek 宽屏方头和斜边方向反了、窄屏文字消失都判了 PASS。改判见 `adjudicate_round_score.py` 的 ADJ 和报告。

规则：一个事实只扣一次，其余记 DUPLICATE；上游已确认缺失时，下游条件按依赖政策记轻档 0.25（同 case-244）。

## 二次复核

用户 09:41Z：“再复核一遍”。逐条重看三份输出，改了 5 处、12 条条件（见报告“二次复核”一节）：kimi 8.5→8.75、qwen 1.5→2.8、deepseek 0.5→0.8。首轮结果留在 `round_final_score_pass1.json`。

## 未完成

无。
