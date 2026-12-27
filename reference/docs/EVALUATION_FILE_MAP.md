# 案例评测文件布局手册

依据主仓库 `evaluations/R02_20261117_static-v3/` 的实际目录和 `ROUND.md` 整理。完整样板在本仓库 `evaluations/R02_20261117_static-v3/cases/case-230-T1/`（本仓库只有 R02 这一轮，样板取其最新批次，含截图）。**云端与主仓库路径相同，同路径的文件不要换位置、不要改名**，这样结果才能原样拷回。

## 1. 一个案例从 GT 到出分，经过哪些步骤

| # | 步骤 | 谁 | 产物（相对路径） |
|---|---|---|---|
| 1 | 按 `case-construction` 依次做：确认 GT → `input_full.json` → 规则 → `input.json` | Duet，每步用户审核 | `cases/<案例>/` 下同名文件与 `rules_drafts/manual_vN/` |
| 2 | 三方一致性检查（先列问题，确认后改） | Duet / 用户 | 改后的 input、规则 |
| 3 | **规则冻结**：用户确认并设 `frozen` | **用户** | 规则里 `rule_status`、`freeze`；台账阶段 `frozen` |
| 4 | **语义冻结**（先于生成）：固定 input、条件、生成 Prompt、计分口径 | 用户 | `evaluations/<轮次>/generation/` 下的冻结记录 |
| 5 | 把案例材料复制进本轮 | Duet | `evaluations/<轮次>/cases/<案例>/`（input、GT、规则原样复制） |
| 6 | 准备执行文件：目标、状态、采证计划、GT 绑定、Light 计划 | Duet | `…/evaluation/preparation/` |
| 7 | 三个模型各生成一份 HTML，失败尝试保留 | Duet | `evaluations/<轮次>/generation/<案例>_…/`、`…/outputs/<模型>.html` |
| 8 | **执行冻结**：发布包固定编译产物、Judge 配置、代码指纹 | 用户 | `…/evaluation/runtime/release_candidate_NN.json` → `release_ready_NN.json` |
| 9 | GT 自检、技术测试、验证 | Duet | `…/evaluation/paid_runs/GT/`、`…/preparation/technical_tests_NN.json`、`…/runtime/validation_NN.json` |
| 10 | 对每个模型输出评分：门禁、绑定、采证、程序判、Judge 判并同步判档 | Duet | `…/evaluation/paid_runs/<模型>/` |
| 11 | 复核与出分、写报告 | Duet，用户复核 | `…/evaluation/round_final_score.json`、`…/评测报告.md`、`…/evaluation/EVALUATION_NOTES.md` |

规则冻结、语义冻结、执行冻结**都由用户做**（或由用户明确指示）。Duet 在台账显示 `frozen` 之前不做步骤 4 以后的任何事；看到输出后**不得改规则条件、不得调模块上限**。

## 2. 目录与文件（以 case-230 为例）

```text
evaluations/R02_20261117_static-v3/
├─ round.json、ROUND.md                  轮次级：模型、Judge、预算、授权。云端只读快照，由 Claude 在同步时更新
├─ config/
│  ├─ output_contract.json               输出契约的本轮固定副本
│  ├─ evaluation_policy_runtime.json     运行政策（环境、视口、字体、计分口径）
│  └─ evaluation_policy.json             早期语义冻结副本，保留追溯
├─ generation/
│  ├─ prompt.txt、judge_prompt.txt、severity_prompt.txt     轮次级提示词
│  └─ case-230_3models_non_thinking_refresh_20261201_01/    一个生成批次（目录名：案例_模型组_日期_序号）
│     ├─ input.json、prompt.txt           生成时实际使用的 input 与 Prompt
│     ├─ plan.json、budget.json           计划与逐次记账（失败尝试也保留）
│     └─ <模型>/attempt_00N/              每次请求、响应；成功后形成原始输出
└─ cases/case-230-T1/
   ├─ input.json、ground_truth.html       从案例源原样固定，本轮不得改
   ├─ rules_drafts/manual_v1/             本轮固定的规则与 Review（build_rules.py 是该案例专用的生成器）
   ├─ outputs/<模型>.html                 选用的模型原始输出，不得人工修补
   ├─ 评测报告.md                         本案例的结果与复核说明
   └─ evaluation/
      ├─ EVALUATION_NOTES.md              时间顺序、修改、运行与复核记录
      ├─ adjudicate_round_score.py        复核与最终计分脚本 → round_final_score.json
      ├─ preparation/                     见 §3
      ├─ runtime/                         见 §4
      └─ paid_runs/                       见 §5
```

