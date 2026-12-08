# case-237 R02 评测记录

执行：Claude。2026-12-08 完成规则冻结、GT 自测、三模型评测与复核；10 处改判与得分用户 12-08 14:44 UTC 确认。

## 现状（2026-12-08）

- 规则：`rules_drafts/manual_v1`，13 条 Requirement、39 条 Evidence，用户 12-08 09:37 冻结（“冻结，开始GT自测和评分”）。
- 模块上限（用户 12-08 指定）：页面与视角 1，唱机部件 7，交互与准静态 2。
- 本目录里的 input.json、ground_truth.html、rules_drafts 都是案例目录的原样副本。
- 发布包：`runtime/release_candidate_02.json`（RUNNABLE_CANDIDATE）。GT 在它上面 39 条全过。validation_01、release_ready_01 没有写：GT 三次自测门禁 G4 都是 FAIL（GT 外链 normalize.css，被认作页面样式表），validation_record.py 不接受；用户 12-08 决定不补写。技术测试结果在 `preparation/technical_tests_01.json`。
- 本轮得分在 `round_final_score.json`，报告在 `../评测报告.md`，状态 USER_CONFIRMED_ADJUDICATIONS（用户 14:44 UTC：“确认，修改后提交到云端仓库”）。台账记 evaluated、reported。

### 时间顺序（UTC，2026-12-08）

| 时间 | 事件 |
|---|---|
| 08:49 | 用户：“开始构建eval_rules，并同步开始获取3个被测模型的输出” |
| 08:50:23 | 三个模型的生成请求同时发出；kimi、deepseek 08:51 返回，qwen 第 1 次连接错误（08:52） |
| 08:53:22 | 规则草稿 manual_v1 写成（3dd455f），这是 `RULES_WRITTEN_UTC` |
| 08:57:42 | qwen 按用户“qwen重试”重发，08:58:52 返回 |
| 08:59:10 | 模块上限改为 1 / 7 / 2（72f3dcb） |
| 09:37 | 用户冻结；台账记 frozen，再记 generated |
| 09:50 | GT 第 1 次付费运行，TLS 证书校验失败 |
| 09:55 | 用户“重跑”；GT_retry02（release_candidate_01） |
| 10:03 | GT_retry03（release_candidate_02） |
| 10:05–10:11 | kimi、qwen、deepseek 依次跑 Judge |

生成与写规则按用户指示同时进行，所以生成早于规则写成，与 case-236 的顺序不同。生成提示词只有 input，不含规则文字（`run_paid_evaluation.py` 检查 prompt.txt 不含 eval_rules、mandatory_evidence）。模块上限是在看到输出之前由用户指定的。冻结后规则和上限都没有再改。

## 准备内容

- **采集**：静态状态只有 desktop 1280×800。动态是一段动作序列：默认截图、静置 2 秒再截、点电源键、截图、静置 2 秒再截、再点电源键、截图、点刻度 5、截图、点刻度 9、截图。每次点击后把鼠标移出、等 1 秒。
- **点击定位**（`preparation/locators/`，由 `template.js.txt` 生成三份）：只用页面上看得见的文字（“power”“click me”“vol”和刻度数字）和鼠标手型找点击点，不读模型的类名或结构。
  - 电源键：在“power”文字右侧找第一个手型元素；找不到再看“click me”上方，或最大的近方形元素。
  - 刻度：找离“vol”最近的数字，在它 30px 内找最近的手型元素；没有就点数字中心。
  - 找不到返回 null，记评测缺口，不算模型失败。
- **程序判定**（`case_program_proofs.py`、`case_page_facts.py`）：
  - SR-01.C4 滚动条：有滚动条，或文档超出视口且该方向可滚动，判 FAIL；文档在视口内判 PASS。云端 Chromium 的滚动条是浮层（宽 0），所以同时看 overflow。
  - DR-03.C1 静置无动画：默认和播放两种状态各静置 2 秒、比较截图。两段都几乎不变判 PASS；连续两段都明显在变判 FAIL。
  - 拿不准时一律交给 Judge。
- **定向测试**（`test_program_proofs.py`，0 API，不读模型输出）：GT 加 8 个合成变体，点击定位在 GT 和合成页面上的结果，以及两种放大图，全部符合预期。结果在 `technical_tests_program_proofs.json`。
- **Judge 配置**：qwen3.8-max，关推理，legacy 凭据（`scripts/.env`）。
  - 冗余控制：静态状态只发一张整页图和一张 2 倍内容放大图（`light_document_context_only`、`case_content_zoom`）。动作序列的状态没有整页图，各发一张视口裁图（`light_multistate_crop_only`）和一张 3 倍内容放大图（`case_dynamic_zoom`，见下文）。不发伪采集图，每条只要一句理由。固定 3 批。
  - 判档：FAIL 时 Judge 同步给出档内连续值（`continuous-band/1.0`：轻 0.25–0.75、中 0.75–1.25、重 1.25–1.75）。
- **预算**（用户 12-08：20 元，含生成和 Judge）：案例上限 = 20 − 生成已结算 0.787 − 生成计费未知预留 0.607 = 18.606 元；GT 4 元，每个模型 5.3 元。

## GT 自测

