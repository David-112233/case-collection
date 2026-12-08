# R02 · case-213 v3 自动化评测

本轮使用用户修订后的 input 与 v3 规则：13 个 Requirement、118 条 mandatory Evidence，只有 D1。原始 input、source、GT 与模型输出不得人工修补；评分按 Evidence 严重度计分。下图依据本轮采用的 `light-judge/1.2.2` 和 v6 执行入口组织，不沿用 R01 的旧规则、旧绑定或旧评分公式。

## 文件分层与结构

```text
仓库根目录
├─ AGENTS.md、docs/evaluation_pipeline_v6.md、docs/scoring_rubric_v6.md
│  └─ 全仓协作规则、流程与计分口径；后续案例共同遵守
├─ scripts/
│  ├─ model_output_generation/              通用生成器、单文件输出 Prompt v2
│  └─ eval_rules_generation/
│     ├─ preparation/                      通用编译、GT 绑定、采证 schema 与 v2 政策
│     └─ runtime/                          通用绑定、采证、门禁、判定、判档和记账代码
│        ├─ light_judge_v1_2_2.py           条件判定；按固定采证组组批
│        ├─ light_batching.py               固定批次；允许过滤已判任务及连续拆分
│        ├─ experiment/light_severity_v1_2_2.py
│        │                                 每条已确认 FAIL 单独判档
│        └─ cost_control.py                请求前预留；记录 usage；未知费用保留占用
├─ cases/case-213-T1/                       案例工作源，不是本轮执行目录
│  ├─ input.json、source.html、ground_truth.html
│  ├─ rules_drafts/manual_v3/               用户审核与修订的规则、Review
│  └─ versions/v2/                         旧版本归档，不能混入本轮
└─ evaluations/R02_20261117_static-v3/      本轮独立目录
   ├─ round.json、ROUND.md                 本轮模型、协议、预算和结构说明
   ├─ config/
   │  ├─ output_contract.json              通用契约的本轮固定副本
   │  ├─ evaluation_policy_runtime.json    当前政策：绑定实测 Windows 26300 环境
   │  └─ evaluation_policy.json            早期语义冻结副本，保留追溯
   ├─ generation/
   │  ├─ semantic_freeze*.json             需求、规则、Prompt、预算修订的语义冻结记录
   │  ├─ prompt.txt、judge_prompt.txt、severity_prompt.txt
   │  └─ semantic/case-213/<model>/
   │     ├─ budget.json                    该模型全部生成尝试；失败尝试保留
   │     └─ attempt_00N/                   请求、响应/失败记录；成功后形成原始输出
   └─ cases/case-213-T1/                   本轮案例专属材料
      ├─ input.json、ground_truth.html     从案例源原样固定
      ├─ rules_drafts/manual_v3/           本轮固定规则与 Review
      └─ evaluation/
         ├─ preparation/
         │  ├─ build_case.py               本案例目标、状态与证据声明构建器
         │  ├─ evidence_spec.json、compiled_eval_rules.json
         │  ├─ gt_binding_spec.json、target_registry.json、gt_reference.json
         │  ├─ acquisition_spec.json、acquisition_plan.json
         │  ├─ build_light_plan.py         由已编译条件构建 Light 配置，不读取模型输出
         │  ├─ light_plan_02/             当前组批、字段、分区、绑定及费用契约；light_plan为早期留档
         │  ├─ case_program_proofs.py      本案例实际字体/链接事实前置证明；缺证阻止截图猜测
         │  ├─ caseproof_review.json       定向回归、只读 GT 回放与审查边界
         │  └─ run_paid_evaluation.py      本轮受预算约束的执行包装器
         ├─ runtime/                      本案例配置、release_candidate_*.json、subject manifests
         └─ paid_runs/<GT或model>/         执行产物：
            ├─ subject_manifest.json、original.html
            ├─ target_bindings.json、collection-*/
            ├─ deterministic_verdicts.json、judge/、severity/
            ├─ api_budget.json            同一个 subject 的绑定/Judge/判档共用账本
            └─ score_result.json、run_manifest.json
```

图中 `target_registry`、采证计划、执行冻结、输出及 `paid_runs` 是流程所需位置；是否已实际生成，以文件及运行清单为准。不能把目录规划当作采证完成或正式出分。案例专用 target、视口、选择器、证据绑定放在本案例目录；后续案例复用通用代码与本轮政策，不复制 case-213 的目标表或 GT 选择器。

