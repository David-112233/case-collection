# case-236 R02 评测记录

执行：Claude。2026-12-08 完成规则冻结、GT 自测、三模型生成与评测；12-22 按用户要求重新生成 qwen 并评分，GT 左肩键按用户改判通过。用户 12-22 确认全部 22 处改判（“定下并推 main”），得分已定：deepseek 7.5、kimi 5.45、qwen 2.9。

## 现状（2026-12-08）

- 规则：`rules_drafts/manual_v1`，37 条证据，用户 12-08 冻结（“确认冻结”）。
- 模块上限（用户 12-08 指定）：页面与视角 1，机身、屏幕、手柄按键、肩键与接口 7，光影 2。
- 本目录里的 input.json、ground_truth.html、rules_drafts 都是案例目录的原样副本。
- 发布包只有 `runtime/release_candidate_01.json`。GT 的 SR-07.C1 流水线判 FAIL，用户改判通过；validation_01 和 release_ready_01 按现状不写（见下文 2026-12-27）。
- 本轮得分在 `round_final_score.json`，报告在 `../评测报告.md`，状态 USER_CONFIRMED_ADJUDICATIONS（用户 12-22 确认）。

### 时间顺序（UTC，2026-12-08）

| 时间 | 事件 |
|---|---|
| 06:44:44 | 规则草稿 manual_v1 写成（89e285a） |
| 07:05:46 | 按用户审核改草稿：屏幕四周窄边，删去常识条件（cdc0d66） |
| 07:10:28 | 模块上限改为 1 / 7 / 2（c6f8abd） |
| 07:48 | 用户：“确认冻结。按高度缩放还是按短边缩放这个条件不重要。采用适合判其他条件的视口” |
| 07:49:19 | 第三个采证视口 640×900 换成 1280×640，SR-01.C2/C3 同步，这是 `RULES_WRITTEN_UTC`；随后台账记 frozen |
| 07:50:51 | 三个模型的生成请求同时发出（晚于规则写成时间），07:51:44–07:52:30 全部返回 |
| 07:58–08:04 | GT、kimi、qwen、deepseek 依次跑 Judge |

## 准备内容

- **采集**：三个静态视口 desktop 1280×800、wide 1600×800、short 1280×640（wide 和 short 只用于 SR-01.C2、C3）。DR-01 是一段动作序列：截图、静置 2 秒再截图、在页面中心移动并拖动鼠标、松开移出后截图。
- **程序判定**（`case_program_proofs.py`、`case_page_facts.py`）：
  - SR-01.C1 背景：边缘颜色一致，按色相、饱和度、明度判 PASS 或 FAIL。渐变或边缘有内容交给 Judge。
  - SR-01.C2 居中：按游戏机主体框的偏移判。明显偏到一侧判 FAIL，基本居中判 PASS。
  - SR-01.C3 缩放：比较三个视口下的包围盒。短边同为 800 的两个视口大小一致，1280×640 下约 0.8 倍，宽高比不变。
  - DR-01.C1 静止：除截图序列外，再加两次滚轮。背景不变、主体框移动且变化明显判 FAIL；所有步骤几乎不变判 PASS。背景色变了的步骤不比较主体框，交给 Judge。
  - 拿不准时一律交给 Judge。
- **定向测试**（`test_program_proofs.py`，0 API，不读模型输出）：GT 加合成变体，全部符合预期，结果在 `technical_tests_program_proofs.json`。
- **Judge 配置**：qwen3.8-max，关推理，legacy 凭据（`scripts/.env`）。
  - 冗余控制：每个静态状态只发一张整页图和一张 2 倍内容放大图（`light_document_context_only`、`case_content_zoom`），不发伪采集图（`include_capture_pseudo` false），每条只要一句理由（`light_severity_single_reason`）。DR-01 三个状态没有整页图，各发一张视口裁图（`light_multistate_crop_only`）。固定 3 批（16、16、5 条）。
  - 判档：FAIL 时 Judge 同步给出档内连续值（`continuous-band/1.0`：轻 0.25–0.75、中 0.75–1.25、重 1.25–1.75）。
