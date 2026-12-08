# 评测前准备：共享 A/B/C/D 工具

本目录存放多案例可复用的环境政策、显式 Evidence 声明编译器、GT参考绑定器、Schema 和有限基础谓词。案例声明、配置、编译结果及参考记录放在对应案例目录。当前实际接入 case-004；共享接口支持不同目标词表，不表示已经支持任意案例的语义或页面实现。

`compiler.py` 读取 input、已修订 manual_v1、案例显式声明及政策，不读取 GT/模型 HTML、不调用 API、不拆分自然语言句子。初稿的 Requirement 和 Mandatory Evidence 划分不变。案例作者逐项声明目标、属性、预期、谓词、状态、适用范围及所需证据；程序检查覆盖、来源版本、字面参数、逻辑目标和政策一致性。

## 文件

| 文件 | 职责 |
|---|---|
| evaluation_policy.json / policy.py | 复用 DEC-024 参数和 DEC-028 字体许可；合成页面预检，不评分 |
| compiler.py | 校验显式声明，展开已确认容差，保留源条件/逐成员依赖及能力缺口 |
| evidence_spec_schema.json / compiled_eval_rules_schema.json | 声明与编译产物的独立契约，未与旧证据包 Schema 混用 |
| predicate_catalog.json | 封闭谓词、定义、参数及 implemented/planned 状态 |
| predicates.py / colors.py | 对已经可靠采集的事实做有限判断；不定位、不采证、不聚合评分 |
| tests/test_predicates.py | 缺事实、空组、额外/重复成员、反序、颜色/单位等定向反例 |
| gt_reference.py / reference_snapshot.js | 固定GT的显式锚点绑定、初态参考特征、全页及局部参考图；不接收被测HTML |
| target_registry_schema.json / gt_reference_schema.json | C侧车注册表及参考数据契约，不改写B的逻辑声明 |
| target_resolution_policy.json | 按细则§4.4声明全局特征匹配及语义/属性/可选API辅助兜底；运行时定位器尚未实现 |
| tests/test_reference_binding.py | 合成GT中的完整对象组、歧义、共享节点、隐藏选项、越过首屏及父子归属反例 |
| capture_profiles.py / acquisition_plan.py | 显式属性采集配方、状态/成员/角色覆盖和Judge交接计划；未知属性拒绝编译 |
| sample_snapshot.js / acquisition_rehearsal.py | 纯观察已解析探针；有限动作驱动与GT准备诊断，不接收被测输出 |
| evidence_packet.py / evidence_packet_schema.json | 独立采证包、来源/状态/循环/资产校验及条件Judge输入构建；不判分、不调用API |
| acquisition_plan_schema.json / tests/test_acquisition_contracts.py | D契约与少成员/缺leave/混循环/错误actor/原生高亮错位反例 |

案例示例和重建命令见[004 A/B/C/D](../../../cases/case-004-T2/evaluation_preparation/v1/README.md)与[D采证交接](../../../cases/case-004-T2/evaluation_preparation/v1/ACQUISITION.md)。声明完整不等于语义全都正确，也不等于证据充分。`implemented`仅表示基础事实函数已有实现；正式模型定位、完整判定及正式运行仍待完成。

## D：独立采样与证据包

计划逐项保留B的原检查、目标角色、属性、量词、全部状态和依赖。11类显式配方给出原始事实、所需图片及不足边界，不按标点/关键词拆描述。状态场景由案例声明，循环基于实际完整组/选项；闭合分类状态基于全部源选项，不能用展开图片代替。少成员、少三态之一、跨成员循环或未匹配目标均保留缺口，不以空组冒充采集完成。

共享采样器通过声明读取目标词表，已验证有限的native select、hover和文档分视图驱动。当前GT诊断采集44个状态样本、455项引用图像，关联127项Evidence；其条件判定全部为空，证据充分性尚未裁判。模型输出入口须由自动定位程序/API提供经程序校验的探针，不能传入GT选择器；该正式入口/匹配执行器尚未接入。

交付`independent-evidence-packet/1.0`：提交身份、原input字段、计划身份、定位记录、每个实际状态/动作/成员的原始事实、视口/局部图片、采集缺口和逐Evidence链接。程序按条件创建Judge输入，保留首屏下方视图并裁去无关目标。当前只生成接口，不调用API；真正调用之前仍需状态/成员/资产充分性检查，兜底路线还需可靠的测量不可用证明。Collector、判定和Requirement聚合保持分离。

