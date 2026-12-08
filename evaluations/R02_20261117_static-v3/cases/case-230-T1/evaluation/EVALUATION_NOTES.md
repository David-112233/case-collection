# case-230 R02 评测记录

执行：Claude。结果见 [评测报告](../评测报告.md)。

## 当前一轮（2026-12-01 input）

用户 2026-12-01 修订 input，并确认了以下方案：
- SR-04.C5 改为“以左侧为轴抬起”。
- SR-05.C1—C4 保留。
- 模块计分：M1（SR-01/02/07）上限 2，M2（SR-03—06）上限 8，只算一个总分。
- Judge 同步给出档内连续值。
- 纸片颜色和渐变改由程序判。
- 在同一批次里原地修改；过期文件直接删除。

### 时间顺序（UTC）

| 时间 | 事件 |
|---|---|
| 16:03:55 | Codex 准备生成批次 `generation/case-230_3models_non_thinking_refresh_20261201_01`，input 已固定（sha 471c7b2a…） |
| 16:17:03—16:18:13 | 三个模型生成完成（关推理） |
| 16:20:22 | 规则按新 input 写成（之后又删掉了 SR-05 中重复的定义句，内容不变） |
| 之后 | 程序判定 1.1 版、发布包重建、GT 自测、release_ready_01，然后才打开三份新输出 |

生成早于规则文件。用户确认不影响评测（input 在生成前已固定），运行时在命令行内联放宽了运行脚本的时间检查，运行脚本本身没改。

这个批次的 status.json 把输出放在 `raw_output`（`original.html`）。命令行内联读取该路径并核对哈希；原文也复制到了 `outputs/<模型>.html`，覆盖 11-24 的旧输出，旧输出在生成目录的 `prior_outputs/` 里有备份。

### 修改

- **规则：** manual_v1 原地修改，案例目录和本轮次各一份，修订记在 `freeze.revisions`。SR-05 四条判定文字里重复的“外侧/内侧边缘”定义已删除；隐含要求的说明放进 `implicit_note`，不进 Judge 提示词。
- **程序判定（probe 1.1 / proofs 1.1）：**
  - SR-04.C1：取标题内容区里接近灰色像素的众数作纸片主色。≥236 判 PASS；≤220 且剖面足够判 FAIL。
  - SR-04.C2、C3：纸片横向剖面左段减右段，中位数 ≥3 且七成剖面一致时判 PASS；平坦或方向相反时判 FAIL。
  - 其余情况交给 Judge；页面上有其他可见内容时也交给 Judge。
  - 定向测试新增 grey_paper_flat、reversed_gradient 两个变体。
- **Judge 配置：** `severity_scale`、`light_inline_severity` 都设为 continuous-band/1.0，其余去冗余开关和放大图不变。Judge 每条只收到判定文字。
- **发布包：** preparation、light_plan、judge_config 原地重建；release_candidate_01、validation_01、release_ready_01 用原名重建，状态 READY（bundle d5f755ef…）。
- **删除：** 11-24 的四次付费运行（当时 0.62 元）、旧复核测量 `review/`、旧发布包、旧 light_plan 和 gt_local_01。

### 运行

| 主体 | 费用 | 流水线结果 |
|---|---:|---|
| GT | 0.19 元 | G1–G5 PASS，26 PASS（程序 13） |
| kimi-k3 | 0.22 元 | COMPLETE，26 PASS |
| qwen3.8-max | 0.17 元 | COMPLETE，26 PASS |
| deepseek-v4-pro-0813 | 0.35 元 | PARTIAL：5 FAIL，1 UNRESOLVED，G4 FAIL |

复核与计分在 `adjudicate_round_score.py` 里完成：先测量各运行整页图，再改判，再按模块计分，结果写入 `round_final_score.json`。用户 2026-12-01 确认 4 处改判，并把 Kimi、Qwen 的 SR-04.C5 改判为 FAIL（只见平移，没有抬起感），按中档 1.0 扣分，和 DeepSeek 同一现象取同一尺度。最终得分：Kimi 9.0，Qwen 8.0，DeepSeek 5.5。Judge 误判的原因分析见评测报告。

## 11-24 一轮（旧 input，已作废）

以下保留作为历史记录。对应的运行目录已删除，费用 0.62 元。

流程沿用 case-221/222：

- 整页目标，单视口 1280×900（input 只面向桌面宽屏）。
- 能确定的条件先由程序判（10 条），其余 12 条交给 qwen3.8-max · light-judge/1.2.2（拆分前 22 条；拆分后的处理见“评测后的复核”）。
- 每条 FAIL 单独判档。

结果见 [评测报告](../评测报告.md)。

## 时间顺序（UTC）

| 时间 | 事件 |
|---|---|
| 11-24 16:31:59 | `rules_drafts/manual_v1/eval_rules.json` 写成（草稿） |
| 之后 | 用户确认规则，状态改为 `USER_CONFIRMED_FROZEN`，条件文字不变 |
| 16:43:20 | Codex 发出三个模型的生成请求（`generation/case-230_3models_20261124_01/`）；DeepSeek、Qwen 几十秒内 COMPLETE，Kimi 稍后完成 |
| 之后 | 程序判定与放大图编写，用 GT 和 6 个合成变体自测（不读模型输出） |
| 之后 | release_candidate_01 → GT 付费自测 22 PASS → validation_01 → release_ready_01 → 三个模型 |

## 去冗余

