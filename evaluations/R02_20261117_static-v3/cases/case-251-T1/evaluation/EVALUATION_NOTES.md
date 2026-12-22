# case-251 R02 评测记录

执行：Claude，2026-12-22。规则冻结后做 GT 自测、三模型生成与 Judge 接口评测，再由 Claude 补判和复核改判。用户 12-22 09:56Z 确认第二遍复核的改判和得分（“确认”）：kimi 7.2、qwen 6.55、deepseek 5.5（`round_final_score.json` 状态 USER_CONFIRMED_ADJUDICATIONS）。

## 现状

- 规则：`rules_drafts/manual_v1`，9 条 Requirement、120 条证据（静态 117、动态 3），用户 2026-12-22 09:14Z 冻结。模块上限（用户定）：M1 页面、版式与动效 1.5（SR-01、SR-02、DR-01），M2 卡片 8.5（SR-03 至 SR-08）。
- 本目录的 input.json、ground_truth.html、rules_drafts 是案例目录的原样副本；旧版准备文件在 `preparation/pre-dec054/`。
- 发布包：`runtime/release_candidate_01.json`（GT、kimi、qwen 首轮、deepseek 首轮），`release_candidate_02.json`（加 `--evidence-file` 与 `_retryNN` 运行目录，去掉总额；deepseek 重跑、qwen 补判），`release_candidate_03.json`（同一 bundle，deepseek 补判）。都是 RUNNABLE_CANDIDATE。
- 得分在 `round_final_score.json`，报告在 `../评测报告.md`。

## 时间顺序（UTC，2026-12-22）

| 时间 | 事件 |
|---|---|
| 09:14 | 用户冻结规则并要求完整自动化评测：“GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元”；“每份输出评测额度3元，不是生成额度” |
| 09:15:15 | `RULES_WRITTEN_UTC`（冻结提交 e61cd80） |
| 09:26–09:28 | 三个模型生成（批次 `generation/case-251_3models_non_thinking_20261222_01`），全部 COMPLETE |
| 09:27–09:28 | GT 自测：接口判 2 批后，下一批预留会超过 1 元，停发 |
| 09:29–09:34 | kimi 跑完 |
| 09:36:41 | qwen 首轮第 5 批接口回 HTTP 400，运行停下 |
| 09:36 | 用户（经主对话转达）：“每份案例输出的生成额度为2元”；本案三份生成 0.36 / 0.22 / 0.16 元，都在额度内 |
| 09:37:35 | deepseek 首轮第 1 批回 HTTP 400 |
| 09:39:45 | deepseek 重跑（retry02），第 1 批再次 400（内容与首轮相同） |
| 09:40–09:42 | qwen 补判（retry02，只送没有答案的 84 条），到额度停发 |
| 09:44–09:46 | deepseek 补判（retry03，跳过第 1 批，送其余 104 条），到额度停发 |

## 准备内容

- **采集**：wide 1280×900（主视口）、xwide 1920×1080（宽度不变）、narrow 500×800、phone 375×667、wide_short 1280×640（滚到底）、bp_wide 700×900 与 bp_narrow 600×900（断点）；DR-01 截 dr_still_0 与 dr_still_2s。
- **程序判定**（`preparation/case_program_proofs.py`，探针 `case_page_facts.py`）：SR-01.C1 背景照片来自题目地址并已加载，SR-01.C5 KoHo 已加载且覆盖 ≥90% 文字，SR-02.C9 1280/500/375 三个宽度都不能横向滚动，DR-01.C1–C3 静置、悬停点击、改变窗口宽度时画面不动（变化比例 ≤0.0005 PASS，≥0.01 FAIL）。拿不准交给 Judge。
- **定向测试**（`test_program_proofs.py`，0 API）：GT 六条全过；去掉 KoHo、横向溢出、静置脉动、悬停放大、改宽过渡、去掉照片六种变体都按预期 FAIL，结果在 `technical_tests_program_proofs.json`。
- **Judge 配置与提示词冗余控制**：qwen3.8-max，关推理，legacy 凭据。每个静态状态只发整页图（`light_document_context_only`），宽屏另发卡片列的 2 倍放大图（`case_content_zoom`，背景是照片，像素找内容框会把整页当内容，所以改成固定居中 720px 带），多状态条件只发裁图（`light_multistate_crop_only`），不发伪采集图（`include_capture_pseudo` 关），判档每条一句理由（`light_severity_single_reason`）。每批约 10 条、2 张图，平均提示约 9.5k token。
- **预算**：GT 上限 1 元，每份输出的 Judge 评测上限 3 元，不设总额；生成另计（每份 2 元额度）。

