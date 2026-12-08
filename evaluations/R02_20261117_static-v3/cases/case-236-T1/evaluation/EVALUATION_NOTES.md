# case-236 R02 评测记录

执行：Claude。本文件只记到 GT 付费自测之前，还没有调用任何 API。

## 现状（2026-12-08）

- 规则：`rules_drafts/manual_v1`，37 条证据，阶段 ready_for_review，**还没冻结**。
- 模块上限（用户 12-08 指定）：页面与视角 1，机身、屏幕、手柄按键、肩键与接口 7，光影 2。
- 本目录里的 input.json、ground_truth.html、rules_drafts 都是案例目录的原样副本。
- 文件地图写的是"台账显示 frozen 之前不做步骤 4 以后"。这次是用户明确要求先做准备，所以先做了。规则一旦改动，preparation、light_plan、judge_config 和发布包都要重建。

### 时间顺序（UTC）

| 时间 | 事件 |
|---|---|
| 06:44:44 | 规则草稿 manual_v1 写成（89e285a） |
| 07:05:46 | 按用户审核改草稿：屏幕四周窄边，删去常识条件（cdc0d66） |
| 07:10:28 | 模块上限改为 1 / 7 / 2（c6f8abd），这是 `RULES_WRITTEN_UTC` |
| 之后 | 准备文件、程序判定、Light Judge 计划、release_candidate_01、GT 离线预检 |

还没有生成批次。模型输出要在规则冻结之后再生成，运行脚本会检查生成时间晚于 `RULES_WRITTEN_UTC`。

## 准备内容

- **采集**：三个静态视口 desktop 1280×800、wide 1600×800、portrait 640×900（wide 和 portrait 只用于 SR-01.C2、C3）。DR-01 是一段动作序列：截图、静置 2 秒再截图、在页面中心移动并拖动鼠标、松开移出后截图。
- **程序判定**（`case_program_proofs.py`、`case_page_facts.py`）：
  - SR-01.C1 背景：边缘颜色一致，按色相、饱和度、明度判 PASS 或 FAIL。渐变或边缘有内容交给 Judge。
  - SR-01.C2 居中：按游戏机主体框的偏移判。明显偏到一侧判 FAIL，基本居中判 PASS。
  - SR-01.C3 缩放：比较三个视口下的包围盒。短边同为 800 的两个视口大小一致，640 短边约 0.8 倍，宽高比不变。
  - DR-01.C1 静止：除截图序列外，再加两次滚轮。变化明显且主体框移动判 FAIL；所有步骤几乎不变判 PASS。背景色变了的步骤不比较主体框，交给 Judge。
  - 拿不准时一律交给 Judge。
- **定向测试**（`test_program_proofs.py`，0 API，不读模型输出）：GT 加 12 个合成变体，全部符合预期，结果在 `technical_tests_program_proofs.json`。
- **Judge 配置**：与其他 R02 案例相同，qwen3.8-max，关推理，legacy 凭据（`scripts/.env`）。每个静态状态发一张整页图和一张 2 倍内容放大图。DR-01 三个状态没有整页图，各发一张视口裁图（`light_multistate_crop_only`）。固定批次 3 个（16、16、5 条）。
- **预算**：每个案例 20 元，GT 4 元，每个模型 5.3 元，生成费用另算。
- **计分**：运行时只给诊断分。模块上限在复核汇总时套用，做法同 case-230 的 adjudicate_round_score.py。

## 环境

文件地图要求的环境是 Windows、Chromium 151。云端是 Linux、Chromium 152，按 round policy 环境检查过不去。

所以本案例在 `preparation/evaluation_policy_cloud.json` 放了一份 round policy 的副本。只改了 policy_id、host_platform、browser_version 三项，并在 `cloud_environment_record` 里写明来源和原因。共享的 round policy、config、scripts 都没改。

在本机按 round policy 重做时，设 `CASE236_POLICY=round`，然后依次重跑 build_case.py 的 ab、c、d 三步、build_light_plan.py 和 release。

云端运行前要先跑 `/mnt/project-files/cloud_env/setup_browser.sh`。这一步装浏览器，并把代理 CA 加进 certifi，因为 Judge 客户端不读代理环境变量。

## 已知风险：640×900 下 GT 贴边

GT 游戏机宽 96vmin。640×900 下宽度约占视口的 98%，右肩键被裁掉一点。程序无法量出这个视口下的居中和缩放，SR-01.C2、C3 只能交给 Judge，GT 自测时可能被判不满足。

要不要把这个视口换成 1280×640，由用户决定。换了以后 GT 不再贴边，但无法区分"按高度缩放"和"按短边缩放"。

## 调用 API 之前还差

1. 用户冻结规则（stage frozen）。规则有改动就重建准备文件和发布包。
2. 让运行的机器能连上 Judge 接口。四个配置文件已在仓库里（12-08），`check_api_config.py judge` 为 OK。但云端代理不放行这四个文件共用的接口域名（403，"no rule or network setting allows this host"），所以云端现在调不通。两个办法：在这个云端环境的网络设置里放行该域名，或者在本机按 round policy 重建后运行。
3. 运行 GT 自测：
   `python evaluations/R02_20261117_static-v3/cases/case-236-T1/evaluation/preparation/run_paid_evaluation.py --release evaluations/R02_20261117_static-v3/cases/case-236-T1/evaluation/runtime/release_candidate_01.json --subject GT --execute`
   不加 `--execute` 就是离线预检，当前结果是 PREFLIGHT_VALID。
4. GT 自测通过后写 validation_01，再出 release_ready_01，然后才生成和评测三个模型。

## 文件

- `preparation/build_case.py`：准备文件（ab、c、d 三步）。
- `preparation/case_page_facts.py`、`case_program_proofs.py`、`test_program_proofs.py`：程序判定和定向测试。
- `preparation/build_light_plan.py`：Light Judge 计划和运行时 Judge 配置。
- `preparation/light_content_zoom.py`：内容放大，代码与 case-230 相同。
- `preparation/run_paid_evaluation.py`：带预算的运行脚本，默认只做离线预检。
- `runtime/release_candidate_01.json`：发布候选包（RUNNABLE_CANDIDATE）。
