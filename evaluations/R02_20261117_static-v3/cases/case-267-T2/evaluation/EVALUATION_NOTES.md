# case-267 R02 评测记录

执行：Claude（云端容器，无 GPU）。规则 `rules_drafts/manual_v1/eval_rules.json`，114 条（静态 72、动态 42）；模块上限：页面背景 0.5、合拢的三明治和气泡、投影 4.5、悬停散开的三明治 5。用户 2026-12-28 03:44Z 原话“冻结，做到 GT 自检停”，规则随即冻结（提交 8a45bea5）。

**现状：评测准备、发布包和 GT 自检已完成，停在生成模型输出之前，等用户说有额度。没有调用付费接口，花费 0 元。**

截图来自 GitHub Actions（用户 2026-12-30 08:30Z 同意，原话“现在你让现有任务中受限于截图方法而没有做的工作全部补做一下，做完再重新汇报”），用共用工作流 `scripts/case_tools/actions_shots/`，自检运行 52723115566，机器是 ubuntu-24.04、Chromium 151。12 月 28 日在云端命令行里用旧办法截的图不算正式结果，已从本目录删去。

重跑：`gh api -X POST repos/david-112233/case-collection/actions/workflows/case-shots.yml/dispatches -f ref=main -f 'inputs[cases]=267' -f 'inputs[mode]=selfcheck'`，它运行 `preparation/run_browser_steps.py`；本目录已有结果时先移走 `paid_runs/GT` 和 `preparation/light_plan`。

## 准备（`preparation/`，写于任何模型输出之前）

- **截图计划（`build_case.py`）：** 1280×900 核对全部静态条件；1920×1080 只用于大小不变（SR-05.C4），375×667 只用于等比缩小（SR-05.C5），两者都用于不滚动。悬停在 1280×900 分四段：移入、移开各三次；移入和移开后约 0.1 秒、1.5 秒；停在散开的三明治中间 2 秒，再直接上移到升起的上层面包停 2 秒；两种状态各静止 2 秒。
- **操作位置（`case_actions.py`、`sandwich_picture.py`）：** 从截图里按颜色找三明治、五层、气泡、文字和投影，不用类名、id 或页面结构，GT 和模型输出用同一做法。页面上没有三明治时指向页面正中。
- **程序判定（`case_page_facts.py`、`case_program_proofs.py`）：** 规则写明由程序判的 19 条，以及“程序先判、不确定交 Judge”的 50 条里的 47 条；文字内容（SR-03.C1）、面包边颜色（SR-07.C10）、籽的颜色（DR-06.C9）交给 Judge。规则写明由 Judge 判的 45 条程序一律不判。每个尺寸都有“肯定满足”和“肯定不满足”两段范围（`BANDS`），中间交给 Judge。五层靠颜色认，颜色换得很多的三明治整体交给 Judge。
  - 看不全时不判：被上面的层压住两端的番茄、生菜不量倾斜，被页面边缘切掉的投影不量左右。
- **放大图（`detail_views.py`、`judge_images.py`）：** 整个合拢的三明治和散开的三明治（4 倍）、气泡（6 倍），另加三张局部（5 倍）：上层面包后缘、合拢时的左半边（奶酪小孔）和右半边（下层面包露出的两小块）。只附给用得上的条件；位置按三明治的比例取，对所有页面一样。
  - 只有几个像素的三处细节已在放大图上确认看得见：上层面包后缘的微亮、下层面包露出的两小块、奶酪小孔里的红色。后缘的微亮很淡，程序也会量（GT 后缘比中间亮 6 级）。
- **说明（`build_light_plan.py`）：** 规则 `render_baseline.known_artifacts` 原来不会发给 Judge，已接到相关条件后面：上层面包右侧下角的小折角（SR-07.C3、C13），投影里的孤立深色像素（SR-04.C3）。
- **改错页面的测试（`test_program_proofs.py`）：** GT、一张用 SVG 从头画的三明治、一张侧视的条状三明治、空页面，和 54 种每次改错一处的 GT，共 58 种，全部符合预期（`technical_tests_program_proofs.json`）。前三轮分别有 8、6、2 种不符，都不是 GT 的问题，修好的主要有：
  - 读图：彩色的标题字被算成食物；字太大碰到气泡边时漏掉一部分；上层面包的投影混进下层面包的投影；被遮住大半的番茄、生菜被误判成倾斜方向不对；
  - 悬停：过渡没走完就截图，误判“没有还原”；三明治自己合拢时误判成“悬停没有反应”；来回跳动时没有判出；
  - 预期本身写错或页面没造好的几种，已改。
- **公共代码（`scripts/case_tools/evaluation_common/`）：** 软件渲染参数、裁掉页面藏起来的溢出、把说明发给 Judge。建声明、分批、受预算约束的运行脚本与其它 R02 案例同一套。
- `light_output_token_multiplier` 为 1.3；预算占用用 `held_reserved_cny`；GT 上限为 0，并禁止发送请求；模型输出每份 Judge 上限 3 元。`GENERATION` 等用户同意生成时再补。

## GT 自检（`agent_judge_gt/gt_self_check.json`，不调接口）

- 运行：`paid_runs/GT`，发布包 `runtime/release_candidate_01.json`，发出的 API 请求 0 次，花费 0 元。
- 门禁 G1–G5 全部通过。
- **114 条全部满足：** 程序判 65 条，Claude 对着正式截图和放大图逐条判 49 条，依据写在 `gt_self_check.json`。
- 离线核对真正准备发给 Judge 的文本：49 条里只有 SR-07.C3、C13 多了上面写的小折角说明，其余与规则一字不差。
- **规则没有发现错误，没有修改。** 规则、input、GT 与 `cases/case-267-T2/` 冻结时一致。
- 流水线自己的 `score_result.json` 不是满分，是因为 49 条没有交给接口，不代表没通过；`release_ready_01` 因此不写。

## 看模型输出时要留意（写在生成之前）

- 手写字体从网上加载；没有加载成功时先排除环境的网络问题，不直接判不满足。
- 番茄、生菜被上面的层遮住的部分看不见，不因此判不满足。
- 用 `zoom` 等比缩小的页面在 375×667 下，整页截图会拍成 720×1281（GT 就是这样），看起来像偏在左上角；公共代码会先裁回 375×667 再发给 Judge，复核时看视口截图。
- 三明治自己合拢、来回跳动由 DR-01.C3 判，DR-02.C2 不重复扣。
- 面包歪斜的角度、宽度和层次互相有关联，复核时同一事实不要重复扣。

## 继续时

1. 用户说有额度后，先跑 `python scripts/check_api_config.py`，再生成模型输出，在 `run_paid_evaluation.py` 填 `GENERATION`，重新打包。
2. 每份输出 `run_paid_evaluation.py --release … --subject <模型> --execute`，上限 3 元；逐条复核后给用户确认。