原生下拉在当前固定Chromium可拍到展开菜单，D已用实际选中索引打开逐项采集及开/闭像素对照验证。键盘高亮可能尚未提交到DOM，不能把它直接当作selectedIndex；已加入针对性回归。原生option的零框不是缺失证据，DOM列表和像素变化也不能单独证明展开画面覆盖/文案/对比正确。custom dropdown等未支持路径仍明确报采集缺口。

## C：GT参考与后续定位的交接

案例作者显式提供固定GT的选择器和逻辑角色；共享绑定器不分析自然语言、不推断选择器、不调用API。它先复核当前A/B和绑定声明的来源，在原定环境中渲染`ground_truth.html`，关闭页面JavaScript，等待字体与三次几何/样式稳定采样，保存元素、直接文字段、当前控件标签和提示文字的特征。图标/文案可投影到同一DOM节点；完整对象组保留实际成员和DOM次序，逐卡片对象保存父成员引用。GT选择器只用于GT，不是模型实现约束。

C保存原始DOM文字与用于定位的可见文字提示两种观察。后者排除闭合原生下拉框未显示的选项文字，避免浏览器`innerText`把全部选项混入导航栏特征。选项仍单独绑定，记录需展开采证；不由零几何框推断选项不存在。文档坐标和首屏交集分别记录；首屏以外的图像/链接仍属于已绑定对象。

`target_registry.json`将B的逻辑目标关联到`gt_reference.json`的稳定引用，并给出语义角色、作用域、参考特征和定位方法政策。后续入口必须先运行`gt_reference.py --validate-only`验证来源、引用和图像，才能读取B+C侧车；不能只信旧B产物中的`NOT_BOUND`，也不能只信注册表里的`BOUND`。B状态描述编译阶段，C检查描述当前绑定阶段。

当前共享绑定支持显式单对象、DOM全组、语义组并集、直接文字/控件投影与逐父对象子项；未宣称支持Shadow DOM、任意伪元素绘制、复杂遮挡推理或原生弹出层像素采集。`rendered`仅指有框且可见样式祖先，不证明未裁切/遮挡。C参考图不是实际被测Evidence，也不是完整GT自检。API辅助定位若启用，由后续运行程序调用，并与条件Judge分开；Codex仅参与准备。

共享政策保留细则的0.7文本/0.3几何全局指派、无文本转移权重及cost>0.5丢弃的默认定义，同时标记详细几何归一化/阈值校准和模型侧执行均未完成。身份失败保留`EVAL-ASSIGN-FAIL / UNRESOLVED`，不凭匹配失败判模型FAIL。

## 判定边界

- 全组检查必须枚举实际作用域，保留多余对象、重复成员和实际呈现顺序；不能先按预期过滤/重排。
- 对象存在谓词要求可靠语义绑定或缺失证据，找不到节点不直接 FAIL；空组不能成为全称 PASS。
- 几何关系使用显式 subject/reference/container/peers 等角色，不能根据目标数组顺序猜角色。
- 保留 exact/approximate 源口径，采用 DEC-024 的测量误差；DEC-025 的候选单项阈值不启用。rem 使用实际根字号，比率使用明确参照区域，不读 GT 定阈值。
- `hybrid` 分两类：不同必需事实按全部断言及定性 Judge 汇总；同一视觉事实仅在直接测量不可用时由授权 Judge 兜底。可靠的数值 FAIL 不允许被 Judge 覆盖，缺失采样状态也不能被 Judge 猜测补齐。
- Source dependencies 逐事实/成员保存，未解释成“上游 Requirement 全部 PASS”。DEC-029已裁定：已确认模型失败实际阻断下游mandatory条件时，下游FAIL，按各自Requirement扣分；未确认的定位/采证问题仍UNRESOLVED。编译器写明`model-dependency-fail/1.0`，后续运行时须把具体前置事实/成员/分支绑定到条件结果，不能把自然语言依赖粗略转换为整条Requirement门禁。
- 新契约不是旧 case004_evaluate.py 的输入；旧链不能通过刷新 hash 绕过版本不匹配。正式分始终为空。

DEC-029修改了政策及在用manual草稿；此前A/B/C快照须保留原版本，不静默刷新来源指纹。迁移须先复核政策影响，再重编译并更新绑定来源；各案例当前迁移状态以其准备检查记录为准。本政策的单元验证不代替案例运行准备验证。

环境预检只用内存合成页面确认固定环境、原生选择、hover/leave 与浏览器截图可运行。它没有验证原生弹出菜单截图、完整采证、GT 合规、被测输出或人机一致性。重编译可复用同配置的准备预检记录；正式运行必须重新检查真实环境。
