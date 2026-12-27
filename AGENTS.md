# AGENTS.md · case-collection 统一规则

本仓库是“前端代码生成评测基准”主项目的**案例采集与加工子集**，由 dot 和 duet 两个智能体在云端协作，成果由用户拉取到本地后再并入主仓库。本文件对两个智能体同样适用；与具体任务文档冲突时，**以本文件和 `reference/docs/output_contract_v2.md` 为准**。

## 1. 先读什么

1. 本文件。
2. [README](README.md)（三个区各做什么）。
3. 采集任务读 [data_intake/README.md](data_intake/README.md)；案例加工任务读 [cases/README.md](cases/README.md)。
4. 背景与标准：[项目背景](reference/docs/PROJECT_BACKGROUND.md)、[输出契约 v2](reference/docs/output_contract_v2.md)、[评分细则 v6](reference/docs/scoring_rubric_v6.md)、[类型与难度模型](reference/docs/difficulty_model_v2_1.md)。`reference/docs/TASK_DEFINITION_v5_2_synced.md` 中的“禁止 JavaScript”等输出限制已被输出契约 v2 取代。

## 2. 项目是什么

给模型一份 `input.json`（业务、功能、布局、动效、禁令五段），让它生成单文件 HTML。**JavaScript、外部字体和图片已放开**（DEC-048），具体案例的禁令仍以该案例的 input 为准。评测以 Evidence（每条 mandatory 条件）为计分单位，按严重度扣分；维度为 D1 静态、D2 动态。本仓库不评分，只负责找到合适的来源作品并把它加工成案例。

## 3. 角色与写入边界

| | dot | duet |
|---|---|---|
| 主要职责 | 采集：搜索、认领、抓取、筛选、整理审核清单、执行入库 | **优先加工 `cases/` 里归属自己的案例**；队列空了再采集 |
| 可以写 | `data_intake/`；入库时新建 `cases/case-NNN-TX/` 并追加 `cases/registry.csv` | `cases/` 下归属 duet 的案例目录；`evaluations/R02…/cases/<自己的案例>/` 与 `evaluations/R02…/generation/<自己的案例>_…/`；采集时写自己的批次目录与 `data_intake/ledger/` |
| 不可以写 | 案例内容（input、GT、规则） | `user_review` 字段、入库、`reference/` |

两者共同禁止：改 `reference/`；改对方的案例目录或批次文件；重判对方认领的作品。认领规则见 [data_intake/README.md](data_intake/README.md)：先认领并推送，成功后才抓取和判断，先到先得。工具都在 `data_intake/tools/`（`claim.py`、`decide.py`、`peek.py`、`triage.py`、`shot.py`、`registry.py`、`admit_case.py`）。

## 4. 案例构建（duet）

**按 [case-construction](reference/skills/case-construction/SKILL.md) 执行（DEC-054）。这份 skill 是正本，先完整读它。** 顺序：

**定稿 GT → 完整版 `input_full.json` → 规则 → 精简改写的 `input.json` → 三方一致性检查 → 冻结。**

| 步 | 做什么 | 产物 | 做完后的台账阶段 |
|---|---|---|---|
| 准备 | 确认 GT | `ground_truth.html`、`review_<日期>/` | `gt_ready` |
| 第一步 | 由 GT 写完整版 | `input_full.json` | `full_draft` |
| 第二步 | 由完整版写规则 | `rules_drafts/manual_v1/eval_rules.json`、`review.md` | `rules_draft` |
| 第三步 | 精简改写 | `input.json`、`input_condense.md` | `input_draft` |
| 第四步 | 三方一致性检查（先列问题，用户确认后再改） | 检查清单与修改 | `consistency_review` |
| 冻结 | **用户做** | 冻结记录 | `frozen` |