- **预算**（用户 12-08：“调用费用上限设为20元”，理解为生成加 Judge 合计）：运行脚本按 20 元减去已发生的生成费用设案例上限；GT 4 元，每个模型 5.3 元。
- **计分**：运行时只给诊断分。模块上限在复核汇总时套用（`adjudicate_round_score.py`，做法同 case-230）。

## 生成

- 批次 `generation/case-236_3models_non_thinking_20261208_01`，由本案例的 `preparation/generate_batch.py` 发出。
- 复用共享的 bailian_generation 配置、轮次提示词模板、客户端和用量记录；max_tokens 16384，关推理，不重试。
- 三份都 COMPLETE、finish=stop，输出发布到 `outputs/<model>.html`。

| 模型 | 费用（元） |
|---|---:|
| kimi-k3 | 0.306 |
| qwen3.8-max | 0.174 |
| deepseek-v4-pro-0813 | 0.093 |
| 合计 | 0.573 |

## Judge 运行

| 主体 | PASS / FAIL / UNRESOLVED | 费用（元） |
|---|---|---:|
| GT | 36 / 1 / 0 | 0.511 |
| kimi-k3 | 32 / 2 / 3 | 0.502 |
| qwen3.8-max | 2 / 35 / 0 | 0.446 |
| deepseek-v4-pro-0813 | 37 / 0 / 0 | 0.323 |

Judge 合计 1.781 元，加生成共约 2.35 元，在 20 元以内，没有计费未知的预留。门禁 G1–G5 四个主体全过。

## GT 自测：SR-07.C1 左肩键

- Judge 判 FAIL（轻 0.5）：“左手柄远侧外角缺失突出的黑色肩键，仅右手柄可见肩键”。GT 截图里左肩键确实被视角挡住，右肩键可见。
- 规则这条的备注写着“完全看不见时记 UNRESOLVED，不判 FAIL”，但共享流水线只把 `check` 文字送进 Judge，备注没有进提示词。所以这是提示词缺了规则意图，不是 Judge 看错。按规则 GT 应为 UNRESOLVED，但 validation_record 要求 GT 全部 PASS，仍然写不出 validation_01。
- 这就是 12-08 之前记下的“236 左肩键”待定项，需要用户决定：把它当视角限制、视为通过继续；还是改规则或改 GT。
- 三个模型不受影响：kimi、deepseek 两块肩键都看得见，判 PASS；qwen 页面空白。
- 其余备注也不进提示词（SR-02.C4 按小键认手柄、SR-06.C9 摇杆即大键等），本轮没有改变任何结果。

## qwen 页面空白

页面只有背景。本地用 Playwright 复现，脚本报错 “Cannot read properties of null (reading 'map')”：`addFace` 收到 null 顶点，`draw()` 里对它调用 `.map` 抛错，canvas 没画任何东西。输出不引用外部资源，是输出自身的错误，35 条 FAIL 维持。

## 复核改判

做法同 case-230：用各运行自己的整页图测量（深色块尺寸）和输出源码，改判写在 `adjudicate_round_score.py` 的 ADJ 里，运行目录不改。共 11 处，见 `../评测报告.md`。

## 2026-12-22：qwen 重新生成与评分

