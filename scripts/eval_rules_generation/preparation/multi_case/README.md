# 多案例 A–D 准备

复用case-004截止A–D的流程与文件名。此模块只准备现有已核对规则、GT身份参考、采样计划与独立证据包，不包含Astra后续模型运行链、评分或API校准。

规则设计保存在各案例`evaluation_preparation/v1/case_declarations.json`，逐Evidence显式编写原子、目标、状态与完整原文Judge条件。`compat.py`仅适配现有初稿的数据形状和明确中文数量来源；不按标点切条件、不从GT推期望。无法可靠程序判断的条件交给完整原文Judge，状态、成员或充分性缺失保留未决。

`run.py --case <case目录> --stage ab|c|d|rehearse`提供独立入口。`batch.py`检查保存产物并生成14例交接索引，`--build`仅在声明和来源仍一致时重建A–D。用项目虚拟环境以模块方式调用：

```powershell
.\.venv\Scripts\python.exe -B -m scripts.eval_rules_generation.preparation.multi_case.run --case cases/case-116-T3 --stage rehearse
.\.venv\Scripts\python.exe -B -m scripts.eval_rules_generation.preparation.multi_case.batch
```

共享动作只支持明确声明的点击、悬停、按键、物理按住/释放、实际滚动、有限wheel和拖拽、自然等待与隔离重载。大组保留全部成员事实，以完整区域图提供上下文。采证时间、未到达状态、实际输入响应及已知采样缺口进入证据包；`CAPTURE_COMPLETED`不证明视觉/时序充分性。

`coverage.py`检查每个计划采集步骤的实际实例，记录指针未命中而不猜测其原因。`handoff.py`把相关采样限制和覆盖状态带入Judge示例；未命中可能是采证坐标错误，也可能是合法操作拦截，不能直接判FAIL。大量逐格/长时序证据的分批Judge调度、当前可见数值解码和完整语义覆盖核对尚未实现，单Evidence示例不代表完整API运行能力。

GT只用于参考绑定和路径演练。模型侧候选枚举、软特征匹配、语义回退、API辅助与经过程序验证的定位证书仍是运行侧工作；严禁复用GT选择器作为模型探针。API允许在正式运行中使用，Codex只参与准备。正式规则自检/模型判定和人机一致性验证未在本轮实现；计分在共享运行器中按 Evidence 严重度执行（DEC-038）。

发现真实环境问题时可附加与原包、计划、subject绑定的`collection_environment_review.json`，保持原包不变。`environment_review.py`核对身份及精确Evidence范围；`handoff.py`对受影响项返回`BLOCKED_EVALUATOR_ENVIRONMENT`，保留UNRESOLVED而不调用判错。当前无头浏览器隐藏原生滚动条的109/070限制见对应补充审查；不能把脚本位置采样当真实拖动。`storage.py`流式保存JSON，避免大组证据序列化时生成第二份完整字符串。

定向回归位于`tests/`；每例保留与004对齐的三份test入口。当前批次真实状态见`batch_preparation_check.json`。用户已于2026-09-29通知启动135/137/149；三例A–D均已按现行input、GT和manual_v1建成并通过来源、GT绑定、采样计划检查。三例的GT自然播放诊断包均为`CAPTURE_COMPLETED`，具体定位与采证风险见各例`evaluation_preparation/v1/gt_acquisition_diagnostic/gt_acquisition_review.json`；技术关联完整不等于规则或评分可靠性验收。

135/137/149的动态计划包含`since_navigation_ms`，必须用支持实际`performance.now()`等待与延迟记录的`runtime/experiment/multi_capture.py`执行。上面的旧`multi_case.run --stage rehearse`示例只适用于其已支持的案例，不可用于这三例伪装时间状态采样。137的模型侧组定位在GT探针上已有错误的`RESOLVED`结果；135的四个大组在同一探针上仍未解析。正式被测输出的定位与判定须先处理这些评测器侧缺口，不能将其算作模型失败。