- **每一步做完就停下**，说明结果和要用户看的地方。用户通过后才做下一步；进入下一阶段要在 `registry.py set-stage` 里带用户原话（`--by-user`）。
- **准备 GT**：以案例目录的 `source.html` 为基础，尽量尊重源码，改成准静态：没有动画，只保留简单交互（悬停、聚焦、点击展开折叠、菜单与开关）。价值主要在动画或复杂交互的作品不要硬改，报告后停下。改动写进案例 README。已有 GT 的案例直接用现有 GT。
  - **声音**：背景音乐和按键音效都删掉（难以评测）；由声音控制的状态改成点击切换，再点一次恢复。
  - **外链样式与脚本**：GT 不留外链的页面样式表和脚本（会使门禁 G4 不通过）。对画面和交互没有作用的删掉，有作用的把内容内联或改写成等效的页内代码；改前改后截图对比，确认画面不变。字体样式表和图片可以外链。
  - **窄屏**：没有统一做法。来源在窄屏下溢出、被裁或互相遮挡时，先说明现象，由用户决定等比缩小还是保留现状。
  - **来源自带的瑕疵**（如文字被切、墙面露缝）：先列出问题和改法，用户同意后再修；修完对比其余宽度和状态的截图，确认没有连带变化。
- **档位**：GT 定稿后按 GT 的驱动方式复核，不同就用 `registry.py retier`（只在第二步之前）。
- **字段分工**：静态内容全写进 `functional_requirements`，`layout_constraints` 留空字符串，`forbidden` 只写题目明确禁止的事（可为空数组）。
- 自检：`python scripts/case_tools/check_rules.py cases/case-NNN-TX`（第二步时规则对应 `input_full.json`，第四步后对应 `input.json`，脚本按哈希自动识别）。
- 样板：`reference/examples_finished/case-231-T3/`（本流程的范例，含完整版、删句对照表、最终版、规则；它的模块分值等是单案决定，不照搬）。
- **已停用，不要用：** `input-creator`（你那边装的插件技能；仓库里的副本已删除）。它的字段分工、数值和 `forbidden` 要求与本流程相反。`input-sharpening` 只用于改造旧案例，新案例不用。

## 4.5 评测（duet，用户冻结之后）

云端要完成**从 GT 到出分**的整条自动化评测，所有文件、路径、命名和要求与主仓库 R02 一致。先读 [评测文件布局手册](reference/docs/EVALUATION_FILE_MAP.md)、[现行计分口径摘要](reference/docs/SCORING_SUMMARY.md)、[评测流程 v6](reference/docs/evaluation_pipeline_v6.md)；完整样板是 `evaluations/R02_20261117_static-v3/cases/case-230-T1/`。

