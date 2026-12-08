# 多案例实验采证

`multi_capture.py` 接收已有 A–D 准备产物和原始 HTML，程序复制原件、枚举实际 DOM、生成定位证书，然后执行已声明的采样计划。无 Codex 功能判定，无 API 判分；模型采证可调用 API 辅助确认未决对象身份。目标证书与 `independent-evidence-packet/1.0` 均可交给现有 Judge 层。

```powershell
.\.venv\Scripts\python.exe -B -m scripts.eval_rules_generation.runtime.experiment.multi_capture --case cases/case-120-T1 --subject <原始HTML路径> --model deepseek --out <全新运行目录>
```

配置默认从 GT 身份参考生成并保存在运行目录；各例 `evaluation_runtime/experiment/target_config.json` 为当前配置快照。模型选择器只由实际模型 DOM 生成，GT 选择器不进入模型证书。颜色、尺寸、正确文案、预期成员数不会被当作成员合格性过滤器。组保留实际 DOM 顺序和额外成员；软几何、文字与有限结构用于身份定位。

当前定位只支持已列明的 DOM 家族、父子范围及软身份模式。不同 DOM、隐藏状态和无语义标记的游戏对象可能未决，不能据此判模型缺失。API 可提供现有候选 ID，再由 `certificate_from_assignments` 核对；程序可用 `resolve_inventory(..., seeded_targets=...)` 展开已确认父目标的完整实际成员。零面积变换容器保留，绘制事实由后代和实际截图说明。

模型默认把规则定位作为提案，再由 `identity_audit.py` 对完整目标身份作一次 API 核查。真实批次发现了“已解析”却把不同语义对象绑定为同一父容器/对象组的问题，因此不能只复核原先未决的目标。审计保留完整候选、后代文字、父子关系、原 HTML/CSS 与实际图；不按预期数量、尺寸或正确属性筛选。API 失败时保留原提案供排查，活动目标置为未决。使用本目录 `judge_config.json`，可用 `--judge-config` 指定；显式传入已核实证书时不重复审计。`--no-api-resolve` 及 GT/合成诊断不自动调用；这种诊断不证明语义身份已获核实。超出完整库存请求容量时保留未决，不截断库存冒充完整定位。

`identity_supplement.py` 支持一个未决目标的有界补采。190 的 API 曾把“六个独立 DOM 数字窗”、137 的 API 曾把“十二个包装容器”当作身份门槛；这类已观察到的错误可用案例运行配置明确实际载体与等效分组，再由 API 重新确认现有候选。程序不代替 API 指派，不改条件；原已解析目标不可重指派。补包追加真实观测，保留原样本与资产 ID，并记录具体修正目标和替换的采样状态。

身份修复后，旧样本中该目标的原空 U 占位保存到 `historical_unresolved_targets` 并附父包哈希；旧样本不追认新目标身份，也不回填事实。任何旧非空观测或已解析目标都禁止按此方式改写。新目标的判定只能使用真实追加样本；没有补到的状态仍是缺口。

动作只对已解析目标执行；当前计划内尚未支持的环境分支或无法执行的动作保留缺口。绝对时间 `since_navigation_ms` 使用实际 `performance.now()` 等待并记录迟到，不伪造阶段。采证保留原生滚动条；这项启动设置不等于已证明每个模型都支持真实滚动条拖动。

静态初始态使用 `StableRecorder`：暂停文档时间动画，轮询字体加载，再按政策取得连续相等快照，并核对截图前后的完整观测。只有真实通过才记录 `stability=PASS`，原始前后快照保存在 `stability/`。动态状态继续记录实际时间，不能把移动画面冒称稳定。Firefox 的字体等待使用有界状态轮询，不依赖禁用页面 JS 时可能挂起的 Promise。

116 的 3750 个探针曾因完整快照耗时而超过 5 秒采证预算。超过 1000 探针时只把等待预算扩到至少 30 秒；其他页面如果首次短窗口不足，也允许一次 30 秒窗口重试。仍要求原定连续相等次数和截图前后一致，分别记录原政策、首轮错误与实际预算；预算用尽仍为未决。

历史包可用 `supplement_static.supplement(case, base, patch, out)` 只补静态。合并保留旧样本和图片 ID/字节，新静态追加新 ID，条件链接指向有效新观测；父目录及原包 SHA 保留在 `supplement_provenance`。该过程不改旧包，也不重跑动态。105 的已补环境分支必须作为 base 保留。

含成员索引的游戏路径仅操作实际目标库存，不自动证明跨实现的棋盘坐标、盘片次序或获胜路径等价。实际命中或路径适用性没有证实的失败路径不得判模型 FAIL；Judge 需结合轨迹、状态、目标和截图验证这一点。

116 的 `case116_canvas_plan.py` 提供有限运行计划适配：在实际绘画区域的六个归一化位置移动鼠标，保留进入、离开、累计与擦除状态，避免把 GT 网格节点索引直接当作另一实现的位置。条件原文不变，擦除目标未决时仍不执行点击。通过 `--plan` 加载的有效计划保存在运行目录，Judge 必须使用这份计划核对包哈希。

输出包括原始 HTML、subject/run manifest、定位证书、初始图、Evidence Packet、PNG 和逐场景进度。后续调用：

```python
from scripts.eval_rules_generation.preparation.multi_case.handoff import judge_handoff
envelope = judge_handoff(plan, packet, evidence_id, run_directory)
```

该接口保留条件原文、sampling limits、缺失状态和成员；`CAPTURE_COMPLETED` 只表示声明的链接齐全，不证明条件满足或采证语义充分。

定向检查：4 项单元测试通过；120 的 GT 集成烟测覆盖 14 目标、41 条件、1 样本、16 图片。11 例身份烟测见 `multi_reference_smoke_v2.json`；有未决的复杂游戏定位需要 API 身份回退或保留未决，不能据此宣称完整评分已通过。
