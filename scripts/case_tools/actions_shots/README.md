# 用 GitHub Actions 截图

用户 2026-12-30 同意所有案例用 GitHub Actions 截图。工作流是 [case-shots.yml](../../../.github/workflows/case-shots.yml)，只能手动触发，不调用任何接口，不读取也不检出 `scripts/.env*`。各案例不要再写自己的工作流。

## 触发

```bash
gh api -X POST repos/david-112233/case-collection/actions/workflows/case-shots.yml/dispatches \
  -f ref=main -f 'inputs[cases]=264' -f 'inputs[mode]=selfcheck'
```

- `cases`：案例编号，可以写多个：`453 454`、`453,455`、`453-487`（一次最多 60 个，同时跑 10 个）。用的是 `ref` 那个分支上的文件，所以先把改动推上去。
- `mode`：
  - `shots`：运行案例自己的 `cases/<案例>/review_<日期>/shot_gt.py`（有 `compare_shots.py`、`extra_shots.py` 也一起跑），再运行 `probe.py`：GT 与来源的对照图、2 倍图、实际用到的字体、打不开的图片和请求、页面报错、静置两秒画面变不变。
  - `selfcheck`：运行案例自己的一条命令取证脚本（`run_gt_capture.py`、`run_browser_steps.py`、`run_browser_steps.sh`、`capture_all.py` 或 `capture_gt.py`），得到 GT 自检要用的截图、程序判定和发布包。运行前把 `evaluation_policy_cloud.json` 里的系统、Playwright 和浏览器版本改成这台机器的。案例的脚本如果在改错测试那一步停下，会接着只跑建计划、发布包和 GT 运行，这样截图和程序判定照样有；日志里 `step` 会写明哪一步没过，要由案例自己修好再跑一次。

## 看进度

```bash
gh api 'repos/david-112233/case-collection/actions/workflows/case-shots.yml/runs?per_page=5' --jq '.workflow_runs[]|[.id,.status,.conclusion,.display_title]|@tsv'
```

某一步失败时，那个案例的任务显示失败，但已有的结果照样保存。

## 取结果

结果都在分支 `case-shots`（每个案例只留最新一次，历史里有以前的）：

- `logs/<案例>_<mode>.json`、`.txt`：哪些步骤成功、完整输出。先看这个。
- `shots/<案例>/`：`shots` 的图片、`measurements.json`、`probe.json`。
- `evaluations/R02_20261117_static-v3/cases/<案例>/`：`selfcheck` 之后的整个评测目录，路径与 main 相同。

```bash
git fetch origin case-shots
git show FETCH_HEAD:logs/case-264-T1_selfcheck.json
git restore --source FETCH_HEAD -- evaluations/R02_20261117_static-v3/cases/case-264-T1     # 放进自己的工作目录，看过再提交 main
git archive FETCH_HEAD shots/case-453-T3 | tar -x -C /tmp                                    # 只看图
```

取回自检目录前，先确认自己在 main 上没有比那次运行更新的改动，否则会被旧文件盖掉。

环境是 GitHub 的标准 ubuntu-24.04 机器，软件渲染，没有 Arial、Helvetica、Inter 等字体，用替代字体；`probe.json` 的 `fonts_used` 写明实际用了哪些。