1. **GT（release_candidate_01）**：第 1 批 Judge 调用在 TLS 证书校验处失败（SSLCertVerificationError），请求没有发出。原因是用 `python3 -I` 运行，读的是系统那份 certifi，里面没有代理根证书。两份 certifi 都补上了，`/mnt/project-files/cloud_env/setup_browser.sh` 也改为两份都加。台账上 0.631 元记为计费未知，按规则保留占用，停下问用户，用户说“重跑”。
2. **GT_retry02（release_candidate_01）**：38 PASS、1 FAIL。DR-02.C1 Judge 说点刻度后指示线没动。截图里 GT 的指示线确实从 1 转到了 5、再到 9，但它在 1280×800 下只有几个像素，Judge 拿到的只是 1 倍视口裁图，看不清。这是采证分辨率的问题，不是 GT 的问题。
3. **修正**（在任何模型评测之前）：`light_content_zoom.py` 加 `case_dynamic_zoom`。没有整页图、只有一张视口裁图的状态，再附一张该裁图内容区的 3 倍放大图，做法与静态放大图相同（按左上角背景色找内容框，不读 DOM）。原裁图照发。配置写进 `build_light_plan.py` 的 RUNTIME_KEYS，重建 `runtime/judge_config.json` 和 `release_candidate_02.json`。四个被测对象都用 release_candidate_02。
4. **GT_retry03（release_candidate_02）**：39 条全部 PASS，DR-02.C1 理由“依次点击刻度 5 和 9 后，指示线分别准确指向对应刻度并保持不动”。

## 三个模型

| 主体 | PASS / FAIL / UNRESOLVED | 门禁 | Judge 费用（元） |
|---|---|---|---:|
| GT_retry03 | 39 / 0 / 0 | 全过 | 0.496 |
| kimi-k3 | 36 / 3 / 0 | 全过 | 1.144 |
| qwen3.8-max | 37 / 2 / 0 | 全过 | 0.718 |
| deepseek-v4-pro-0813 | 37 / 2 / 0 | G3、G4 UNRESOLVED | 0.637 |

- deepseek 的 G3、G4 未决是因为 Google Fonts 样式表内容没取到，不算违规，不扣分。
- 点击定位：三家的电源键都找到了。qwen、deepseek 的刻度找到了手型元素。kimi 的刻度和数字都点不到：它的 `.tick line { pointer-events: none }` 同时作用在透明的点击热区线上，人去点也一样，本地已核实。

## 复核改判

Judge 的不少 PASS 理由逐字复述判定文字，三家同一条的理由几乎一样，比如三家的 SR-06.C2 都是“唱臂竖直向下紧贴唱片右缘，唱头位于唱片外且处于电源键上方”，而 kimi 的唱头压在唱片上、deepseek 的唱臂朝上。所以这次对照截图把 39×3 条都看了一遍，不只看 FAIL。改判写在 `adjudicate_round_score.py` 的 ADJ 里，运行目录不改。共 10 处，见 `../评测报告.md`。

## 费用

| 项 | 已结算（元） | 计费未知预留（元） |
|---|---:|---:|
| 生成（kimi 0.496、qwen 0.151、deepseek 0.140） | 0.787 | 0.607（qwen 第 1 次连接错误） |
| Judge（GT 三次 1.115，kimi 1.144，qwen 0.718，deepseek 0.637） | 3.614 | 0.631（GT 第 1 次，TLS 失败） |
| 合计 | 4.401 | 1.238 |

占用 5.64 元，上限 20 元。两笔预留都按规则留着，没有动。

## 环境

文件地图要求的环境是 Windows、Chromium 151。云端是 Linux、Chromium 152，按 round policy 环境检查过不去。所以本案例在 `preparation/evaluation_policy_cloud.json` 放了一份 round policy 的副本，只改 policy_id、host_platform、browser_version 三项，并在 `cloud_environment_record` 写明来源和原因。共享的 round policy、config、scripts 都没改。本机按 round policy 重做时，设 `CASE237_POLICY=round`，再依次重跑 build_case.py 的 ab、c、d 三步、build_light_plan.py 和 release。

云端运行前先跑 `/mnt/project-files/cloud_env/setup_browser.sh`，它装浏览器，并把代理 CA 加进两份 certifi（`python3` 和 `python3 -I` 各读一份）。release 模块要在仓库根目录用 `python3 -m scripts.eval_rules_generation.runtime.release` 运行，不能加 `-I`。

## 文件

- `preparation/build_case.py`：准备文件（ab、c、d 三步）。
- `preparation/locators/`：电源键、刻度 5、刻度 9 的点击定位脚本。
- `preparation/case_page_facts.py`、`case_program_proofs.py`、`test_program_proofs.py`：程序判定和定向测试。
- `preparation/build_light_plan.py`：Light Judge 计划和运行时 Judge 配置。
- `preparation/light_content_zoom.py`：内容放大（静态 2 倍，动作状态 3 倍）。
- `preparation/collect_gt.py`、`gt_local_01/`：GT 本地采集。
- `preparation/run_paid_evaluation.py`：带预算的运行脚本，默认只做离线预检，`--execute` 才调用。
- `runtime/release_candidate_01.json`（GT、GT_retry02 用）、`release_candidate_02.json`（GT_retry03 和三个模型用）。
- `paid_runs/<主体>/`：六次运行的全部记录；`paid_runs/judge_budget_summary.json`：Judge 费用。
- `adjudicate_round_score.py`、`round_final_score.json`：复核改判与模块计分。
