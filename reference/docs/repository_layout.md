# 仓库结构与命名规范

新建文件前先查本文件：放在哪个目录、怎么命名。评测轮次的操作步骤见[评测流程 v6 第七节](evaluation_pipeline_v6.md)，轮次规则见 [evaluations/README](../../evaluations/README.md)。2026-11-02 至 11-03 的结构调整过程见重建记录。

## 顶层目录

| 目录 | 放什么 | 不放什么 |
|---|---|---|
| `自动化评测流程优化/` | 用户2026-11-03指定的优化专题目录：分析资料、流程图、修改说明、专用脚本及case-004成本实验 | 通用评测器与原始案例源文件仍在原职责目录；旧R01脚本/实验入口以目录联接兼容 |
| `cases/` | 每个案例的数据源：来源代码、GT、当前 input 与规则、旧版本、input 改造记录 | 模型输出、准备产物、运行记录、分数 |
| `evaluations/` | 评测轮次，每轮一个文件夹，含本轮的输入副本、生成记录、模型输出、准备、发布包、运行和汇总 | 跨轮次通用的代码 |
| `scripts/` | 按流水线阶段分子目录的代码 | 某一轮专用的一次性脚本（放进该轮） |
| `tests/` | 跨模块测试 | — |
| `docs/` | 现行规范与研究笔记 | 历史版本（放 `archive/`） |
| `project_state/` | 任务板、决策、交接、独立审查 | 评测产物 |
| `data_intake/` | 新案例采集批次的中间材料 | 已建成的案例 |
| `calibration/` | 不属于任何轮次的校准材料：选题清单、input 改造总结、外观评分草稿 | 某一轮的结果（放进该轮 `results/`） |
| `archive/` | 只供查阅的历史材料：旧评分链、旧流程文件、48×8 之前的小规模评测 | 新评分要用的东西 |
| `tmp/` | 测试和脚本的临时目录（如 `tmp/audit_repository_tests/`），可随时清空 | 任何需要保留的结果 |
| `待办事项/` | 用户个人的汇报材料和草稿 | 流水线依赖的文件 |

根目录只放入口和配置：`AGENTS.md`、`CLAUDE.md`、`README.md`、`TASK_DEFINITION_v5_2_synced.md`、`requirements.txt`、`.gitignore`、`audit-repo.ps1`。`/outputs/`、`/results/` 被 `.gitignore` 忽略，只作本机临时输出。

## 通用文件与案例文件

按[输出契约 v2](output_contract_v2.md)区分职责：通用政策/模板不含首例业务条件；案例规则留在各自 cases 目录；轮次共用配置放 config，各案例准备/运行放轮次内自己的案例目录。轮次简称使用本轮主题而非首个案例名，后续案例可加入同一轮。新版本引用 output_prompt_v2 与 evaluation_policy_v2，旧版文件保留历史用途。

## 通用命名规则

- 日期写 `YYYYMMDD`，如 `20261103`；只在文件名里出现一次。
- 版本写 `v<N>`，如 `v2`；同一版本内的序号写两位 `NN`，如 `01`、`02`。
- 模型名用生成脚本的模型 id，小写、连字符，如 `deepseek-v4-pro-0813`、`qwen3.8-max`、`kimi-k3`、`glm-5.3`。
- 案例目录固定为 `case-NNN-TX`：三位编号加机制类型 T1—T6。
- 会被程序读取的文件（脚本、配置、JSON、模型输出）只用 ASCII 文件名；说明文档可以用中文名。
- 不要在名字里叠加多个限定词（如 `v2_scoring_20261020_expand_r3`）。版本放在目录层级里，重试放在序号里。

## 案例目录 `cases/case-NNN-TX/`

```
case-NNN-TX/
  input.json                    当前 input
  input_full.json               完整版 input，规则的依据（新案例）
  input_condense.md             完整版到最终版的删句与改写对照（新案例）
  ground_truth.html             当前 GT
  README.md                     来源与说明（可选）
  source.*、compiled.*、source_original.html     来源代码（扩展名按原项目）
  metadata.json、classification.json、sanitization_report.json、LICENSE.source.txt、INTAKE_SNAPSHOT.json
  FREEZE_v<N>.json              第 N 版冻结记录（v1 时期为 FREEZE.json）
  rules_drafts/manual_v<N>/eval_rules.json      第 N 版审核过的规则
  versions/v<N>/                旧版本的 input、GT、规则，原样保留
  input_problem.md              input 问题清单
  input_revision_plan_v<N>.md   第 N 版修改方案
  review_<YYYYMMDD>/            改造时的截图、探针和辅助脚本
```