## 两次冻结分别约束什么

1. **语义冻结先于生成**：固定 input、118 条条件、生成 Prompt 与计分口径。允许并行准备执行文件和获取模型输出；不能在看到输出后改变条件以调整分数。
2. **执行冻结先于绑定、采证和评分**：固定编译产物、目标声明、采证计划、Judge 字段与批次、依赖计划、代码与提示词指纹。模型输出通过 provenance 绑定到此前的语义冻结及本次执行冻结；不伪造“输出生成晚于执行冻结”。
3. **每个受测对象重新绑定、采证**：GT 自测和三个模型不复用旧模型绑定或截图。GT 只验证采证与规则可执行性，不向 input 增加要求。
4. **程序优先但证据必须充分**：可靠 DOM、实际字体或几何事实可先判；不可靠的颜色/阴影/伪元素视觉事实进入 Judge。采证失败、身份歧义、缺少点击事实不能判 FAIL，也不能让截图 Judge 猜测缺失事实。
5. **Light 判定和严重度分开**：并非“每个 Requirement 一次 API”。Evidence 任务按冻结采证组共享材料；程序已经充分判定的任务被过滤。每条已确认 FAIL 再判一个严重度，不按成员重复扣分。mandatory 或 FAIL 严重度未决时不发布正式分。

本轮协议与冻结的 1.2.2 修正版 Prompt 相同；这不表示历史 004 的修正版已经完成实跑验收，也不表示阶段 2/3 的所有候选程序优化已推广。case-213 的本地证明和当前执行验证须单独记录。

## 模型与预算

模型为 `kimi-k3`、`glm-5.3`、`deepseek-v4-pro-0813`，来自历史 48×8 quick score 的第 1、4、8 位；该历史表是诊断性结果，不能称作正式能力排名。三者统一使用 `qwen3.8-max`、`light-judge/1.2.2` 判定及相同严重度协议。

总硬上限保持 **20 元**（后经用户提高到 35 元，2026-11-30 再提高到 40 元；最终模型为 Kimi-K3 / DeepSeek-V4-Pro-0813 / Qwen3.8-max，见文末当前状态）。用户已明确恢复工作；所有历史未知费用继续预留。

| 项目 | 当前累计限额（元） | 说明 |
|---|---:|---|
| 生成阶段 | 13.7 | Kimi 5.1、GLM 5.646252、DeepSeek 4.3为各自局部上限；同时受阶段限约束 |
| GT Judge | 4.5 | 包含旧两笔未知预留1.780392、探测、判定与重试 |
| 每个模型 Judge | 2.1 | 同一对象的全部运行累计 |
| Judge阶段 | 10.8 | 同时受全轮20元约束 |

这些局部限额不可相加视为新增授权。每次发送前检查全部已结算、未知费用预留、在途预留与当前新预留。恢复时占用13.334375元，GLM attempt005最大预留1.409504元，合计14.743879元；最终费用随usage结算，以账本为准。GLM沿用原提示词与tokens/推理参数，仅客户端等待时间改为1800秒，语义freeze05与预算amendment保留旧记录。Kimi和DeepSeek已有原始响应不重生成。

记录金额采用“provider usage × 仓库记录的单价”，不是供应商发票。Judge 请求前预留，未知计费保留预留并停止该流程；成功响应才按 usage 结算。生成预算修订保存旧 freeze、旧 cap 和 amendment；已发生费用不能通过新目录、重建账本或替换 freeze 清零。预算不足时保留未决和正式分空值，不补填结果。

候选执行 01 在源码校验处阻止请求发送，原 `paid_runs/GT/api_budget.json` 的 attempts 为空，API 次数与费用均为 0。旧运行和错误结果保留。包装器仅允许显式 `--retry-zero-api-run` 将这种零尝试 GT 运行续作新的 `GT_retry02`；若旧账本含任意 attempt、已有重试目录或对象不是 GT，则拒绝。费用汇总扫描所有历史运行账本，重试不重置 GT 或全轮上限。

