# evaluation_common：各案例共用的评测代码

用户 2026-12-27 原话：“不要进行付费评测，一样的代码就复用，每个案例特殊的代码一定逐案例生成，不能复用”。

这里只放**每个案例都一样**的代码。它单独成一个目录，不在 `scripts/eval_rules_generation/` 里：那边与主仓库逐字节一致，发布包会记录整个目录的指纹。已完成案例不使用这里的代码，记录和分数不受影响。

## 有什么

| 文件 | 作用 |
|---|---|
| `swiftshader_launch.py` | 云端没有 GPU，给每次启动浏览器加上软件渲染参数。代替各案例自带的同名副本 |
| `visible_page.py` | 整页截图会拍进页面藏起来的溢出内容。用真实滚轮和按键量出用户能看到的范围，把送给判分模型的整页图裁到这个范围 |
| `judge_notes.py` | 规则条件的备注（`note`）原来不会发给判分模型。这里把备注接在条件文本后面一起发 |
| `tests/test_evaluation_common.py` | 离线测试，不调用接口 |

## 案例怎么用

样例见 `evaluations/R02_20261117_static-v3/cases/case-258-T1/evaluation/preparation/`。

1. **引入目录：** 脚本开头加 `sys.path.insert(0, str(ROOT / "scripts/case_tools/evaluation_common"))`，删掉案例自带的 `swiftshader_launch.py`。
2. **`build_case.py`：** 把三个文件写进 `execution_support_paths`，发布包才会记录它们。
   ```python
   ['scripts/case_tools/evaluation_common/' + name for name in ('swiftshader_launch.py', 'judge_notes.py', 'visible_page.py')]
   ```
3. **`build_light_plan.py`：** `RUNTIME_KEYS` 里写本案例的静态状态和视口，再加上规则备注。
   ```python
   "visible_page": {"state_viewports": {"wide": {"width": 1280, "height": 900}}},   # 状态名和视口按本案例填
   config["condition_notes"] = judge_notes.condition_notes(rules)
   ```
   某条备注里的宽免也适用于别的条件时，用 `condition_notes(rules, {"SR-06.C8": "……"})` 补上。写哪几条由案例自己定。
4. **`run_paid_evaluation.py`：** 在 `evaluate.run` 之前调用 `judge_notes.install(judge_config)`。
5. **整页图：** 案例有自己的 `light_content_zoom.py` 时，在里面先取原来的图，再裁，然后才加放大图。没有时改为在运行脚本里调用 `visible_page.install(judge_config, subject_html)`。两种只用一种。
   ```python
   _ORIGINAL(request, directory, config)
   visible_page.cut_hidden_overflow(request, directory, config, SUBJECT_HTML)
   ```
6. **重建发布包，重跑 GT 自检（不调用接口），再检查真正发出去的文本：**
   ```bash
   python scripts/case_tools/evaluation_common/judge_notes.py <案例>/evaluation/paid_runs/GT <案例>/rules_drafts/manual_v1/eval_rules.json
   ```
   `differ_from_rules` 必须是空的。

**注意：** 把备注写进 `build_case.py` 的 `scope` 没有用。它只会存进 `request.json` 的 `judge_scope`，不会发出去。

## 哪些不放这里

采证计划、视口和状态、程序判定、变体测试、放大图的位置和做法、页面说明文字，都由各案例按自己的规则写，不从别的案例照搬。