- `light_document_context_only`：每个状态只发一张整页图。
- `case_content_zoom`（本案新增，见下）：再加一张内容区 2 倍放大图。
- 同一批次内，相同图片只发一次；重复的任务文字由协议内部去重（interning）。
- `light_severity_single_reason`：判档请求里与 Judge 理由重复的失败事实只发一次。
- 不附带 html/body 原始采集事实（`include_capture_pseudo=false`），不发补充滚动视图。
- `light_target_labels`：page 标签固定为“整页（白底上的 GLENN 标题及其各层）”，以免把叠层的重复字母当成标签。
- 实测：GT 两个批次各 2 张图，提示词约 2.8k 文字 token、1.7k 图片 token。

## 内容区放大图（案例本地开关）

蓝边、柔影都只有几个像素宽。`preparation/light_content_zoom.py` 包装了 `light_judge_v1_2_2._image_sources`，由 `run_paid_evaluation.py` 在本案运行时安装：

- 取整页图中与左上角背景色不同的像素，算出外接框，四周各留 24px，再用 LANCZOS 放大 2 倍。
- 不用 DOM 或选择器。
- 内容占画面超过 60% 时，或者找不到内容时，跳过放大，并记录原因。
- 只有 Judge 配置里带 `case_content_zoom` 时才生效。共享运行时文件没有改，其他案例的发布包哈希不受影响。
- 本文件已列入 `execution_support_paths`，随发布包冻结。

## 程序判定（在读任何模型输出之前冻结）

`case_page_facts.py` 在独立进程中重新渲染页面，按可见的 G/L/E/N 文字定位字母，用视口截图做像素测量，用 CDP 读取实际渲染字体。

`case_program_proofs.py` 判定 10 条：背景白、文字 GLENN、唯一标题、一行、居中、上方空白、超大、粗体、无衬线、不被裁切。

- 只在测量确定时出结论，不确定的交给 Judge。
- 依赖像素外接框的 4 条（居中、上方空白、超大、不被裁切），只在页面上没有其他可见内容时由程序判。

定向测试：`test_program_proofs.py`，0 API，结果记在 `technical_tests_program_proofs.json`。

- GT 上 10 条全部 PASS。
- 灰底、衬线细小字、靠左贴顶、换行、超出视口五个变体，都在预期条件上判 FAIL。
- 加一行其他文字的变体，像素类条件和文字类条件都退回 Judge。
- 放大图：GT 的裁切框为 [383,174,898,335]，放大后 1030×322；不开开关时只发整页图。

## 运行

| 主体 | 运行目录 | 费用 | 结果 |
|---|---|---:|---|
| GT | `paid_runs/GT` | 0.13 元 | G1–G5 PASS，22 PASS（程序 10，Judge 12） |
| deepseek-v4-pro-0813 | `paid_runs/deepseek-v4-pro-0813` | 0.21 元 | COMPLETE，G4 FAIL（代码围栏），流水线分 7.0 |
| qwen3.8-max | `paid_runs/qwen3.8-max` | 0.16 元 | COMPLETE，流水线分 9.0 |
| kimi-k3 | `paid_runs/kimi-k3` | 0.12 元 | COMPLETE，流水线分 10.0 |

## 评测后的复核

复核不调用 API，也不改动运行目录。

- `review/measure_review.py` → `review/review_facts.json`：测量各运行整页图，项目如下：
  - 纸片主色
  - 纸片内部的横向灰度剖面
  - 指定行、列上的蓝色像素段及其所在边
  - L 底边蓝边在各列的宽度
- `adjudicate_round_score.py` → `round_final_score.json`：逐条最终判定，状态 PENDING_USER_CONFIRMATION。

### 用户指示的两项改动（2026-11-24，看过输出后）

- **规则拆分：**
  - SR-04.C2 拆为“渐变”和“右侧略灰”。
  - SR-05.C1 拆为外侧右、外侧下、内侧右、内侧下四条。
  - 共 26 条，记录在 `eval_rules.json` 的 `freeze.revisions`。案例目录和本轮次副本同步修改。
- **新编号的处理：** 流水线按拆分前的 22 条运行。新编号与旧编号的对照记在 `round_final_score.json` 的 `id_mapping`。拆出来的新条件由 Agent 按实测判定。
- **连续扣分（本案首次试行）：**
  - 区间：轻 0.25–0.75，中 0.75–1.25，重 1.25–1.75。
  - 所有 FAIL 由 Claude 亲自判档、定值，覆盖流水线的固定档。
  - 共享评分政策没有改。
- **得分：** Kimi 8.25，DeepSeek 6.6，Qwen 6.0。明细见评测报告。

## 文件

- `preparation/build_case.py`：声明、绑定、采证（阶段 ab / c / d）。
- `preparation/case_page_facts.py`、`case_program_proofs.py`、`test_program_proofs.py`：程序判定。
- `preparation/light_content_zoom.py`：放大图。
- `preparation/build_light_plan.py`：Light Judge 计划，加 `--runtime` 写入 `runtime/judge_config.json`。
- `preparation/collect_gt.py`：本地 GT 采证诊断（`gt_local_01`）。
- `preparation/run_paid_evaluation.py`：付费运行入口，预算 GT 4 元、每个模型 5.3 元、全案 20 元。
- `preparation/technical_tests_01.json`：技术测试记录（95 项单元测试与定向检查）。
- `runtime/release_candidate_01.json`、`validation_01.json`、`release_ready_01.json`：发布包（2026-12-01 原名重建）。
- `adjudicate_round_score.py` → `round_final_score.json`：复核测量、改判与模块计分（2026-12-01 起不再有 `review/` 目录）。