`GT_retry02` 随后发生一笔 **0.890196 元**未知计费。用户明确确认修复 Qwen API 并授权重新调用后，新增 `--retry-authorized-unknown-billing` 仅允许创建 `GT_retry03`。执行时记录用户授权、旧账本指纹与这笔认可的历史未知基线；旧费用继续占用 GT 的 3 元以及全轮 20 元。任何新增未知计费立即再次阻止发送，不能沿用这次授权自动重试新故障。后续模型正常运行也只能认可同一个已记录的历史基线。此分支的五项离线回归覆盖了授权范围、账本保留、跨阶段总上限、新未知停机和旧账本指纹漂移，外部调用 0。

## case-213 原批次重评（2026-12-01 第二次：并列条件合并，Claude 执行；当前结果）

用户看过 12-01 第一次重评结果后决定把并列条件合并为一条、统一判档，本次重跑预算 7 元。下面 12-01 第一次和 11-30 两节的分数被本节取代。

- **规则**（revision_20261201b）：125 条合并为 54 条计分条件。合并条件列出成员，成员检查文字不变，程序和 Judge 逐个判定（125 个判定单元）。尖角与平直端保持拆开。
- **判档**：合并条件按失败成员数定档，取档中值（轻 0.5、中 1、重 1.5）；奇偶条件按四个条目计数，单独失败判轻，奇偶同因一起失败时合组按合计数定档（Claude 按用户授权决定）。单项条件仍按 DEC-052 同步判档。
- **执行包**：READY `9a9e7b40…`；GT 125 个单元全 PASS、门禁全过。共享运行时 `cost_control.py` 在本次准备期间被其他会话改动（新增 Kimi-K3 Judge 与思考模式配置），对 qwen3.8-max + legacy 的请求不变，按现状重冻。
- **费用**：本次 GT 0.87、Kimi 1.45、DeepSeek 1.78、Qwen 1.31，共 5.41 元；轮次占用 50.37 / 51.95 元。

| 对象 | 判定单元 PASS / FAIL | FAIL 条件 | M1 | M2 | M3 | D1 | 门禁 | 本轮得分 |
|---|---|---:|---:|---:|---:|---:|---|---:|
| Kimi-K3 关推理 | 94 / 31 | 12 | 0.5 | 1.75 | 0 | 2.25 | 无 | **2.25** |
| DeepSeek-V4-Pro-0813 | 88 / 37 | 16 | 0.5 | 1.75 | 0 | 2.25 | G4 −2 | **0.25** |
| Qwen3.8-max | 99 / 26 | 11 | 0.5 | 1.75 | 0.5 | 2.75 | 无 | **2.75** |

- **疑似误判**：DeepSeek、Qwen 的 SR-15.C6b（窄屏第 4 条与第 2 条同一实现，Judge 一判 FAIL 一判 PASS），成立时得分不变。
- **详情**：见 [case-213 评测报告](cases/case-213-T1/评测报告.md)。

## case-213 原批次重评（2026-12-01 第一次，已被取代）

用户审阅 11-30 的 Kimi 结果后指出漏判和误判，确认修改方案后在原批次内覆盖重评。下面 11-30 一节的分数被本节取代。

- **规则修改**（revision_20261201，看过输出后由用户决定，已在规则文件中记录）：
  - SR-03.C1 写明阴影须在说明区容器上，只有 text-shadow 不算。
  - SR-10 四个标题补“区分大小写，按渲染文字判”。
  - SR-14 补“按各元素实际颜色判”。
  - SR-15 尖角与平直端拆开，新增 C9–C12。
  - SR-16 新增层次条件 C10–C12。
  - 共 13 Requirement / 125 Evidence，多数改动条件改为程序判定。
- **合并新增整族规则**：并列族的全部成员都失败时，整组至少按中档 1.00 计。
- **执行包**：READY `2b3ac62b…`；GT 125 PASS、门禁全过。
- **费用**：轮次上限按用户要求提高到 60 元。

| 对象 | 流水线 PASS / FAIL / 未决 | M1 | M2 | M3 | D1 | 门禁 | 本轮得分 | 不用整族规则时 |
|---|---|---:|---:|---:|---:|---|---:|---:|
| Kimi-K3 关推理 | 94 / 31 / 0 | 0.5 | 1.75 | 1 | 3.25 | 无 | **3.25** | 4.95 |
| DeepSeek-V4-Pro-0813 | 88 / 37 / 0 | 0.5 | 1.75 | 0.2 | 2.45 | G4 −2 | **0.45** | 1.15 |
| Qwen3.8-max | 66 / 22 / 37（不完整） | — | — | — | — | — | **待重跑** | — |

