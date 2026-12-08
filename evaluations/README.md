# 评测轮次

每轮评测一个文件夹，这一轮用到和产生的文件都在里面：输入、生成记录、模型输出、准备产物、发布包、运行记录和汇总。`cases/` 只存数据源（source、GT、当前 input 与规则、`versions/` 旧版）。

## 轮次一览

| 轮次 | 日期 | 范围 | 目的 | 状态 |
|---|---|---|---|---|
| [R01_20261020_48x8](R01_20261020_48x8/ROUND.md) | 2026-10-20 至 10-28 | 48 例 × 8 模型 | v6 口径的首批多模型评测；2026-11-03 从 `cases/`、`calibration/` 整体移入 | STOPPED，未出正式分，材料用于优化自动化流程 |
| （历史）更早的小规模评测 | 2026-08 至 10 | — | pilot18 / pilot56 / 临时评分 / DEC-030 实验 | 已归档，见 [small_scale_evals](../archive/small_scale_evals/README.md) |

新轮次从 R02 起编号，建好后在上表追加一行。

## 一轮的结构

```
R02_20261110_<简称>/
  ROUND.md                          目的、范围、相对上一轮改了什么、当前状态
  round.json                        案例与模型、计分政策、Prompt、Judge 模板、各案例发布包
  config/                           本轮统一的 judge_config.json、runtime_config.json 模板
  generation/prompt.txt             生成 Prompt
  generation/usage/usage_records_<模型>/       逐次调用的 token 与费用
  generation/responses/usage_records_<模型>/   原始 API 响应
  cases/case-NNN-TX/
    input.json、ground_truth.html、FREEZE*.json、rules_drafts/manual_vN/   本轮用的输入和规则（复制）
    evaluation/preparation/         准备产物（从上一轮复制编写脚本，路径已改到本轮）
    evaluation/runtime/             runtime 配置、releases/、runs/<model>_NN/
    outputs/<model>.html            选用的模型输出
    outputs/<model>.subject.json    该输出的 subject manifest（绑定本轮发布包）
    outputs/_attempts/              截断、重试、修复等未选用的尝试
  results/                          分数表、汇总、图表、审计
```

准备和运行目录放在案例目录之下，是因为发布包校验要求二者位于案例目录内，准备脚本也按“准备目录上两级是案例目录”定位。

同一案例有多个准备或运行版本时，最终版本用 `preparation/`、`runtime/`，其他版本加后缀 `preparation__<名>/`、`runtime__<名>/`。发布包、运行目录等文件的命名见[仓库结构与命名规范](../docs/repository_layout.md)。

## 通用与案例范围

新轮次采用[输出契约 v2](../docs/output_contract_v2.md)。config/ 只放本轮公共政策与 Judge；每题的 input、GT、规则、采样和绑定都放该题目录。首例不决定整轮案例清单，后续可在同轮增加案例。当前新版执行政策尚待运行器接入，不把规则草稿或目录建立视为可评分。

## 规则

1. **建轮用脚本。** `scripts/evaluation_rounds/make_round.py --from-round <上一轮>` 建立目录，复制 input、GT、规则和上一轮的准备脚本，并把脚本里的路径改到新轮。
2. **轮次可以继续修改。** 补材料、修脚本、重跑都直接在本轮做；想留一个对比点时才开新轮。
3. **先冻结，后生成。** 案例的发布包登记到 `round.json` 的 `cases.<case>.release` 之后，生成脚本才会在 `--round` 模式下调用 API；看到输出后不为调分改规则（AGENTS 硬规则）。
4. **同一轮用同一种 Judge。** Judge 模板只来自本轮 `config/`。
