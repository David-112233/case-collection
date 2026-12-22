# case-250 R02 评测记录

执行：Claude，2026-12-22。规则冻结后做 GT 自测、三模型生成与 Judge 接口评测，再由 Claude 复核改判。用户 12-22 10:08Z 确认第二遍复核的改判和得分（“确认”）：kimi 6.95、qwen 7.2、deepseek 3.15（`round_final_score.json` 状态 USER_CONFIRMED_ADJUDICATIONS）。

## 现状

- 规则：`rules_drafts/manual_v1`，12 条 Requirement、122 条证据，用户 2026-12-22 09:13Z 冻结（main 888de57，提交时间 09:14:25 为 `RULES_WRITTEN_UTC`）。模块上限（用户原话“页面2 投影1 横幅7”）：M1 2，M2 1，M3 7。
- 本目录的 input.json、ground_truth.html、rules_drafts 是案例目录的原样副本；旧的 preparation 脚本移到 `preparation/pre-dec054/`。
- 发布包 `runtime/release_candidate_01.json`（RUNNABLE_CANDIDATE）。GT 门禁全过。
- 得分在 `round_final_score.json`，报告在 `../评测报告.md`。

## 时间顺序（UTC，2026-12-22）

| 时间 | 事件 |
|---|---|
| 09:13 | 用户：“可以，请你继续进行完整的自动化评测流程……GT自测最多花费1元……每份输出评测额度3元……注意之前探讨过的提示词冗余问题” |
| 09:14–09:16 | 三个模型关推理生成（`generation/case-250_3models_non_thinking_20261222_01`），全部 COMPLETE、finish=stop |
| 09:34–09:36 | GT Judge：前 3 批成功，第 4 批接口 400，运行停止 |
| 09:36 | 用户（经主对话）：每份输出生成额度 2 元；三份生成都在额度内 |
| 09:37–09:39 | 三个模型首轮：第 1 批都遭接口 400 拒绝，运行停止（同时段 case-249、254 也遇到 400） |
| 09:4x–09:5x | 三个模型重跑（`*_retry02`）成功 |

## 准备内容

- **采集**：七个视口（见报告），DR-01 截 idle 和悬停/点击。全部截图用 SwiftShader 软件渲染（`preparation/swiftshader_launch.py`），否则 GT 的 3D 变换会裁掉标题图标。
- **程序判定**（`preparation/case_program_proofs.py`，探针 `case_page_facts.py`）：SR-01.C1 白底，C3 六个宽度不能左右滚，C4 1280×900 一屏，C5 1280×640 放得下或能滚到底，SR-02.C8 水平居中，SR-05.C15 1280 与 1920 同大，SR-11.C1 400 宽占满，DR-01.C1/C2 悬停点击与静止。拿不准交给 Judge。
- **定向测试**（`test_program_proofs.py`，0 API）：GT 全过，12 种合成变体都按预期判错，结果在 `technical_tests_program_proofs.json`。
- **Judge 配置**：qwen3.8-max，关推理，legacy 凭据。提示词冗余控制（同 case-236/243/244）：每个静态状态只发整页图和 2 倍内容放大图（`light_document_context_only`、`case_content_zoom`），不发伪采集图（`include_capture_pseudo` false），每条一句理由（`light_severity_single_reason`）。
- **预算**：GT 上限 1 元，每份输出上限 3 元，不设总额。

## 费用（元）

| 项目 | 已结算 | 计费未知（预留） |
|---|---:|---:|
| 生成 kimi-k3 / qwen3.8-max / deepseek | 0.312 / 0.121 / 0.117 | 0 |
| Judge GT | 0.404 | 0.586 |
| Judge kimi-k3（首轮 + retry02） | 1.332 | 0.714 |
| Judge qwen3.8-max（首轮 + retry02） | 1.601 | 0.731 |
| Judge deepseek（首轮 + retry02） | 1.493 | 0.724 |

计费未知的 4 次都是接口返回 HTTP 400 的请求，可能没有计费；按预留占着额度。

## Judge 运行（计分用的一次）

| 主体 | 运行目录 | PASS / FAIL / UNRESOLVED | 门禁 |
|---|---|---|---|
| GT | GT | 32 / 0 / 90 | 全过 |
| kimi-k3 | kimi-k3_retry02 | 85 / 1 / 36 | 全过 |
| qwen3.8-max | qwen3.8-max_retry02 | 118 / 4 / 0 | 全过 |
| deepseek-v4-pro-0813 | deepseek-v4-pro-0813_retry02 | 105 / 11 / 6 | 全过 |

## 复核

依据：输出源码，Claude 自渲染的七种宽度截图（SwiftShader）。改判见 `adjudicate_round_score.py` 的 ADJ 和报告。未判完的条件（GT 90、kimi 35、deepseek 6）由 Claude 判，全部 PASS，名单在 `round_final_score.json` 的 `agent_judged_pass`。

## 第二遍复核

用户 10:05Z：“再复核一遍”。重看三份输出的全部 122 条（含判通过的），用 DOM 量各宽度下的位置和字号。放宽 2 条（kimi SR-04.C11、qwen SR-05.C11），其余保留；得分 kimi 6.95、qwen 6.95→7.2、deepseek 3.15。

## 未完成

无。
