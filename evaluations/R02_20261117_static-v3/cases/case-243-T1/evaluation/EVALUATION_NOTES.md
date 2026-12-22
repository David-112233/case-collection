# case-243 R02 评测记录（2026-12-22）

执行：Claude（云端容器，无 GPU）。规则 `rules_drafts/manual_v1/eval_rules.json`，150 条，用户 08:26Z 冻结。

## 准备（preparation/）

- 从 case-236 复制准备脚本，改成本案的视口（桌面 1280×800、窄屏 1000×800）、静止检查 dr_still（截图、等 2 秒、再截图）和 150 条设计说明。
- `swiftshader_launch.py`：云端 Chromium 默认参数会把 GT 的 3D 面整块丢掉（约 21,000 像素不同），给所有 Chromium 启动加 `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`。build_case、collect_gt、case_page_facts、run_paid_evaluation 都装上；与软件渲染参考图逐像素一致。
- `case_page_facts.py`、`case_program_proofs.py`：程序判 SR-1.1.C3（滚动条、文档尺寸、scrollTo）和 DR-M1.C1（静置 2 秒变化比例 ≤0.0005 PASS，≥0.01 FAIL），其余交 Judge。`test_program_proofs.py` 的自测全过（technical_tests_program_proofs.json）。
- 放大图（`light_content_zoom.py`）：地面铺满页面，按元素框放大没有意义，改为固定场景区域 region_fraction [0.15, 0, 0.85, 0.75]、2 倍（依据 input “工位和方柱合起来大约占页面中间一半宽、上面三分之二高”）。
- 提示词冗余控制（沿用 case-236 的讨论）：每个静态状态一张整页图加一张 2 倍放大图，不用伪截图，单一理由判档，多状态只裁剪，批次固定（19 批，每批 6 或 10 条）。

## 发布包（runtime/）

| 发布包 | 用途 | 与前一版的差别 |
|---|---|---|
| release_candidate_01 | GT 自测 | — |
| release_candidate_02 | kimi、qwen 首轮 | run_paid_evaluation.py 的模型上限 1.8 → 2.1 |
| release_candidate_03 | deepseek | 模型上限 3（用户 08:51Z：“每份输出的评测花费额度上调到3元”） |
| release_candidate_04 | kimi、qwen 补判 | 去掉 20 元总额（用户 08:55Z：“现在开始没有总额，只有GT自测和单份输出评测花费”）；加 `--evidence-file`，只把清单里的条件送 Judge |

四个发布包只差 run_paid_evaluation.py 的哈希；规则、input、GT、Judge 配置、批次计划都没变。

## 费用（按仓库本地单价折算，非发票）

| 项目 | 元 |
|---|---:|
| 生成（kimi 0.879、qwen 0.257、deepseek 0.198） | 1.334 |
| GT 自测（上限 1） | 0.284 |
| kimi Judge（首轮 1.452 + 补判 0.831，上限 3） | 2.283 |
| qwen Judge（首轮 1.476 + 补判 0.515，上限 3） | 1.991 |
| deepseek Judge（上限 3） | 2.055 |
| 合计 | 7.947 |

每次调用前预留约 0.6–0.75 元（按提示词字节、图片和 6000 输出 token 的上界），实际每批 0.07–0.17 元。首轮 kimi、qwen 在 2.1 元上限下预留不够，第 11、15 批起没有发出。

## GT 自测

接口判 16 条、程序判 2 条，共 18 条，全部 PASS，花 0.284 元。按用户“GT自测花费不得超过1块。超过的部分你亲自作为Judge进行评测。”，其余 132 条由 Claude 判，全部 PASS（`agent_judge_gt/gt_supplement.json`，每条写了依据）。

## 补判（用户 08:58Z：“不要整份重跑，只跑还没有判完的条件”）

