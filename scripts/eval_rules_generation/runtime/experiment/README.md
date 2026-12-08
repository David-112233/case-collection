# 15 案例现有输出的初版实验评分

> **历史实验，不是现行评分口径。** 本目录是 DEC-030 探索实验的记录（含外观 0.4 / 动态 0.4 / 静态 0.2 权重、Codex 外观分、Claude 判定与旧公式对照）。现行评分按 DEC-038 执行，见 [评测流程 v6](../../../../docs/evaluation_pipeline_v6.md)；其中的严重度判档已由 `runtime/severity.py` 正式复用。

本目录执行 DEC-030 授权的探索实验：15 个案例、DeepSeek/Qwen 各一份当前 HTML，共 30 份。HTML 不重生成、不修补。正式科研验收和人机一致性验证尚未完成；这里的分数不是可靠性验证结论。

## 计分口径

- 程序/API 负责功能 Evidence 判定，Codex 不替代运行时裁判；Codex 仅按本轮明确授权给外观初版分。
- 已确认失败的每项 Evidence 由 GLM 判轻/中/重，分别扣 0.5/1/1.5。同一 Evidence 一次判档，同一 Requirement 内不同失败 Evidence 累计；本轮不封顶、不截零。
- 静态、动态各从 10 分减去该维度累计扣分。综合分为 `0.4×外观 + 0.4×动态 + 0.2×静态 − 2×独立普通门禁违规项数`。没有某维度 Requirement 时，按其余维度原权重归一；有要求但未决不能当作缺少维度。
- 门禁与 Requirement 的同一直接事实只扣一次。单有 `overlap_with` 不是同一事实的证明。DEC-029 明确的上游阻断仍按具体下游条件判定，不做跨 Requirement 根因去重。
- 必需条件、门禁或失败严重度仍未决时，完整综合分为空；确认失败的条目仍可判档。旧 Requirement 公式结果保留作对照。

口径见 `experiment_policy.json`、项目 `DECISIONS.md` 的 DEC-030。分母、门禁和未决信息随报告保存，不能只看一个总分。

## 从第 6 步到第 16 步

| 原步骤 | 本轮运行内容 | 主要交付 |
|---|---|---|
| 6 共享执行能力 | 复用已编译条件、GT 语义参考、场景计划；规则定位提案加完整 API 身份核查；独立采证与判定分层 | `multi_capture.py`、`multi_resolver.py`、`resolve_api.py`、`multi_judge.py`；004 复用已有运行器 |
| 7 自检/反例 | 与实际修复匹配的定向检查；004 对原 4 项未决补 Judge 验证 | 原始 GT 请求/回复、定向测试；不代表所有案例语义可靠性通过 |
| 8 Judge 协议 | 精确原条件、完整对象组/状态、证据引用与缺口；大请求按实际样本窗口观察，再根据全部窗口作整体判断 | 请求、原始回复、校验结果、调用身份；人评协议与双人标签本轮暂缓 |
| 9 版本绑定 | 每次运行绑定实际 input、规则、采样计划、HTML 与配置；来源变化即拒绝混用 | `run_manifest.json`、004 release；本轮没有正式科研发布声明 |
| 10 接收/预检 | 原 HTML 原样保存；读取实际浏览器和来源，不编造生成时间 | `original.html`、`subject_manifest.json`、环境记录 |
| 11 门禁 | G1–G4 有限源码/浏览器检查，专属 G5 读取原 Gate 与证据走 API；保留独立归因 | `gate_results.json`、`case_gates/` 原始调用 |
| 12 目标指派 | 从模型实际 DOM 库存建立候选，API 核实完整语义身份并保留多余对象、歧义；GT 选择器不充当模型选择器 | `target_bindings.json`、身份 API 记录 |
| 13 独立采证 | 真正的静态测量、物理交互、滚动和时间采样；单独记录环境/目标/采样不足 | `evidence_packet.json` 或 004 的 `collection-01/evidence_package.json`，PNG 和动作轨迹 |
| 14 Evidence 判定 | 确定性谓词与 GLM 多模态 Judge；原条件整体保留，不按句号拆分 | `evidence_verdicts.json`、逐项 `judge/` |
| 15 聚合/归因 | 保留 Requirement 汇总、具体条件失败和同时存在的缺口；精确事实归因 | `requirement_results.json`、`attribution.json`、旧公式 `score_result.json` |
| 16 实验计分 | API 对确认的失败判档，合并 Codex 外观分，计算三维实验分和分布 | `severity_results.json`、`experiment_result.json`、简短 Markdown 记录、汇总 JSON/CSV/PNG/SVG |

## 实际入口

在仓库根目录用项目 `.venv`。新采证和补采使用新目录，不覆盖前次原始证据。

