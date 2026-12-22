# case-247 评测记录（R02_20261117_static-v3）

- 规则：`rules_drafts/manual_v1`（242 条，用户 2026-12-22 09:17Z 冻结，生成前）。模块上限 M1 背景与页面 0.5 / M2 右下角按钮 1 / M3 投影 0.5 / M4 工作室 8。
- 发布包：`runtime/release_candidate_01.json`（RUNNABLE_CANDIDATE）。评测准备照 case-243（SwiftShader、固定区域放大图、`--evidence-file`）和 case-237（点击定位器、动作态放大图）改写；6 条程序判定（SR-01.C3、DR-01.C1/C2/C3、DR-03.C1/C6），GT 与 8 种合成变体单测见 `preparation/technical_tests_program_proofs.json`。
- 提示词冗余控制：每个静态状态一张整页图 + 一张 2 倍房间区域放大图；动作态每态一张视口截图 + 一张同区域 2 倍放大图；不附原始 html/body 采证事实；严重度单理由；每个动态规则状态读固定的一组截图，同状态的条件同批。
- 生成：`generation/case-247_3models_non_thinking_20261222_01`，三模型关推理均 COMPLETE，kimi 0.90、qwen 0.58、deepseek 0.19 元（每份在用户 09:36Z 定的 2 元生成额度内）。
- GT：门禁全过（normalize.css 已内嵌，G4 通过）。接口第一批 HTTP 400，运行时把 0.739 元按未知计费保留并停下；同一请求单独重发一次正常（0.153 元，见 `diagnostics/gt_batch001_transport_400.json`），确认是偶发。按用户原话“剩余没判完的条件你亲自做Judge来评”，GT 程序判 6 条、Claude 判 236 条，全部通过（`agent_judge_gt/gt_supplement.json`）。release_ready 未写（GT 运行记录是 PARTIAL）。
- 模型 Judge：每份 3 元上限。运行时把每个 16 条的固定批拆成 10+6 两次请求，三份分别在 2.46 / 2.50 / 2.28 元时到上限，kimi 52、qwen 44、deepseek 45 条没送出。用户 10:06Z 选“我来判”，没有补判运行。
- kimi 的按钮没有 `.btn` 类，落在页面左上角且无图标；定位器只在右下角找按钮，44 条动态条件采证被挡（评测侧缺口），由 Claude 点 kimi 自己的按钮补判。
- 裁定：`adjudicate_round_score.py` → `round_final_score.json`。第一遍 kimi 1.7、qwen 0、deepseek 0.5；用户 10:13Z “再复核一遍”，第二遍：kimi 书桌垂直于左墙（SR-14.C1 中档 1.0，四条连带偏差记 DUPLICATE），kimi 缩放 DR-05.C3/C4 作为近景缺失的结果降到 0.25，qwen SR-01.C1 由 1.3 降到 0.25（背景色源码正确、被同一比例错误盖住）→ kimi 1.2、qwen 0.25、deepseek 0.5。已扣满的模块里 Judge 给的档值没有逐条压低，不影响分数。用户 11:04Z 再次“再复核一遍”，第三遍按 SVG 源码坐标逐条核对 kimi 的全部通过项，新增 9 处不满足（牌子宽高比、画不是正方形、搁板高度、桌面高度、桌腿无竖柱、横脚长度、主显示器立柱、立柱位置、椅子高度），更正墙高比例为 0.63（降到 0.25），横脚方向改回 PASS；kimi 工作室模块扣分 11.55 超过上限 → kimi 0.5、qwen 0.25、deepseek 0.5。用户 11:07Z 第三次“再复核一遍”，第四遍查判得过紧的地方：kimi 投影逐像素看和地板连着，SR-03.C2 由 0.5 降到 0.25（投影模块得 0.25）；两根看不见的显示器立柱只扣一次（SR-16.C7/C8 记 DUPLICATE）；qwen、deepseek 拿分的通过项复查不变 → kimi 0.75、qwen 0.25、deepseek 0.5。kimi 工作室模块扣分 11.05，即使去掉全部取轻档下沿 0.25 的边缘项也有 9.55，仍超过上限 8。用户 11:08Z “确认”，第四遍分数定为最终分，阶段记为 reported。
