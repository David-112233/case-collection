# Interlocking Olymipic Rings

> **2026-12-22 起按案例构建流程重做（DEC-054）。** 沿用现有 `ground_truth.html`，从“确认 GT”开始，下一步是第一步 `input_full.json`。旧流程的 `input.json` 和规则草稿移到 `versions/pre-dec054/`，**不要参照它们写新版**。本文下面提到它们的内容已过时。

来源：<https://codepen.io/kevinleclair1/pen/XJgQrr>（作者 kevinleclair1，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（2026-12-22；入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C032；档位：T1（**暂定**，依据入库时的来源源码；`ground_truth.html` 完成后按 GT 的驱动方式重新判定，必要时用 `registry.py retier` 改名）。
- 特色：交织五环、前后交替

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做，每步做完停下等用户。

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 由 `source.html` 复制，只删了与评分无关的 CodePen 样板，`<style>` 和作品的 HTML 逐字未动。完整差异见 [review_20261124/source_to_gt.diff](review_20261124/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 `apple-touch-icon`、`icon`、`mask-icon` 三个图标链接和 `apple-mobile-web-app-title` 元信息 | CodePen 页面样板，与作品和评分无关，且是外部请求 |
| 删除 `<link rel="canonical">` | CodePen 样板；来源链接已记在本 README 和 metadata.json |
| `<body translate="no">` 改为 `<body>` | CodePen 给页面加的属性，与渲染无关 |

未改但需要知道的地方：

- **无动画、无交互。** 来源没有脚本、关键帧、过渡或悬停样式，GT 不需要固定静止状态。
- **嵌套的 `<html>`、`<head>`、`<body>`**：作者在 HTML 面板里写了整页骨架，被 CodePen 套进 `<body>`。浏览器解析时忽略多余的骨架标签，内部的 `<title>CSS z-index</title>` 落在 body 里且不显示，页面标题仍是外层的 “Interlocking Olymipic Rings”。保持原样。
- **套扣的做法**：五个整环之外，另有五个同尺寸、只有一条边框着色的“半透明环”（`overlap1`–`overlap5`）叠在对应整环上，用 `z-index` 把该环的一段四分之一弧提到相邻环之上，从而在每对相交环的两个交点上形成一上一下。
- **固定像素尺寸**：外框宽 735px、上边距 100px，不随视口缩放；视口窄于约 735px 时页面横向溢出（来源相同）。（2026-12-22 已改为窄屏等比缩小，见下节）
- **外部资源**：GT 不加载任何外部资源。

## GT 修改（2026-12-22，duet，按用户要求“都改掉”）

用户看过问题清单后要求三处都改。改前的 GT 存在 `versions/pre-dec054/ground_truth.html`。HTML 结构（含嵌套骨架）未动，只改 `<style>` 并删掉一个叠层 div。

| 改动 | 原因 |
|---|---|
| 套扣重排：基础层级蓝、黑、红为 1，黄为 2，绿为 4；叠层改为四个四分之一弧（蓝右、黑下、黑右、红下），原 `overlap1`–`overlap5` 合并为 `overlap1`–`overlap4` | 原 GT 绿红一对的上下与黄黑相反，绿环绕一圈连续两次在下面。现在八个交点：蓝/黄 上蓝下黄，黄/黑 左黄下黑，黑/绿 右黑下绿，绿/红 左绿下红；黄、绿两环一圈都一上一下交替，左右对称 |
| 黄环 `left` 100→125，绿环 350→375 | 原来下排圆心比上排两环中点偏左约 25（环宽 230），改为居中 |
| 所有尺寸乘 `--u = min(1px, (100vw − 40px) / 735)` | 原来固定 735px，窄屏横向溢出、五环被截。现在视口不窄于约 775px 时与原尺寸完全相同，更窄时整体等比缩小，不出现横向滚动 |

核对见 [review_20261222/](review_20261222/)：`check_crossings.py` 在 1280、768、500、375 宽下检查八个交点的颜色和横向溢出，全部通过（云端 Chromium 152，ANGLE SwiftShader）。截图未入库。

## 案例构建（DEC-054）

| 步 | 产物 | 状态 |
|---|---|---|
| 确认 GT | `ground_truth.html`（2026-12-22 修改，见上节） | 用户通过：“可以，开始第一步” |
| 第一步 | [input_full.json](input_full.json) | 用户通过：“可以，做第二步” |
| 第二步 | [rules_drafts/manual_v1/](rules_drafts/manual_v1/)（`eval_rules.json`、`review.md`、`build_rules.py`） | 用户通过：“可以，进入第四步……”；模块上限页面 1.5、五环 8.5（用户：“对”） |
| 第四步（预查） | 对 input_full 先查了一遍：GT 无不一致，SR-04.C2 写清交点位置（已改） | 用户要求先做第三步：“可以” |
| 第三步 | [input.json](input.json)、[input_condense.md](input_condense.md) | 用户转入第四步：“第四步是做一致性检查……” |
| 第四步 | 6 处问题与方案（宽屏占比、上排等距、三条规则界限、套扣方向不改）；改后规则来源换到最终 input | 用户：“可以，按照你的方案修改”；已改 |
| 冻结 | 规则 manual_v1（27 条）`rule_status: FROZEN_BY_USER_INSTRUCTION`，台账 `frozen`；删除旧流程的 input_problem.md | 用户 08:34Z：“删掉 然后可以开始完整的自动化评测流程。注意：1. GT自测花费不得超过1元。超过后你来亲自担任Judge。2. 注意我们之前探讨过的提示词冗余问题” |

## GT 自检

见 [review_20261124/static_check.md](review_20261124/static_check.md)。经 raw.githack.com 在云端浏览器打开 GT，在 1280 和 500 宽截图，并放大核对了八个交点，截图未入库；本地可运行 `review_20261124/shot_gt.py` 重新得到截图和测量。

## 档位复核

GT 无任何动态：无动画、无过渡、无悬停或点击效果。按难度模型 v2.1 仍为 **T1**，与目录名一致，不需要 retier。

## input

[input.json](input.json) 由 GT 写出，问题与取舍见 [input_problem.md](input_problem.md)。外观已按截图核对。阶段 `input_draft`：等用户审核 GT 与 input，规则草稿和 `generation_prompt.txt` 尚未写。

注意：入库评语认为本案复杂度明显低于参考案例，是否保留待用户定（见 input_problem.md 第 3 节）。