`preparation/supplement_<model>.json` 列出首轮里没有得到 Judge 答复的条件（结果是本地占位：预算停发，或整批没发出）；Judge 自己答了 UNRESOLVED 的条件不在其中。kimi 68 条（第 11–19 批），qwen 36 条（第 15–19 批）。补判沿用冻结的批次，只送清单里的条件，运行在 `paid_runs/<model>_retry02`，所有批次第一次就通过校验。合并时这些条件取补判结果，其余取首轮结果。

## 复核

`adjudicate_round_score.py` 合并结果、写入改判、算分，输出 `round_final_score.json`。依据：各输出的整页图、3–4 倍重渲染（qwen 的 canvas 用 ctx.scale 放大，只用于查看）、输出源码。

Judge 这次明显偏宽：qwen 是 canvas 上的等轴平行投影、隔板离桌子很远，Judge 仍判透视、隔板贴桌、隔板顶方柱都通过；deepseek 的 3D 变换失效、整个场景平躺在地上，Judge 仍判隔板竖直、屏幕朝前、风车排列都通过。复核把这些改成 FAIL。

- kimi：首轮和补判合计 34 条 UNRESOLVED，全部改判（33 FAIL、1 PASS），另把 SR-2.2.C1 改为 FAIL。M1、M3、M4 在流水线里已扣过上限。
- qwen：5 条 UNRESOLVED 改判（3 PASS、2 FAIL），12 条 PASS 改 FAIL，给程序 FAIL 的 SR-1.1.C3 定值 0.25。
- deepseek：27 条 UNRESOLVED 改判（26 FAIL、1 PASS），8 条 PASS 改 FAIL。
- M1 已到 0 的模型（kimi、deepseek）没有再逐条复查 M1 的其余 PASS；M4 扣分超过上限后，其余 PASS 也没有逐条复查，这些不影响得分。

第二遍复核（用户 09:22Z：“请你复核一遍，确认各条件判定是合理的，避免出现过松或过紧的现象”）：
- 口径：条文写了“看不见的不因此判不满足”的，看不见就不扣；只有确认缺失的部件才连带判下游（DEC-029）；同一事实只扣一次（DUPLICATE）。
- 过紧改回：kimi 28 条看不见的细节改 PASS，SR-4.1.C1、SR-5.5.C10（Judge 看错）改 PASS，SR-5.3.C2 改 PASS；deepseek 底座 4 条、立柱 2 条、便签 7 条中的 6 条、SR-3.1.C4 改 PASS，SR-1.2.C1、SR-1.3.C1、SR-1.4.C3、SR-1.5.C2（椅垫被当成影子）、SR-3.1.C1 改 PASS，SR-4.4.C1 记为与 SR-4.4.C5 同一事实。
- 过松补扣：qwen SR-4.6.C7、SR-4.6.C10、SR-4.8.C3、SR-4.8.6.C6、SR-5.3.C2、SR-5.4.C2、SR-5.5.C2 改 FAIL，SR-5.2.C1 由 0.5 提到 0.8；kimi SR-4.4.C5、SR-4.7.C14、SR-4.8.6.C1 改 FAIL，SR-4.8.6.C8 由 0.25 提到 0.5；deepseek SR-1.4.C4 改 FAIL（SR-5.4.C2 第一遍已是 FAIL，维持）。
- 与第一遍相比：放宽 51 条（kimi 31、deepseek 20、qwen 0），收紧 13 条（qwen 8、kimi 4、deepseek 1）。
- 范围：qwen 150 条逐条核对；deepseek、kimi 核对全部改判、M2 各条和明显的事实错误，M1、M3、M4 已远超上限的模块里其余通过项没有逐条复查。

得分（第二遍复核后 / 只看流水线，UNRESOLVED 记 0）：kimi 0 / 0.5，qwen 0 / 8.0，deepseek 0.5 / 7.2。第一遍（用户 09:16Z 确认）是 kimi 0、qwen 0.25、deepseek 0.5。门禁 G1–G5 三份都过。用户 09:33Z 回复“定下”，第二遍的改判和分数定稿。