- **Qwen**：连续三次运行，第一批请求都被 Judge API 以 Arrearage（账户欠费）拒绝，后续批次未发出。账户恢复后在同一批次重跑。
- **疑似误判**：DeepSeek SR-15.C8（窄屏第 4 条与第 2 条同一实现，Judge 一判 FAIL 一判 PASS），没有计入得分。
- **详情**：见 [case-213 评测报告](cases/case-213-T1/评测报告.md) 和 `cases/case-213-T1/evaluation/round_final_score.json`。

## case-213 原批次重评（2026-11-30，已被 12-01 重评取代）

下面“当前执行状态（2026-11-17）”和“本轮得分：合并裁定分”两节是首评记录，运行目录已在本次重评时删除，分数被本节取代。

- **规则调整**：按用户 2026-11-30 指定分模块计分。
  - M1 页面背景与区块顺序：SR-01，上限 0.5；原 SR-03.C2 移入 SR-01。
  - M2 标题与说明区：SR-02、SR-03，上限 2。
  - M3 信息图条目：SR-09—SR-18，上限 7.5。
  - 规则仍为 13 Requirement / 118 Evidence，条件文字不变。
- **判档**：改为 Judge 同步判档（DEC-052），合并组取组内最大值。
- **对象**：DeepSeek、Qwen、Kimi-K3 关推理；Kimi-K3 开推理不再评测。
- **执行包**：GT 在 bundle `ef33bf2b…` 下 118 PASS、门禁全过。之后为放宽预算，运行器的预算常数改动，只能重冻为候选包 `f30dce93…`，三份输出在这个候选包下评测。

| 对象 | 流水线 PASS / FAIL / 未决 | M1 | M2 | M3 | D1 | 门禁 | 本轮得分 | 疑似误判全部成立时 |
|---|---|---:|---:|---:|---:|---|---:|---:|
| Kimi-K3 关推理 | 99 / 18 / 1 | 0.5 | 2 | 2.45 | 4.95 | 无 | **4.95** | 6.25 |
| DeepSeek-V4-Pro-0813 | 96 / 22 / 0 | 0.5 | 1.75 | 1.6 | 3.85 | G4 −2 | **1.85** | 2.1 |
| Qwen3.8-max | 95 / 22 / 1 | 0.5 | 1.75 | 1.8 | 4.05 | 无 | **4.05** | 2.95 |

- **DeepSeek 宽屏形状**：7 条沿用用户 11-17 核实的改判（重，1.40）。
- **两条未决**：由 Claude 按 DOM/CSS 裁定。Kimi SR-18.C2 判 PASS；Qwen SR-16.C6 判 FAIL，与 C3、C9 同组。
- **疑似误判**：待用户核实，没有计入得分。例如 Kimi SR-14 四条文字实际是深色却被判重档 FAIL，Qwen 窄屏四条矩形色带被判 PASS。
- **详情**：见 [case-213 评测报告](cases/case-213-T1/评测报告.md) 和 `cases/case-213-T1/evaluation/round_final_score.json`。

预算：用户 2026-11-30 把轮次上限从 35 元提高到 40 元。

- 本次 GT、Kimi 两次、DeepSeek、Qwen 共 5.53 元，其中 Kimi 第一次因单对象预留上限中途停下，花了 0.75 元，结果被覆盖。
- 轮次占用 37.40 元，剩余 2.60 元。以 `COST_SUMMARY.json` 为准。
- 已删除运行目录的费用仍计入占用。

本节未经独立 Review 和用户验收。

## 当前执行状态（2026-11-17 14:47Z，Claude 执行）

最终结果来自同一个 READY 执行包 `release_ready_current.json`（bundle `dd8e820d…c30c7e`），GT 与三个模型都在它下面运行，Judge 为 qwen3.8-max · light-judge/1.2.2（legacy 凭据）。