新案例按[案例构建流程](../skills/case-construction/SKILL.md)。旧案例改版 input 时按 [input-sharpening](../skills/input-sharpening/SKILL.md) 的步骤：旧版先复制到 `versions/v<旧>/`，再在根目录写新版 input、GT、`rules_drafts/manual_v<新>/`、`FREEZE_v<新>.json`。不要在根目录另存 `input_v2.json` 之类的副本。

案例目录里**不再新建**模型输出、`evaluation_preparation/`、`evaluation_runtime*/`；这些都放进评测轮次。

## 评测轮次 `evaluations/<轮次>/`

轮次名 `R<两位序号>_<YYYYMMDD>_<简称>`，如 `R02_20261110_rerun`。序号从 R02 起按建立顺序递增，日期是建轮日期，简称用英文小写和连字符。

```
R02_20261110_rerun/
  ROUND.md                      目的、范围、相对上一轮改了什么、状态
  round.json                    案例、模型、计分政策、Prompt、Judge 模板、各案例发布包
  config/judge_config.json、runtime_config.json       本轮统一的 Judge 与运行模板
  generation/prompt.txt         生成 Prompt
  generation/usage/usage_records_<模型>/              逐次调用的 token 与费用（生成脚本自动写）
  generation/responses/usage_records_<模型>/<case>-<YYYYMMDDTHHMMSSZ>.json   原始 API 响应
  cases/case-NNN-TX/
    input.json、ground_truth.html、FREEZE*.json、rules_drafts/manual_v<N>/    本轮用的输入和规则（复制）
    outputs/<模型>.html          选用的模型输出
    outputs/<模型>.subject.json  该输出的 subject manifest
    outputs/_attempts/<原文件名>  截断、重试、修复等未选用的输出
    evaluation/preparation/      准备产物
    evaluation/runtime/releases/<名>.json         发布包
    evaluation/runtime/runs/<模型>_<NN>/          每次评分运行一个新目录
  results/                      分数表、汇总、图表、审计
```

命名要点：

- **发布包**：`candidate_<NN>.json` 为候选，GT 自检通过后冻结为 `validated_<NN>.json`；需要区分 Judge 时加前缀，如 R01 的 `kimi_validated_01.json`。
- **评分运行**：同一模型再评一次就把 `NN` 加一，旧运行不覆盖。GT 自检运行用 `gt_<NN>/`。
- **多个准备或运行版本**：最终版本用 `preparation/`、`runtime/`；保留的其他版本加后缀 `preparation__<名>/`、`runtime__<名>/`（R01 中 `<名>` 是迁移前的原目录名）。
- **快速评分等非标准运行**：`runs/<模型>_<方法>/`，如 R01 的 `runs/kimi-k3_quickscore/`。
- **本轮专用脚本**：放在用到它的目录旁边，如 `evaluation/preparation/build_case.py`、`results/<主题>/make_report.py`。

## 其他目录的新文件

| 新文件 | 位置与名字 |
|---|---|
| 任务说明（Task Packet） | `project_state/tasks/<任务ID>.md` |
| 跨会话交接 | `project_state/handoffs/<任务ID或主题>-<YYYYMMDD>.md` |
| 独立审查 | `project_state/reviews/<YYYYMMDD>-<主题>.md` |
| 现行规范 | `docs/<名称>_v<主>_<次>.md`，如 `scoring_rubric_v6.md`；被取代的版本移到 `archive/legacy_workflow_<YYYYMMDD>/` |
| 研究笔记 | `docs/research/<主题>_<YYYYMMDD>.md` |
| 采集批次 | `data_intake/<批次名或主题_YYYYMMDD>/` |
| 通用代码 | `scripts/<阶段>/`；新模型的生成入口 `scripts/model_output_generation/generate_<模型>_output.py` |
| 测试 | 跨模块的放 `tests/test_<模块>.py`；runtime 的放 `scripts/eval_rules_generation/runtime/tests/` |
| 不属于轮次的校准材料 | `calibration/<主题>_<YYYYMMDD>/` 或 `calibration/<主题>_<YYYYMMDD>.md` |
| 共享 Skill | `.agents/skills/<名称>/SKILL.md` |

## 还不符合本规范的旧内容

以下内容是本规范之前留下的，暂按原样保留，处理方案见重建记录的“未完成”一节：

- 15 个案例的 `evaluation_preparation/v1/` 与 case-004 的 `evaluation_runtime/`（runtime 测试夹具）。
- 各案例根目录 v1 时期的 `case-NNN-deepseek.html`、`case-NNN-qwen.html`，以及少量早期试评输出和草稿。
- `scripts/model_output_generation/` 下的 `usage_records_*/` 和 `batches/`：48×8 之前与轮次之外的生成账本。
