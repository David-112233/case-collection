# case-269 R02 评测记录

执行：Claude；截图由 GitHub Actions 的共用工作流 `case-shots` 截取（ubuntu-24.04，Chromium 151.0.7922.34）。规则 `rules_drafts/manual_v1/eval_rules.json`，101 条，全部静态；模块上限 1 / 3 / 6。用户 2026-12-28 03:42Z：“冻结，做到 GT 自检停”。

**现状：准备、发布包和 GT 自检已完成，停在生成模型输出之前，等用户说有生成额度。**

2026-12-30 用 GitHub Actions 的截图整套重做了 GT 自检（用户：“现在你让现有任务中受限于截图方法而没有做的工作全部补做一下”）。2026-12-28 的那次是在云端容器的命令行里启动浏览器截的图，不算正式结果，已被这次的记录替换。

## 准备（preparation/）

- **各案例相同的代码：** 建声明、分批、采集、受预算约束的运行脚本与 case-260 同一套；软件渲染、裁掉页面藏起来的溢出、把备注发给 Judge，用公共代码 `scripts/case_tools/evaluation_common/`。
- **本案例专门写的代码**（用户原话：“每个案例特殊的代码一定逐案例生成，不能复用”）：
  - 截图计划：1280×900 用于全部条件；1920×1080 和 375×667 只用于 SR-01.C7（居中）、C9（大小不变）、C11（不滚动）。
  - `case_page_facts.py`、`case_program_proofs.py`：由程序判 12 条（SR-01.C1、C3、C6–C11，SR-02.C1–C4）。从截图上找出插画，量它的位置、大小、四周有没有边框或阴影，在烟囱右侧取一条天空逐行读颜色；滚动用真实滚轮和按键测。不看选择器和代码结构，拿不准的交给 Judge。
  - `picture_view.py`、`judge_images.py`：插画只有约 300 像素见方，舷窗 8 像素、饰带 6 像素，所以给 Judge 附一张整幅插画的原生 4 倍放大图（按插画位置裁，插画过大时降低倍数）。只问页面底色、位置、大小和滚动的 6 条不附。
  - `build_light_plan.py` 的两条说明，来自规则文件的通用口径，原来不会发给 Judge：“前”“后”指船头、船尾哪一端（13 条），放大图上不到一像素的边缘过渡色不算描边或阴影（3 条，其中 SR-01.C6 在 GT 上由程序判掉）。
- `test_program_proofs.py`：29 种页面全部符合预期（`technical_tests_program_proofs.json`），包括偏左、放到页面中间、放大、缩小、随页面缩放、压宽、换底色、加阴影、加边框、多出标题、能滚动、内层滚动、藏起溢出、单色天空、上下颠倒、从顶边开始均匀变浅、晚霞色、加一朵云、铺满整页、什么都没画；另有一种用一段 SVG 换了深浅重画同一场景，确认换一种实现也能通过。
- `light_output_token_multiplier` 为 1.3，101 条分 7 批（六批 16、一批 5），程序判掉的不再发送。
- `run_paid_evaluation.py`：GT 上限为 0，并禁止发送请求；模型输出每份 Judge 上限 3 元；占用用 `held_reserved_cny`。`GENERATION` 等用户同意生成时再补。

## GT 自检（不调接口）

- 截图：Actions 运行 52714483371（2026-12-30），29 种测试页面、发布包和 GT 采集都在同一台机器上一次跑完。整页截图三种视口与旧办法截的逐像素相同。
- 运行：`paid_runs/GT`，发布包 `runtime/release_candidate_01.json`，发出的 API 请求 0 次，花费 0 元。
- 门禁 G1–G5 全部通过。
- 101 条全部通过：程序判 12 条，Claude 对着新的整页截图、4 倍放大图和测量逐条重判 89 条。测量由 `agent_judge_gt/gt_measure.py` 直接读保存下来的 4 倍图，再与 Actions 机器上 10 倍渲染的测量（`gt_measurements_actions.json`）核对，依据见 `agent_judge_gt/gt_self_check.json`。重判时更正了一处说明：驾驶室窗左上角伸出船舱斜边约 2 像素（原写不到 1 像素），条件本来就允许稍微伸出，结论不变。
- 离线核对真正发给 Judge 的文本：89 条里 15 条带上面的说明，其余 74 条与规则一字不差。共用工作流日志里的 “Judge text” 一步列出 15 条不同，就是这 15 条带说明的，不是错误（那条命令不认识本案例的说明）。
- **规则没有发现错误，没有修改。** 规则、input、GT 与 `cases/case-269-T1/` 冻结时一致。
- 流水线自己的 `score_result.json` 显示 PARTIAL，是因为 89 条没有交给接口，不代表没通过；`release_ready_01` 因此不写（发布包只作运行记录）。

## 看模型输出时要留意（写在生成之前）

- 浪和船的前后关系最容易错：船应夹在远层和中层之间。整艘船画在浪前面时，扣 SR-05.C8，SR-11.C8、C9 不重复扣。
- 模型容易把浪画成圆顶向上的波浪或正弦线，由 SR-03.C10 判一次。
- 部件都很小，两处小斜线（SR-10.C9、SR-11.C5）要看 4 倍放大图。

## 继续时

1. 用户说有额度后，先跑 `python scripts/check_api_config.py`。
2. 生成三个模型的输出，每份上限 2 元，在 `run_paid_evaluation.py` 填 `GENERATION`，重新打包，台账改为 `generated`。
3. 对每个模型跑 `run_paid_evaluation.py --release runtime/release_candidate_01.json --subject <模型> --execute`，每份上限 3 元。
4. 逐条复核 Judge 的结论（通过的也看），给用户确认后出分。
