# 3D Modern House - Pure CSS

来源：https://codepen.io/ricardoolivaalonso/pen/yLOpNdZ

当前状态（2026-11-17）：**input 与 GT 草稿待用户审核，未冻结、无采分点、未评分。**

| 职责 | 文件 |
|---|---|
| 当前输入 | [input.json](input.json) |
| 当前标答 | [ground_truth.html](ground_truth.html)，= source.html 删去 CodePen 外链脚本一行，并按用户要求把模型左侧（页面右侧）的泳池改为两级白色台阶、衔接成连续台阶，同时去掉台阶下方透出的深色阴影层；与原作不再逐像素一致 |
| 源码审核与逐句取舍 | [review_20261117_draft/review.md](review_20261117_draft/review.md) |
| 采分点草稿 | [rules_drafts/manual_v1/eval_rules.json](rules_drafts/manual_v1/eval_rules.json)，[review.md](rules_drafts/manual_v1/review.md) |
| 完整提示词 | [case-226-input.md](case-226-input.md)（同内容 generation_prompt_v2.txt） |
| 渲染证据 | [review_20261117_draft/probe/](review_20261117_draft/probe/)，脚本 `probe_source.py`、`compare_static.py` |

original_srcdoc.html为完整抓取原文，source_original.html沿用既有入库范式（仅移除CodePen console shim）。source.html仅删除指针跟随视角的脚本（作者署名改为HTML注释保留）、`.house`的过渡和body的`cursor: pointer`；全部3D建模保留。

分类说明：2026-12-07 已按真实情况由 T6 改为 T1（指针驱动的 JS 视角已删除，画面性质与 case-224 相同），目录同步改名为 case-226-T1。
