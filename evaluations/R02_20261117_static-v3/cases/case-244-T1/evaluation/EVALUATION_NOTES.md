# case-244 R02 评测记录

执行：Claude，2026-12-22。规则冻结后做 GT 自测、三模型生成与 Judge 接口评测，再由 Claude 复核改判。用户 12-22 09:12Z 确认初次复核（qwen 8.0、kimi 6.45、deepseek 2.65）；09:22Z 要求再复核一遍、避免判松判紧，二次复核改 kimi SR-01.C5 为 FAIL，并按出错成员数改 7 处档内段，09:30Z 用户“按方案改”。最终 qwen 7.4、kimi 5.1、deepseek 2.3（`round_final_score.json` 状态 USER_CONFIRMED_ADJUDICATIONS）。

## 现状

- 规则：`rules_drafts/manual_v1`，5 条 Requirement、27 条证据，用户 2026-12-22 08:34Z 冻结。模块上限（用户确认）：M1 页面与背景 1.5，M2 五环 8.5。
- 本目录的 input.json、ground_truth.html、rules_drafts 是案例目录的原样副本。
- 发布包只有 `runtime/release_candidate_01.json`（RUNNABLE_CANDIDATE）。GT 门禁 G4 不过（见下），按用户决定照现状记录，validation_01 和 release_ready_01 不写。
- 得分在 `round_final_score.json`，报告在 `../评测报告.md`。

## 时间顺序（UTC，2026-12-22）

| 时间 | 事件 |
|---|---|
| 08:34 | 用户冻结规则；08:36:49 为 `RULES_WRITTEN_UTC` |
| 08:55 | 用户（case-245 任务）：“现在开始没有总额，只有GT自测和单份输出评测花费” |
| 08:56 | 用户：三份输出由 Judge 接口判 |
| 08:5x | 三个模型生成（批次 `generation/case-244_3models_non_thinking_20261222_01`），全部 COMPLETE、finish=stop |
| 08:58–09:03 | GT、kimi、qwen、deepseek 依次跑 Judge |

## 准备内容

- **采集**：wide 1280×800（主视口）、wider 1600×900（只看大小不变）、narrow 500×800（窄屏缩放）；DR-01 截 dr_still_0 与 dr_still_2s。GT 的 body 高度为 0，悬停和点击没有可用的指针区域，改由程序探针在 (640,220)、(515,330)、(765,330) 悬停、点击前两个点。
- **程序判定**（`preparation/case_program_proofs.py`）：SR-01.C1 白底，C3 水平居中（偏移 ≤0.03 PASS、≥0.12 FAIL），C5 1280 宽时宽度占比（0.48–0.72 PASS，≤0.38 或 ≥0.92 FAIL），C6 1280→1600 大小不变，C7 500 宽不溢出，DR-01.C1 变化比例（≤0.0005 PASS，≥0.01 FAIL）。拿不准交给 Judge。
- **定向测试**（`test_program_proofs.py`，0 API）：GT 全过，变体符合预期，结果在 `technical_tests_program_proofs.json`。
- **Judge 配置**：qwen3.8-max，关推理，legacy 凭据。冗余控制：每个静态状态只发整页图和 2 倍内容放大图（`light_document_context_only`、`case_content_zoom`），不发伪采集图，每条一句理由；`light_multistate_crop_only` 关掉（GT body 高度为 0，裁图会只剩一条线）。
- **预算**：GT 上限 1 元，每份输出上限 3 元，不设总额（用户 08:55Z）。

## 费用（元）

| 项目 | 费用 |
|---|---:|
| 生成 kimi-k3 / qwen3.8-max / deepseek-v4-pro-0813 | 0.130 / 0.040 / 0.168 |
| Judge GT（上限 1） | 0.333 |
| Judge kimi-k3 / qwen3.8-max / deepseek（上限各 3） | 0.322 / 0.225 / 0.286 |
| 合计 | 约 1.50 |

## Judge 运行

| 主体 | PASS / FAIL / UNRESOLVED | 程序判 | 门禁 |
|---|---|---:|---|
| GT | 25 / 2 / 0 | 6 | G4 FAIL |
| kimi-k3 | 21 / 5 / 1 | 5 | 全过 |
| qwen3.8-max | 25 / 2 / 0 | 5 | 全过 |
| deepseek-v4-pro-0813 | 9 / 18 / 0 | 6 | G4 FAIL |

## GT 门禁 G4

冻结的 GT 保留了源文件里嵌套的 `<html><head><body>` 骨架，G4 判“不是一个完整 HTML 文档”。用户 12-22 09:11Z 定：“照现状记录： 和 case-237 一样，不写 release_ready_01。” GT 不改，validation_01、release_ready_01 不写。

## 复核

依据：输出源码，自渲染的 1280 / 1600 / 500 截图，以及八个交点的逐个裁图取色（哪个颜色在上）。改判见 `adjudicate_round_score.py` 的 ADJ 和报告。

## 未完成

无。