```powershell
$env:PYTHONUTF8='1'
# 已准备案例的独立采证；显式指定本次批次和新目录后缀。
.\.venv\Scripts\python.exe -B -m scripts.eval_rules_generation.runtime.experiment.multi_capture_batch --cases 120 116 --suffix _new --judge-config scripts/eval_rules_generation/runtime/experiment/judge_config_long.json

# 对某份完成的采证包执行功能 Judge。
.\.venv\Scripts\python.exe -B -m scripts.eval_rules_generation.runtime.experiment.multi_judge --case cases/case-120-T1 --capture-dir cases/case-120-T1/evaluation_runtime/experiment_v1/qwen_capture_new --out cases/case-120-T1/evaluation_runtime/experiment_v1/qwen_judged_new --config scripts/eval_rules_generation/runtime/experiment/judge_config_long.json --workers 2

# 读取明确批次中已完成的功能结果，判档并生成报告。
.\.venv\Scripts\python.exe -B -m scripts.eval_rules_generation.runtime.experiment.finish_scores --all-ready --config scripts/eval_rules_generation/runtime/experiment/judge_config_long.json
```

`visual_manifest.json` 保存本轮 30 份对象的身份与截图路径；`visual_scores.json` 是逐图给出的初版外观分及理由。指定其他运行目录时，在明确批次清单里给 `run_directory`，不要依靠“目录最新”混用对象。完成且声明 `parent_run` 的后继判定可接续旧版；未完成的后继不会挤掉已完成记录。

004 的采证复用 `runtime/evaluate.py --existing-output ... --model-id ...`，接续 Judge 由 `judge_case004.py` 读取同一原始采证包。`--resume-from` 只补原运行未决的 Judge 条件，同一包中完全相同请求且已经校验通过的回复可复用；拒绝跨来源或模型身份复用。`judge_config_long.json` 使用 180 秒等待；实际仍出现长时延后，新增任务可用 `judge_config_patient.json` 的 360 秒等待，不重启已运行成功的调用。

GLM-5.2 的实际图片请求返回“不支持图片输入”端点错误，已按授权回退 GLM-4.6V。配置只保存非秘密模型参数；凭据由程序从环境加载。失败调用也保留，不把重试成功当作独立重复实验。

## 本轮实际修复的采证和接口问题

静态补采由 `stable_capture.py` / `supplement_static.py` 执行：连续三次完整事实一致，并核对截图前后状态；单纯等待或截图文件存在不算稳定。补包保留旧样本 ID、图片字节和来源链，条件链接改用本次有效观测。大对象组只放宽采证等待预算，不改变判定容差。

API 容量不足时使用 `lossless_wire.py` 的可逆表示，或逐像素核验后删除同一原生截图的重复裁图。全部对象、状态、事实仍保留。超大证据包采用流式读写/摘要，减少内存峰值；不靠截断文本或丢弃成员缩小包。

case-105 的不支持环境分支在实际 Firefox 环境中通过独立能力探针确认后采样；case-070 的横向滚轮补采关闭浏览器历史横滑手势，实际 URL 轨迹证明原先的导航来自浏览器。两者均有案例目录内的适配脚本与环境记录，不修改被测 HTML。采证器不会因“没有滚动范围”就跳过真实滚轮尝试，也不会仅因没有位移就自动判 FAIL。

覆盖校验按当前条件的必需对象、状态和关系上下文进行。只有全部必需覆盖已建立时，额外状态或冗余滚动视图的局部不足才不构成独立缺口；API 的成员 FAIL 和真实未决原样保留。`revalidate_case004.py` 可用修正后的校验器回放已保存的原始回复，不增加 API 调用、不人工修改成员结论。

case-116 的擦除入口由单独 API 读取完整 DOM、作者 CSS、隐藏/伪元素范围及实际状态图确认。只有取得可追溯的缺失证书后，`case116_presence.py` 才形成直接缺失和具体受阻条件的判定；绘画痕迹是否已经形成仍用其自身证据独立判断，不把缺按钮传播到整条动态链路。

目标身份若后来证实错误，其相关旧 PASS 和 FAIL 都必须失效，使用正确对象的新采证重新判定；不能只修旧 UNRESOLVED。新的严重度也必须绑定新失败事实。调整采证器寻找对象的方式不改变原条件、预期值或容差。

隐藏的原生控件可以通过浏览器实际关联的 `label` 激活。`pointer_area.py` 只查真实控件、子孙或原生关联标签的可命中区域，执行物理点击，不强制赋值 `checked`。快照分别保留控件和所有关联标签的尺寸、样式、伪元素及当前勾选值；隐藏控件的零尺寸不自动代表可见开关的尺寸。没有真实命中区域仍是采证未决。

## 查看进度和结果

- `multi_capture_batch*.json`：采证任务结果；“有采样记录”不等于 Judge 已证明充分。
- `multi_judge_batch.json`：功能判定队列。
- `score_outputs/finish_status.json`：每份结果路径、已处理数量和完整分数量。
- 各案例 `evaluation_runtime/experiment_v1/`：该案例的原始采证、API 调用、判定和报告。案例专属补采适配也放该案例目录。

箱线图只纳入对应指标有完整结果的输出，并显示实际数量；未决不能补成零或按已测比例放大。初版外观是统一首屏的单次观察，部分案例补看长截图，不能代表完整动态过程，也不是独立人评标签。
