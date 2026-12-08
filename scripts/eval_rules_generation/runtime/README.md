# 自动化运行器（case-004 接入）

> DEC-048 状态：新语义政策允许 JS、外部字体和图片，见[输出契约 v2](../../../docs/output_contract_v2.md)。本目录旧浏览器/网络/Gate 实现尚未完成新版接入；不能用旧限制给新规则出分。preflight 会拒绝新版政策，编译器拒绝新规则混用旧政策。以下原有执行说明仍描述历史受限运行链。

> 计分口径：DEC-038，Evidence 严重度（`evidence-severity/1.0`）。完整步骤见 [评测流程 v6](../../../docs/evaluation_pipeline_v6.md)。

本目录是步骤 6–16 的共享执行代码；案例配置、合成反例、运行证据与验收材料放在案例的 `evaluation_runtime/`。Requirements、Evidence、期望值和容差继续来自已编译的准备产物，不重切自然语言，不从 GT 添加要求。

正式运行由程序/API完成。Codex只开发、审查执行器和验证GT/合成页面。本轮没有读取或评分已有被测模型 HTML。运行器支持有限的语义 DOM、原生 select、明确几何/文本谓词及已声明 Judge 路线；自定义控件、复杂绘制和不明目标不能假装支持。

## 数据流

### 可选 light-judge/1.0（2026-11-10，提议 / 待实跑验证）

新配置使用 `judge_protocol: "light-judge/1.0"` 与 `light_batch_plan`（内嵌对象或仓库根目录相对路径）。批表通过 `light_batching.build_plan` 从冻结条件与采证位置组生成；组可跨请求边界合并，运行时只过滤及按固定顺序拆超限请求。批表的限额统一用于准备、拆分和发送；顶层重复限额须与表中一致。用于未来输出时，完整配置、批表和执行包必须在生成前冻结。

`light_judge.py` 每条 Evidence 一个任务，只发送条件/input原文、成员短标识、状态、条件用到的测量值和截图。多状态使用目标区域裁剪及一个全局视口；固定指令、可选源码和按固定采证位置选择的共用截图在请求前部。答案为 verdict、reason、failed_members、unresolved_members；只在 JSON 解析失败或缺 task_id 时重试失败任务。原本地 invoke_status 不变。单 Evidence 超限只拆可独立判定的完整成员周期；不能安全拆分的关系或单周期在本地记 UNRESOLVED。

严重度按 Requirement 合批、按 Evidence 独立判档，DEC-038计分公式不变。`release` 和运行记录保存 Judge 模型、协议及提示词 UTF-8 SHA256。旧 `compact-batched-judge/1.0` 保留原提示词、校验与测试，仅用于历史复现；不会被新协议静默替换。

Flash 历史采证的零费用请求生成、预算说明及获批后实跑入口见 [light Judge 离线工具](../../../自动化评测流程优化/scripts/light_judge_20261110/README.md)。本轮属于事后开发验证，不能宣称该批历史输出生成前已冻结。所有付费调用仍须先确认预算。

`release.validate → subject/environment → Quality Gate → target_resolver → evidence_collector → deterministic_evaluator / api_judge → causal_bindings → severity → aggregate_scores`

- `release.py` 固定源文件、代码、加载路径、依赖版本及验证依据。新1.1包按v6要求来源完整、技术验证与完整GT自检；人工一致性不再是本轮出分门槛，科研验收状态仍由用户决定。旧1.0包保留原门槛语义。空清单、路径重定向、来源变化和只改 ready 标志不能绕过校验。
- `evaluate.py` 保存原始输出的逐字节快照，先执行 Gate。G1致命失败终止正常采证；环境失败与目标歧义保持 UNRESOLVED。每次运行使用新目录，失败产物保留。
- `target_resolver.py` 对当前页面生成候选和选择器，执行GT参考特征的全局指派及语义作用域回退。保留实际顺序、额外成员和歧义，不以要求的数量/文案先筛答案。GT选择器不作为模型选择器。
- `evidence_collector.py` 复用准备阶段的明确动作计划，增加原生控件有效禁用状态、真实交互、样式/遮挡观察和资源记录。采集完成不等于证据充分。相同状态的重试保留原次记录。
- 完整文档图 `document_context` 保持固定布局视口，记录文档坐标、PNG 尺寸、成员范围和采集前后稳定性。超限或布局变化不能获得完整性认证；完整文档图不能代替原生下拉框的展开证据。
- `deterministic_evaluator.py` 对每项断言、实际成员和采样状态保留判定与引用。计算样式不能直接证明复杂合成颜色；未证实的绘制走已声明的Judge路线。
- `api_judge.py` 只判当前Evidence的明确条件；限定成员、图片、状态与返回契约，保留实际模型、请求ID、用量、原回复和重试。可靠的程序FAIL不能由Judge覆盖。复杂Evidence按明确成员/动作分区，不能截断数据或以一句check冒充执行。
- `target_roles.py` 读取与原条件精确绑定的案例角色声明，区分判断对象与必需参照。整体居中、均匀分布、共同归属保持关系判断；参照对象不承担主体的属性，但仍须完整定位、采集和共同覆盖。不从自然语言或模型输出临时猜角色。
- `judge_revalidation.py` 按声明的成员、状态、选择分支和关系上下文检查联合覆盖。冗余补图不足保留原记录，但完整证据已存在时不会自动阻断判定；真实缺失、成员未决和原 FAIL 不会因此转成 PASS。离线派生使用新目录，记录原回复和请求哈希，不覆盖历史结果。
- `quality_gates.py` 使用HTMLParser和tinycss2，有限覆盖G1–G5。G5必须有逐条禁令声明；未知语法、资源类型保持未决。
- `severity.py` 对每条已确认 FAIL 的 Evidence 判一档（轻 0.5 / 中 1 / 重 1.5），只依据该条失败事实，不改 PASS/FAIL；材料不足记 UNRESOLVED，不默认中档。输出在运行目录的 `severity/`。
- `aggregate_scores.py` 按中央政策 `preparation/evaluation_policy.json` 的 `scoring_policy` 计分：`D = max(0, 10 − Σ失败Evidence扣分)`，两维各 0.5（缺一维另一维 100%），每条独立普通门禁扣 2，G1 致命计 0；处理具体事实/成员依赖，门禁与 Evidence、Evidence 之间同一直接事实只扣一次。未判档的 FAIL 与独立 mandatory 未决都阻止发布。不计算旧公式分，不计外观分。
- `agreement.py` 读取独立人工/API标签，计算三类判定的混淆矩阵、一致率、nominal kappa与未决率。不生成、补齐或自动验收人工标签。