- 用户原话：“然后case-236重新获取qwen的输出并进行评分，然后GT的左肩键视为通过。就在原任务里面进行，不要新开任务”。
- 生成：`preparation/generate_batch.py --execute --batch case-236_qwen_regen_20261222_01 --models qwen3.8-max --output-suffix _regen20261222`。同一提示词（prompt.txt 与 12-08 批次逐字节相同），关推理，COMPLETE、finish=stop，0.131 元。输出 `outputs/qwen3.8-max_regen20261222.html`，旧输出不动。
- 评分：`run_qwen_regen_20261222.py --execute`。它导入 `preparation/run_paid_evaluation.py` 原样不改（发布包锁定了这个文件），只把 qwen 指向新批次、把两个生成批次都算进 20 元上限。
- 环境：容器重建后内核构建号从 fc-v1362 变成 fc-v4990，第一次运行（`paid_runs/qwen3.8-max_retry02`）在环境检查停下，0 次调用。包装脚本接受只差内核构建号的 host_platform（其余检查必须全过），并在运行的 environment_check.json 里写明；第二次运行 `paid_runs/qwen3.8-max_retry03` 完成，Judge 0.661 元，PASS / FAIL / UNRESOLVED 为 27 / 9 / 1。重建发布包会改动 release_candidate_01 锁定、12-08 运行用过的准备文件，所以没有重建。
- qwen3.8-max 既是被测模型又是 Judge。
- 复核改判 11 处，写在 `adjudicate_round_score.py`；复核后 2.9 分，只看流水线 2.45 分。
- GT SR-07.C1：用户改判通过，记在 `round_final_score.json` 的 `gt_note`，GT 运行目录不改。validation_record 只读 GT 运行记录，所以 validation_01、release_ready_01 未写（12-27 用户定为按现状记录，见下文）。
- case-236 累计费用：生成 0.704 元，Judge 2.443 元，合计约 3.15 元。

## 2026-12-27：按现状记录，不写 release_ready_01

- 用户原话：“按现状记录”。
- 原因：`runtime/release.py` 在 v6 政策下判 READY，只看 validation 记录；`runtime/validation_record.py` 要求 GT 运行（`paid_runs/GT`）每条 mandatory 条件都是 PASS、总分 10。那次运行 SR-07.C1 是 FAIL、9.75。v6 不读人工审批记录，没有人工裁定入口。
- 不改原始运行记录（属于手工改判）；不改共享脚本（它们在发布包指纹里，会让本案例和其他案例的发布包失效）；不重跑 GT（要改冻结的 Judge 提示词，形成新发布包，与模型评分所用的 release_candidate_01 不一致）。
- 2026-12-22 核对过 release_candidate_01 的 132 个文件，哈希都没变。三个模型都在这个包下评分，不写 release_ready_01 不影响任何分数。
- 用户的改判记在 `round_final_score.json` 的 `gt_note`（由 `adjudicate_round_score.py` 生成），与 case-237、case-244 的处理一致。

## 环境

文件地图要求的环境是 Windows、Chromium 151。云端是 Linux、Chromium 152，按 round policy 环境检查过不去。

所以本案例在 `preparation/evaluation_policy_cloud.json` 放了一份 round policy 的副本。只改了 policy_id、host_platform、browser_version 三项，并在 `cloud_environment_record` 里写明来源和原因。共享的 round policy、config、scripts 都没改。

在本机按 round policy 重做时，设 `CASE236_POLICY=round`，然后依次重跑 build_case.py 的 ab、c、d 三步、build_light_plan.py 和 release。

云端运行前要先跑 `/mnt/project-files/cloud_env/setup_browser.sh`。这一步装浏览器，并把代理 CA 加进 certifi，因为 Judge 客户端不读代理环境变量。接口域名 12-08 07:38 起已放行。

## 文件

- `preparation/build_case.py`：准备文件（ab、c、d 三步）。
- `preparation/case_page_facts.py`、`case_program_proofs.py`、`test_program_proofs.py`：程序判定和定向测试。
- `preparation/build_light_plan.py`：Light Judge 计划和运行时 Judge 配置。
- `preparation/light_content_zoom.py`：内容放大，代码与 case-230 相同。
- `preparation/generate_batch.py`：三模型生成，带 20 元总上限预检。
- `preparation/run_paid_evaluation.py`：带预算的运行脚本，默认只做离线预检，`--execute` 才调用。
- `runtime/release_candidate_01.json`：发布候选包（RUNNABLE_CANDIDATE）。
- `paid_runs/<主体>/`：四次运行的全部记录；`paid_runs/judge_budget_summary.json`：Judge 费用。
- `adjudicate_round_score.py`、`round_final_score.json`：复核改判与模块计分。