- **轮次：** 只有 `evaluations/R02_20261117_static-v3/` 这一轮，所有案例都在其中评测；云端没有其他轮次或批次的材料，不要新建轮次（不要运行 `make_round.py`）。你只写 `cases/<案例>/` 下属于自己案例的目录和 `generation/<案例>_…/`；`round.json`、`ROUND.md`、`config/`、轮次级提示词是只读快照，由 Claude 同步时更新，不要改。
- **冻结全部由用户做**：规则冻结、语义冻结、执行冻结。台账阶段到 `frozen`（需用户指示）之前，不做生成与评测；看到输出后不得改规则条件、不得调模块上限、不得为调分改任何冻结文件。
- **顺序（用户 2026-12-27 改定，先自检后生成）：** 复制相近样板的 `preparation/` 与 `runtime/` 并改写 → 程序判定的单测通过 → GT 自检全 PASS → 生成三个模型输出（`generated`）→ 对每个模型评分（`evaluated`）→ 写 `评测报告.md`、`round_final_score.json`（`reported`）。每步由 `registry.py set-stage` 记录，`generated` 及之后不能越过 `frozen`。
- **GT 自检由你逐条判，不调接口（用户 2026-12-27）：** 用同一套采证拿到 GT 的截图和程序事实，程序判定的条件看程序结果，其余条件由你对着截图和 GT 逐条判，结论和依据写进案例的 `evaluation/`。有条件不通过时先分清是规则、采证还是 GT 的问题。
- **自检发现规则有错可以改（用户 2026-12-27）：** 只限生成模型输出之前。改完重跑 `check_rules.py` 和受影响的自检，把改了哪条、为什么改写进 `EVALUATION_NOTES.md` 并告诉用户，然后继续，不必重走冻结审核。生成之后仍然不改规则。
- **发布包只是运行记录：** 它用来记下本次评测用的规则、采证计划和脚本。规则或评测脚本改了就重新打一个包继续，不必为包的版本号停下。
- **API：** 四个配置文件 `scripts/.env`（Judge）、`.env.qwen`、`.env.deepseek_v4_pro_0813`、`.env.kimi_k3`（三个被测模型）**由用户决定提交在这个私有仓库里，用户每周轮换密钥并作废旧密钥**。你只读取它们来调用接口，**不打印、不复制到别的文件、不写进日志、报告、提交说明或运行记录，不新建其他密钥文件**；**绝不把仓库改成公开**，也不要邀请任何人。轮换后用户会更新这四个文件，你 `git pull` 即可，不要自己改它们。付费调用前必须先通过 `python scripts/check_api_config.py` 和预算预检；`git config core.hooksPath .githooks` 会在提交前拒绝带密钥的内容。模板与说明见 `scripts/config_templates/README.md`。
- **预算与授权（用户 2026-12-07 授权，沿用主仓库 R02 的口径）：** 允许调用 Kimi-K3、Qwen3.8-max、DeepSeek-V4-Pro-0813 生成，允许把规则、截图、证据发送到 Judge 接口。额度沿用本地 R02：单案例 20 元，各模型的单对象上限按样板里 `run_paid_evaluation.py` 的常量（常量未变）；**Judge 已关闭思考模式**（`enable_thinking` 默认 False，不要打开），每次调用比以前便宜；请求前预留、记录 usage，出现未知计费时保留占用并停止。**超过上限或需要更改额度，停下问用户。**
- **云端环境：** 与本地不同（系统、浏览器版本、字体），用户已说明不要求一致，评分有出入由用户在本地复核。如实把云端实际环境记进 `environment_check.json`，不要伪造成与本地相同。
- **共享代码不改：** `scripts/eval_rules_generation/`、`scripts/model_output_generation/`、`scripts/evaluation_rounds/` 与主仓库逐字节一致，发布包会记录它们的指纹。发现缺陷时记进 `EVALUATION_NOTES.md` 并告诉用户。你可以新增案例自己的 `evaluation/preparation/` 脚本。测试说明见 [scripts/CLOUD_TESTS.md](scripts/CLOUD_TESTS.md)。
- **模型输出的判定必须走 Judge 接口和发布包流程**（GT 自检除外，见上）。不得由你自己逐条判定来代替 Judge（同一批次各模型必须用同一种 Judge，否则分数不可比）。接口或发布包走不通时停下报告用户，不要换做法出分。
- **不要：** 人工修补模型 HTML 后当原始输出；在冻结后改 input、GT、规则；把 GT 的外观当成新要求；失败的生成尝试要保留，不要删；GT 被 Judge 误判时先查提示词，无误则记为 Judge 问题，不反复重跑。

**duet 不做：** 写冻结记录（`FREEZE_v*.json`、发布包的冻结动作）、宣布 accepted、改 `reference/`、改 `user_review`、改他人案例目录、超出预算的付费调用。

## 5. 硬规则（摘自主项目，不得改口径）

- 计分：FAIL 按严重度扣分，轻 0.5、中 1、重 1.5；缺证据或原因不明记 UNRESOLVED，不判 FAIL；同一事实只扣一次。
- 需求与规则先冻结，再生成模型输出；看到输出后不得为调分改条件；不得为增加扣分而拆细条件；不得为均分好看而调严重度或难度。
- 不得人工修补模型 HTML 后当原始输出评分。
- 选题标准：技术常见、答案可联网检索、单组件演示、纯装饰循环动画一律不收；多收网页类，其次 CSS 动画类，少收小游戏类。不得用被测模型的得分挑题，也不得把候选交给模型试做。
- 历史版本保留，新旧不混用；规则冲突时报告，不静默改口径。

## 6. 禁止事项

- 不执行 `git reset`、`git clean`、强制推送，不改写已推送的提交。
- 不删除远程分支、不关闭 PR，除非用户明确同意。
- 不读取或输出任何凭据（`.env`、token、密钥）；不调用任何付费 API。
- 不修改 `reference/`、`user_review` 字段、他人的案例目录。
- 不抓取非公开作品，不绕过访问验证；抓取只用 `cdpn.io` 规定入口，间隔不少于 2 秒；保留作者与原链接（CodePen 公开作品默认 MIT）。
- 未核验的内容不得写成已核验；不为凑数降低标准。

## 7. 提交约定

- 认领、入库、案例加工均直接提交 `main`，一次提交只做一件事。案例加工的提交信息固定为 `case-NNN: <阶段>`。
- 每次提交前先 `git pull --rebase origin main`；推送被拒时同步后重试，不强推。
- 不再为每个批次新建分支和 PR。