## 3. `evaluation/preparation/`：准备产物与案例专用脚本

| 文件 | 作用 | 能不能改 |
|---|---|---|
| `build_case.py` | 本案例的目标、状态和证据声明构建器；从上一个相近案例**复制再改**（文件头会写 “Adapted from case-NNN”） | 冻结前可改 |
| `case_declarations.json`、`evidence_spec.json`、`compiled_eval_rules.json` | Evidence 可执行化：每条条件的目标、属性、谓词、容差、程序/Judge 路线 | 由脚本生成，冻结后不改 |
| `target_registry.json`、`acquisition_spec.json`、`acquisition_plan.json` | “找谁”与“查什么”：目标描述、采样状态、截图、交互 | 同上 |
| `gt_binding_spec.json`、`gt_reference.json`、`gt_reference_images/` | GT 锚点绑定与参考特征；**GT 选择器不得当模型选择器，GT 外观不得变成新要求** | 同上 |
| `build_light_plan.py`、`light_plan/` | 由已编译条件构建 Light 判定的组批、字段、分区、费用契约；不读取模型输出 | 同上 |
| `case_program_proofs.py`、`case_page_facts.py`、`technical_tests_program_proofs.json`、`test_program_proofs.py` | 本案例的程序判定证明与单测（颜色、几何、文字等能从 DOM/样式直接读出的事实） | 冻结前可改，改后重跑测试 |
| `collect_gt.py`、`light_content_zoom.py`、`card_locator_*.js` 等 | 案例专用采证、放大图、定位脚本（不同案例有不同的辅助文件） | 冻结前可改 |
| `technical_tests_NN.json`、`environment_check.json`、`evaluation_config.json`、`target_binding_check.json` | 技术测试结果、环境检查、本案例评测配置、绑定检查 | 记录，不手改 |
| `run_paid_evaluation.py` | 受预算约束的执行包装器：`--release <发布包> --subject <GT 或模型> [--execute]`，默认只做离线预检，加 `--execute` 才真正调用 API | 预算常量按用户授权设置 |

## 4. `evaluation/runtime/`：发布包与运行配置

`judge_config.json`、`runtime_config.json`、`resolver_config.json`、`dependency_plan.json`、`judge_partition_plan.json`：本案例的 Judge、运行、目标解析与依赖配置。`release_candidate_NN.json`（候选）→ 验证通过 → `validation_NN.json` → `release_ready_NN.json`（READY，才能评分）。**政策或代码更新后发布包失效，需要重建（同名原地覆盖，不另起新版本）。**

## 5. `evaluation/paid_runs/`：每个受测对象一个目录

对象有 `GT`（自检）和各模型（如 `kimi-k3`、`qwen3.8-max`、`deepseek-v4-pro-0813`）。每个对象目录里：

| 文件/目录 | 内容 |
|---|---|
| `subject_manifest.json`、`original.html` | 受测对象的身份与原始 HTML；绑定到发布包 |
| `gate_results.json`、`gate_browser_facts.json` | G1–G5 质量门禁结果与事实 |
| `target_bindings.json` | 目标映射（模型页面候选与 GT 参考特征匹配） |
| `collection-NN/` | 采证产物（`evidence_package.json`、截图）。补采用新目录，保留前次 |
| `deterministic_verdicts.json` | 程序判定 |
| `judge/` | Judge 请求与应答 |
| `evidence_verdicts.json`、`attribution.json`、`dependency_bindings.json` | 每条 Evidence 的结论、归因、依赖 |
| `requirement_results.json`、`score_result.json` | Requirement 小计与得分（缺证据只出诊断分） |
| `api_budget.json` | **同一个对象的绑定、Judge、判档共用的账本**：请求前预留，结算 usage，未知计费保留占用 |
| `effective_judge_config.json`、`environment_check.json`、`run_manifest.json` | 实际生效的 Judge 配置、环境、运行清单 |

在 `paid_runs/` 同级还有 `<对象>_preflight.json`（离线预检结果）与 `judge_budget_summary.json`（该案例各对象花费汇总）。

## 6. 命令（仓库根目录）