## 费用（元）

| 项目 | 已结算 | 400 占用（未结算） |
|---|---:|---:|
| 生成 kimi-k3 / qwen3.8-max / deepseek-v4-pro-0813 | 0.360 / 0.218 / 0.163（合计 0.741） | — |
| Judge GT（上限 1） | 0.268 | 0 |
| Judge kimi-k3（上限 3） | 2.171 | 0 |
| Judge qwen3.8-max（上限 3） | 1.118 | 0.762 |
| Judge deepseek-v4-pro-0813（上限 3） | 0.863 | 1.501 |

接口回 400 的请求通常不计费，但账本按规则把预留额保持占用，所以 qwen、deepseek 能用的额度少了；已结算合计约 5.16 元（生成 0.74 + Judge 4.42）。

## Judge 运行（合并各轮后）

| 主体 | 运行 | PASS / FAIL / 无答案 | 程序判 | 门禁 |
|---|---|---|---:|---|
| GT | GT | 20 / 0 / 100 | 6 | 全过 |
| kimi-k3 | kimi-k3 | 114 / 6 / 0 | 6 | 全过 |
| qwen3.8-max | 首轮 + retry02 | 78 / 12 / 30 | 6 | 全过 |
| deepseek-v4-pro-0813 | 首轮 + retry02 + retry03 | 71 / 2 / 47 | 6 | 全过 |

补判清单：`preparation/supplement_qwen3.8-max.json`（84 条，首轮中只有本地占位结果的条件；Judge 自己答了 UNRESOLVED 的 3 条不重发），`preparation/supplement_deepseek-v4-pro-0813.json`（104 条，除第 1 批外的全部 Judge 条件）。合并规则：后一轮的答案替换前一轮的占位，Judge 自己的答案不被占位替换（`adjudicate_round_score.py` 的 `merged()`）。

## Claude 判与复核

- **没有答案的条件**由 Claude 判：GT 100 条全过；qwen 30 条、deepseek 44 条判 PASS（依据写在 `round_final_score.json` 的 `agent_judged`），deepseek 另有 3 条判 FAIL（见 ADJ）。
- **复核**依据：输出源码；七种视口的整页截图和 1280×640、375×667 滚到底的视口截图；1280×900 卡片列 2 倍放大图；浏览器里读到的字号、字重和位置。改判见 `adjudicate_round_score.py` 的 ADJ 和报告。
- **第二遍复核**（用户 09:52Z：“再复核一遍”）：120 条全部重看，规则同 case-243 第二遍（看不见不扣、确认缺失才连带、同一事实扣一次）。SR-05.C10/C11 三份都由依赖 FAIL 0.25 改为记 0（三角形存在、只是位置错，已在 C9 扣）；deepseek 新增 SR-04.C3 投影正对下方、SR-05.C13 色块斜边无阴影各 0.25，SR-06.C15 并入 SR-07.C9（0.25 → 0.5）。建议分 kimi 7.2、qwen 6.55、deepseek 5.5（第一遍 6.7 / 6.05 / 5.5）。
- **kimi 两条 FAIL 来自截图假象**：body 背景 `fixed` + `cover`，整页截图在 640 高以下画出照片底部的黑色署名条和一段浅色空白；真实滚到底时没有，改判 PASS。

## 未完成

无。用户 09:56Z 确认后，状态已改为 USER_CONFIRMED_ADJUDICATIONS，案例阶段改为 reported。