| 对象 | 运行目录 | Evidence | 状态 | 静态维度扣分 | 门禁 | 正式分 |
|---|---|---|---|---:|---|---:|
| GT | `GT_retry10` | 118 PASS | 自测通过，G1–G5 PASS | 0 | — | — |
| Kimi-K3 | `kimi-k3_retry05` | 108 PASS / 10 FAIL | COMPLETE | 7.5 | 无 | **2.5** |
| DeepSeek-V4-Pro-0813 | `deepseek-v4-pro-0813_retry05` | 95 PASS / 23 FAIL | COMPLETE | 22.0（D 截到 0） | G4 FAIL −2 | **0** |
| Qwen3.8-max | `qwen3.8-max_retry04` | 92 PASS / 26 FAIL | COMPLETE | 22.0（D 截到 0） | 无 | **0** |

三个模型 mandatory 均无 UNRESOLVED，全部 FAIL 均已判档，条件覆盖率 1.0。118 条中由程序判定约 74 条，其余交 Judge。Kimi 旧的 release04 结果（10 分）保留为历史，已证实含误判，不再使用。

本次修复（在已有文件上原地修改，不另建冻结版本，按用户 2026-11-17 指令）：

1. **阴影渐变口径**（用户澄清）：SR-16.C3/C6/C9 的 check 改为“阴影宽度从上一条凸出尖角一侧向另一侧逐渐变窄直至消失，呈楔形；宽度均匀、只在垂直于边缘方向由深变浅的不满足”。生成提示词不含规则，模型输出不受影响；`preparation/rules_clarification_01.json` 记录新旧文本，provenance 绑定时把它反向还原，必须复现生成冻结的规则哈希 26d36509…，篡改即拒绝。
2. **程序判定**（`case_program_proofs.py` 2.1 + `case_dom_facts.py`）：文案、编号/图标字符、左右顺序、中轴、对齐、字号比较、三行结构、文字深浅、色带拼接缝隙、阴影楔形（逐列测阴影宽度与暗化量）、渐变深浅方向（单独渲染色带比较两端亮度）。测量不确定时交回 Judge，不判 FAIL。
3. **Qwen 结尾句字体**：结尾句是链接两侧的裸文本、没有独立元素；改为用 CDP 直接读这些文本节点实际渲染的字体，全部 Indie Flower 才判 PASS。
4. **程序 FAIL 写明失败成员**，严重度判档才能拿到依据（此前出现 FAIL 未判档）。

Judge 已证实的不可靠点（都已改由程序判）：Kimi 与 DeepSeek 的阴影被照抄成“楔形”判 PASS；DeepSeek/Qwen 第 2 条渐变方向在两次运行中一次 PASS 一次 FAIL。

已知局限：
- 严重度由 Judge 判档，同类事实可能落在不同档次。例如 Qwen 编号偏离中轴的四条有 medium 也有 severe。不同运行之间档次也有波动。本轮未改协议，也未调档。
- Judge 与被测模型 Qwen3.8-max 是同一模型，这项风险未处理，需要用户决定。
- DeepSeek 和 Qwen 的扣分都超过 10，D 被截到 0，两者在本案例上无法区分。这是计分规则的结果，不做调整。

费用：轮次已结算 18.96 元，未知预留 12.67 元，合计占用 31.63 元（上限 35 元，剩余 3.37 元）。以 `COST_SUMMARY.json` 为准。

Judge 请求量：判定提示词模板未变（sha `32d1191c…`），只有三条阴影条件各多 63 字。因为程序判定过滤了大量任务，每次判定阶段的输入 token 从约 9.8 万降到约 5.4 万（GT 99,338 → 54,961；Kimi 97,820 → 53,190），降幅约 45%。

本节为实施结果，尚未经独立 Review 和用户验收。这些运行目录、账本和旧 release 已在 2026-11-30 重评时删除，费用结转见 `cases/case-213-T1/evaluation/EVALUATION_NOTES.md`。

## 本轮得分：合并裁定分（2026-11-17 用户决定；2026-11-24 改为分段连续扣分）

本轮得分采用合并裁定分，流水线正式分（Kimi-K3 2.5 / DeepSeek 0 / Qwen 0）只留档。

**合并裁定**：同一处实现造成的并列失败合为一组，每组只判一档。

**复核改判**：两处判定经用户核实，由 PASS 改为 FAIL。
- DeepSeek 宽屏色带的尖角与斜边重叠：共 7 条，并为一组，判重档。
- Kimi 代码中的 `2n` 不是等宽字体：判轻档，取 0.5。