```bash
export PYTHONUTF8=1
# 自检规则文件结构
python scripts/case_tools/check_rules.py cases/<案例>
# API 配置预检（离线，不打印密钥）
python scripts/check_api_config.py
# 单个对象离线预检（默认）与真正执行
python evaluations/<轮次>/cases/<案例>/evaluation/preparation/run_paid_evaluation.py --release <发布包> --subject <对象>
python evaluations/<轮次>/cases/<案例>/evaluation/preparation/run_paid_evaluation.py --release <发布包> --subject <对象> --execute
# 生成模型输出（按各生成入口的 README；用 --round 指向本轮目录）
python scripts/model_output_generation/generate_kimi_k3_output.py <案例> --round evaluations/<轮次>
# DeepSeek 要加 --env-file scripts/.env.deepseek_v4_pro_0813（旧的 .env.deepseek 已删除，见 scripts/config_templates/README.md）
```

更详细的分步命令和旧入口说明见 `evaluation_pipeline_v6.md` 第五、七节。

## 7. 复制再改：新案例怎么起步

新案例的 `preparation/` 脚本**不是从零写**：选一个最相近的样板（静态单页选 case-227/230，有悬停交互的选 case-232；input 与规则写法看 case-231），把 `evaluation/preparation/`、`runtime/` 复制到新案例对应路径，改案例编号、目标、状态和程序判定，再跑 `test_program_proofs.py`。复制来源要在新脚本文件头注明。

- **Judge 分批与费用预留（用户 2026-12-27 “两处都改”）：** 样板 `build_light_plan.py` 的 `RUNTIME_KEYS` 里写着 `"light_output_token_multiplier": 2`，它让每批 16 条的输出预估超过 6000，运行时拆成 10+6 两次请求，提示词和图片重复发送，约多花 25%。**新案例复制样板后把它改成 1.3**，16 条就能一次发出（已用 case-247/249/254 的真实请求离线重排核对）。`cost_control.py` 的预留已改为按字符数和 28 像素图块估算（只对 qwen3.8-max；按 case-243 到 254 的 484 次真实请求校准，文字留约 1.5 倍、图片约 1.3 倍余量；其他模型仍用旧的按字节估算），预留从每次约 0.73 元降到约 0.45 元（16 条一批），每份 3 元额度最后闲置的部分随之变小。接口返回 HTTP 400 的请求记为 `REJECTED_UNBILLED`，不再占额度（用户 2026-12-22 定的“按没计费”）。复制样板的 `run_paid_evaluation.py` 时，`budget_summary` 里计算未知占用改用 `cost_control.held_reserved_cny(attempts)`，不要再写 `status not in {'SETTLED','NOT_SENT'}`；case-254 那种手写的 `REJECTED_UNBILLED` 名单不再需要。

## 8. 与本地环境相关的两点

- 运行政策 `evaluation_policy_runtime.json` 记录的是本地实测环境（Windows、Playwright 1.62.0、Chromium 151、1280×900、zh-CN）。**云端的环境不同，用户已说明不要求一致**：评分有出入由用户在本地复核。Duet 在云端运行时，把云端实际环境如实记在 `environment_check.json`，不要伪造成与本地相同。
- 哈希按文件字节计算；本仓库对 `evaluations/`、`scripts/`、`cases/`、`reference/` 设了 `-text`，Git 不会改换行符，不要用会改换行符的编辑器另存这些文件。
- `scripts/` 里各 README 中指向 `docs/…`（如 `docs/evaluation_pipeline_v6.md`）的链接，在本仓库对应 `reference/docs/…`；指向 `cases/case-004-T2/…`、`evaluations/R01…`、`自动化评测流程优化/…` 的链接指向历史材料，云端没有，属正常。这些 README 是主仓库逐字节副本，不要改。
- **发布包校验会读取运行记录里的绝对路径。** GT 自检的 `run_manifest.json` 记着当时发布包的绝对路径，`release.validate` 要求它位于当前仓库根目录之下。所以：①样板 case-230 是主仓库（Windows）里跑出来的，在云端对它跑 `run_paid_evaluation.py` 的离线预检会报 `GT release record changed`，这是**预期的**，只用来看文件布局；②Duet 在云端为自己的案例新建的发布包与运行记录，路径是云端的，云端预检正常；③这些记录拷回本地后，本地**不能直接**拿它们再做预检或续跑，需要重建发布包——只做复核、读分数不受影响。
- **Judge 已关闭思考模式**（2026-12-07，用户在本地改的）：`cost_control.py` 里 `enable_thinking` 默认 `False`，样板 `judge_config.json`、`build_light_plan.py` 和 `round.json` 已去掉 `enable_thinking: true`。新案例复制样板时沿用，不要再打开。关闭思考后每次 Judge 调用更便宜；预算常量（单案例 20 元、GT 4 元、各模型 5.3 元等）未变。
