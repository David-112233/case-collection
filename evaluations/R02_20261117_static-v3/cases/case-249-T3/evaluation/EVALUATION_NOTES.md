# case-249 R02 评测记录

执行：Claude，2026-12-22。规则冻结后生成、GT 自测、Judge 接口评测，再由 Claude 复核改判。得分已由用户确认（`round_final_score.json` 状态 USER_CONFIRMED_ADJUDICATIONS）。

## 现状

- 规则：`rules_drafts/manual_v1`，17 条 Requirement、184 条证据，用户 09:07Z 冻结（“可以，请你继续进行完整的自动化评测流程……”）。模块上限：页面与背景 0.5、投影 1、随身听 8.5。
- 本目录的 input.json、ground_truth.html、rules_drafts 是案例目录的原样副本。
- 发布包：release_candidate_01（GT、kimi 第一轮）、_02（定位脚本修正后，qwen、deepseek 和补判）、_03（按“没计费”处理计费未知后补判）。门禁 GT 与三份输出全过。

## 时间顺序（UTC）

| 时间 | 事件 |
|---|---|
| 09:07 | 用户冻结规则并要求完整自动化评测（GT ≤1 元，每份输出 Judge ≤3 元，注意提示词冗余） |
| 09:08–09:10 | 三模型生成（`generation/case-249_3models_non_thinking_20261222_01`），均 COMPLETE，1.138 元 |
| 09:24 | 评测准备与 release_candidate_01（未读模型输出） |
| 09:25 | GT 自测，接口 0.49 元判 32 条，程序判 6 条；其余 146 条 Claude 判（`agent_judge_gt/`），184 条全过 |
| 09:28–09:33 | kimi 第一轮：动作序列点不到播放键（定位脚本把 SVG 图形排除了）；运行中修改定位脚本导致 21 条请求未发、收尾校验失败；已发请求的 128 条结果有效 |
| 09:34 | 定位脚本修正（SVG 图形也作候选，其余不变；GT 点击点不变），release_candidate_02 |
| 09:36 | 接口故障：qwen、deepseek、kimi 补判各一次请求计费未知，按规则停下问用户 |
| 09:39 | 用户：“只补判没判完的” |
| 09:51 | 用户（case-254，同一次故障）：“按没计费，继续接口判”；本案例同样处理，release_candidate_03 |
| 09:55–10:05 | qwen、kimi 补判至每份 3 元额度；剩下的由 Claude 判 |

## 准备内容

- **采证**：1280×800 默认（整页图）、500×800 窄屏（整页图）、动作序列（载入、静置 2 秒、点播放键、1 秒、静置 2 秒、再点、1 秒）。
- **播放键定位**（`preparation/locators/template.js.txt`）：先找名字里写着 play 键的元素，再找指针光标，再找 button/onclick；多个候选时取最瘦长的且要比第二名瘦长 1.5 倍以上；找不到记评测缺口（UNRESOLVED），不判模型失败。
- **2 倍细节图**（规则 measure_policy.detail_crops）：`detail_render.py` 以 device scale 2 另行渲染同一文件，按相同步骤到默认、播放、复原状态，截取固定区域（视口 32%–66% × 14%–90%）。
- **程序判定**（`case_program_proofs.py`、`case_page_facts.py`）：SR-01.C3 不滚动；DR-01.C1 两种状态静止；C2 拖动不转；C3 无声音；C4 约 100 ms 内切换完；DR-02.C1 反复切换。拿不准交给 Judge。离线测试（GT 与 7 个人造变体）结果在 `preparation/technical_tests_program_proofs.json`。
- **冗余控制**：每个静态状态只发一张整页图，默认、播放、复原状态各加一张 2 倍细节图，窄屏和程序判定条件不加；动作序列状态各发一张视口裁图；每条一句理由。
- **预算**：GT 上限 1 元，每份输出 Judge 上限 3 元，生成另计（每份 2 元以内）。

## 费用（元）

生成 1.138；Judge GT 0.490，kimi 2.108，qwen 2.093，deepseek 1.684；合计约 7.51。三次计费未知的请求按用户的话计 0 元，账本行保留。

## 复核

依据：输出源码，1280×800 与 500×800 截图，探针保存的默认/播放/复原截图，2 倍细节图，按住拖动的截图。原则：同一事实只扣一次；上游确认缺失时下游按依赖规则 FAIL 0.25；看不清的不扣；kimi 和 qwen 整台镜像只在 SR-03.C4 扣，部件按镜像后的结构判。改判见 `adjudicate_round_score.py` 的 ADJ 和 `../评测报告.md`。

## 未完成

- 无。

## 第二遍复核（用户 10:04Z “再复核一遍”）

用户 10:11Z “确认”第二遍得分（kimi 1.95、qwen 0.5、deepseek 0）。逐条重看 184 条，对照新截的默认、窄屏、播放、复原图和源码。改判写在 `adjudicate_round_score.py` 的 ADJ2（覆盖第一遍同条）。kimi 4.7 → 1.95；qwen 0.5、deepseek 0 不变（随身听模块扣分远超上限，投影各条改为同一事实只扣一次）。