**分段连续扣分**（2026-11-24 起）：每档只限定扣分范围，档内取连续值。
- 轻档：0.25–0.75
- 中档：0.75–1.25
- 重档：1.25–1.75

这是首次实施，各组的档次和扣分值由 Claude 亲自裁定，覆盖原来的固定档值 0.5 / 1 / 1.5。

| 对象 | 最终 FAIL | 组数 | 扣分 | D | 门禁 | 本轮得分 |
|---|---:|---:|---:|---:|---|---:|
| Kimi-K3 | 11 | 5 | 3.65 | 6.35 | 无 | **6.35** |
| DeepSeek-V4-Pro-0813 | 30 | 8 | 8.10 | 1.90 | G4 −2 | **0** |
| Qwen3.8-max | 26 | 7 | 7.55 | 2.45 | 无 | **2.45** |

更多内容见 [case-213 评测报告](cases/case-213-T1/评测报告.md)，包括合并规则、各组的档内取值依据、误判原因分析和全部 118 条判定表。机器可读记录见 `cases/case-213-T1/evaluation/round_final_score.json`。

运行目录没有改动。合并规则和分段连续扣分只在本轮使用，还没有写入项目决策；本节没有经过独立 Review。

## case-217（2026-11-24 首评，2026-11-29 原批次重评，Claude 执行）

规则 2026-11-29/30 修订为 13 Requirement / 56 Evidence（原 SR-12 打散到各体块，SR-11.C5 拆为 C5/C6），单视口 1280×900。按用户要求在原批次内覆盖重建 `release_candidate_05.json` 并覆盖重评三份输出；2026-11-30 最后一次改为判定时同步判档（DEC-052）后再覆盖重评：GT_retry05 56 PASS；validation_05 / ready_05 尚未冻结，三份输出在候选包下评测。计分改为模块封底：页面与构图 1.5、平台 1.5、塔楼 4、朝向与门洞 2、署名区 1，D1 = Σ max(0, 上限 − 模块扣分)。

| 对象 | 扣分合计（连续） | D1（模块） | 门禁 | 本轮得分 |
|---|---:|---:|---|---:|
| Kimi-K3（不开推理） | 21.43 | 2.5 | 无 | **2.5** |
| Qwen3.8-max | 24.48 | 2.5 | 无 | **2.5** |
| DeepSeek-V4-Pro-0813 | 27.9 | 2.5 | G4 −2 | **0.5** |

- Kimi-K3 按用户 2026-12-01 决定以不开推理输出计分（同一候选包下评测，覆盖 `paid_runs/kimi-k3` 旧规则结果）；开推理输出（上一次 8.2）只存档。Kimi-K3 平台 SR-04.C1/C2/C5 与 Qwen 同类误判（侧面脱离，Judge 理由只复述条件），用户 2026-12-01 确认改判 FAIL，4.0 改为 2.5。
- 判档由判定该条的 Judge 在同一回答里看截图给出（DEC-052：定档→档内下/中/上段→两位小数），程序 FAIL 另发只判档任务，合并组取最大值；Judge 实际只用了 7 个固定值（中段一律取档中点），没有做到段内连续取值；按用户 2026-12-01 指示，68 条 FAIL 改由 Claude 在档内逐条给两位小数，作为正式判档（Judge 原值保留为 judge_value）。三份在平台、塔楼、朝向门洞三个模块都扣到 0，得分不变。与上一次相比 Judge 改判较多（Qwen 平台四条、DeepSeek 三条 FAIL→PASS）；Qwen 平台 SR-04.C1、C2、C5 经用户复核改回 FAIL（平台没有厚度，Judge 理由只复述条件），流水线 4.0 改为 2.5。门洞 SR-11.C5/C6 改为案例程序先判，测不准交回 Judge。规则修订、计分模块（DEC-050）与门洞程序阈值都在看过输出后确定，已在规则 revisions 与报告中注明。
- Judge 现存台账 2.49 元（含 Kimi 不开推理 0.52 元），另有覆盖或删除的台账约 7.82 元，合计约 10.31 元，上限 20 元。

详见 [case-217 评测报告](cases/case-217-T1/评测报告.md)。未经独立 Review 或用户验收。