## 运行

在仓库根目录使用项目 `.venv`，PowerShell设置 `$env:PYTHONUTF8='1'`。依赖版本由release记录；本轮增加 `tinycss2==1.5.1`。Python入口均支持 `--help`。

```powershell
.\.venv\Scripts\python.exe -B -m scripts.eval_rules_generation.runtime.release --case cases/case-004-T2 --preparation cases/case-004-T2/evaluation_preparation/v1 --runtime cases/case-004-T2/evaluation_runtime --out cases/case-004-T2/evaluation_runtime/releases/new_release.json

.\.venv\Scripts\python.exe -B -m scripts.eval_rules_generation.runtime.evaluate --release <release.json> --gt-diagnostic --out <new_run_directory>

.\.venv\Scripts\python.exe -B -m scripts.eval_rules_generation.runtime.evaluate --release <release.json> --subject-manifest <subject_manifest.json> --out <new_run_directory>
```

GT API诊断可用 `--api-diagnostic`，该参数禁止用于被测输出。正式配置必须在冻结前启用和固定Judge。`--max-judge-evidence`仅限制本次调用数量，剩余项目保留未决，不会自动发布部分分数。`batch.py --jobs <jobs.json> --out <new_directory>`按清单批量调用相同入口。

Subject manifest的Schema在`runtime_contracts.schema.json`：必须提供当前case/input/output、原始生成Prompt哈希和路径、模型身份、生成时间及先于生成冻结的rules_bundle_id。旧输出不能通过改一个case_id套用新规则。

用户于2026-10-20授权已冻结语义规则的既有输出接入：`provenance.py`核对生成批次的input/规则/Prompt快照、冻结记录、原API响应及选用输出，生成独立1.1 subject manifest。其`evaluation_bundle_id`记录后来准备的执行包，`generation_provenance`记录原始语义冻结和生成来源；不伪造旧rules_bundle_id或倒填执行包时间。两种入口互斥，运行前后均校验来源。具体命令与当前支持范围见评测流程v6。

## 交付物与恢复

每次运行保存`run_manifest.json`、`subject_manifest.json`、`original.html`、`environment_check.json`、`gate_results.json`、`target_bindings.json`、`collection-NN/evidence_package.json`与PNG、逐Evidence判定、Judge原调用、依赖绑定、Requirement结果、归因及`score_result.json`。

同一冻结包补充验证记录时，`release --previous-release <前版文件>` 可以保留原始 `frozen_at`，同时记录新的 `issued_at` 和前版哈希。程序要求代码、规则、依赖和加载路径完全相同；任何变更都必须冻结新包，不能借此让旧输出套用新评分规则。

重试使用新运行目录，批清单可记录`retry_of`；源文件和证据不能覆盖原次记录。入口会在采集前后核对来源。恢复采用从不可变源重新执行的方式，不盲目信任半完成的浏览器状态。采集异常时保留已有结果，结构化输出失败阶段，不把异常当模型FAIL。

`validate_judge_batch.py`只允许GT/合成采证包的准备验证。`export_review.py`生成不含API判定的人工审核材料与空标签文件；正式人工验收仍需要真实评审提交。`api_smoke.py`仅验证图片传输，不能证明评分可靠性。

`calibration/export_api_labels.py` 将同版本的盲评材料与实际 Judge 运行连接到 `agreement.py`。导出会复核请求、图片、原回复与合并结果，保留调用/格式错误导致的管线未决，并记录它与模型主动回答未决的区别。人工标签始终由独立评审提交；此工具不参与正式计分，也不自动接受一致性结果。

## 验证边界

程序单测、合成反例、GT自检、API通信、人机一致性是五类独立证据。任何一类通过都不能自动替代其他类别。当前实际结果、未关闭问题和可运行release见case目录的README与validation文件；不要引用历史开发release作为最新已冻结版本。
