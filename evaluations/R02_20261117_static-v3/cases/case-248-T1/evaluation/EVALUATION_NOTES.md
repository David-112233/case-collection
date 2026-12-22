# case-248 评测记录（R02，2026-12-22）

## 时间线（UTC）

| 时间 | 事件 |
|---|---|
| 08:49 | 用户：“好，开始进行完整的自动化评测流程。注意：1. GT自测环节花费不超过1元。如果超过，你就亲自担任Judge，完成剩余条件和判档。被测模型输出还是要由API来评测。2. 注意之前探讨过的提示词冗余问题” |
| 08:55–08:56 | 用户：“现在开始没有总额，只有单份输出评测花费和GT自测花费”（每份输出 3 元，见 245 的原话） |
| 09:00:59 | 冻结提交 b9743ac（规则 manual_v1 最后一次改动），即 `RULES_WRITTEN_UTC`；台账 frozen |
| 09:10:37 | 三个模型的生成请求同时发出（晚于冻结），09:11:07–09:11:29 全部 COMPLETE、finish=stop |
| 09:19–09:28 | release_candidate_01；GT、kimi、qwen、deepseek 依次跑 Judge |

## 准备内容

照 case-244（再往前是 case-236）改写，脚本在 `preparation/`。
- **采集**：静态视口 wide 1280×800、narrow 375×812（narrow 只用于 SR-01.C10/C12/C13）。DR-01 是动作序列：载入截图、静置 2 秒再截图；悬停和点击只由程序探针做。
- **程序判定**（`case_program_proofs.py`、`case_page_facts.py`，10 条）：背景色（SR-01.C1）、大小不随宽度变（C10）、上下滚动（C11，用滚轮）、横向滚动（C13，用滚轮）、原图替代文字逐字（SR-02.C3）、原图等宽（C4）、原图与纸上图片的比例（SR-02.C5、SR-03.C9）、静止（DR-01.C1）、无交互（DR-01.C2；页面自己在动时交给 Judge，免得同一动画扣两次）。只用截图、滚动位置和通用的 document.images，不用模型的选择器或类名；拿不准一律交给 Judge。
- **定向测试**（`test_program_proofs.py`，0 API，不读模型输出）：GT 全过，15 种合成变体都符合预期，结果在 `technical_tests_program_proofs.json`。
- **Judge 配置**：qwen3.8-max，关推理，legacy 凭据（`scripts/.env`）。
  - 冗余控制（用户要求）：每个静态状态只发一张整页图和一张 2 倍内容放大图（`light_document_context_only`、`case_content_zoom`），不发伪采集图（`include_capture_pseudo` false），每条只要一句理由（`light_severity_single_reason`），DR-01 两个状态各发一张视口裁图（`light_multistate_crop_only`）。固定 4 批（16、16、16、14 条），程序判掉的条件运行时不再送 Judge。
  - 判档：`continuous-band/1.0`，FAIL 时同一次调用给出档内值。
- **预算**：`run_paid_evaluation.py` 的上限 GT 1 元、每个模型 3 元，不设总额。每次调用先预留约 0.5–0.8 元，GT 判完第一批后再预留会超过 1 元，于是停下，剩下的 41 条由 Claude 判（`agent_judge_gt/`）。

## 生成

批次 `generation/case-248_3models_non_thinking_20261222_01`，max_tokens 16384，关推理，不重试。kimi 0.381、qwen 0.109、deepseek 0.118 元。

## Judge 运行

| 主体 | PASS / FAIL / UNRESOLVED | 调用 | 费用（元） |
|---|---|---:|---:|
| GT | 21 / 0 / 41 | 2 | 0.283 |
| kimi-k3 | 61 / 1 / 0 | 7 | 1.145 |
| qwen3.8-max | 52 / 10 / 0 | 7 | 1.045 |
| deepseek-v4-pro-0813 | 46 / 15 / 1 | 8 | 0.900 |

## 发现

- qwen 与 deepseek 都画了单独的暗橙色阴影带，但颜色淡（叠在背景上只差 20–35 个色阶），Judge 在整页图和 2 倍放大图上都说“只有灰色投影”，一条漏看连带 SR-08 八条全判 FAIL（依赖政策上下游都 FAIL），M3 直接扣到 0。复核改判见评测报告。
- qwen 的 SR-01.C12 Judge 漏看了窄屏左侧被截，deepseek 同一现象判对了。
- qwen3.8-max 同时是 Judge 模型，qwen 这一份是它评自己的输出。
