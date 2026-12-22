# CSS folded poster effect

> **2026-12-22 起按案例构建流程重做（DEC-054）。** 沿用现有 `ground_truth.html`。按用户要求（“如果已有旧文件，就先删除旧文件，再生成新文件”），旧流程的 `input.json`、规则草稿（原在 `versions/pre-dec054/`）、`input_problem.md` 和 `review_20261124/` 已删除，需要时从 git 历史取回。

来源：<https://codepen.io/lynnandtonic/pen/PoZpjOr>（作者 lynnandtonic，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C037；档位：T1（**暂定**，依据入库时的来源源码；`ground_truth.html` 完成后按 GT 的驱动方式重新判定，必要时用 `registry.py retier` 改名）。
- 特色：折痕海报、纸面光影

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做，每步做完停下等用户。

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 由 `source.html` 复制后只删 CodePen 样板，样式、结构、图片、文案一律不动。完整差异见 [review_20261222/source_to_gt.diff](review_20261222/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`stopExecutionOnTimeout` 脚本，`<body translate="no">` 改为 `<body>`，删除脚本块里的 `//# sourceURL=pen.js` | CodePen 样板，与作品和评分无关（用户同意删除） |
| 外链的 `reset-2.0.min.css` 改为内联 `<style>`，内容原样（2026-12-22） | 用户：“把外链样式表内联，窄屏保留现状。” GT 自检 G4 要求页面 CSS 内嵌；三个宽度截图逐像素不变 |

- **保留：** CodePen 重置样式表 `reset-2.0.min.css`（作者在 pen 设置里选用的重置，影响默认边距等版式，属于作品的一部分；2026-12-22 按用户要求由外链改为内联，内容不变）；脚本块里只剩作者署名注释，没有可执行代码；三张海报图片（assets.codepen.io）。
- **静止状态：** 来源本身没有动画、过渡和交互，默认画面就是静止画面，无须另选。
- **档位复核：** GT 无动态、无交互，仍为 **T1**，目录名不变。
- **确认 GT（2026-12-22）：** 见 [review_20261222/static_check.md](review_20261222/static_check.md)。渲染正确。用户定：“把外链样式表内联，窄屏保留现状。”已把重置样式表原样内联，改前改后三个宽度的截图逐像素相同；窄屏横向滚动保留。

## 案例构建进度（DEC-054）

| 步 | 产物 | 状态 |
|---|---|---|
| 准备：确认 GT | [review_20261222/](review_20261222/static_check.md) | 用户已定两处，重置样式表已内联 |
| 第一步 | [input_full.json](input_full.json) | 用户通过（2026-12-22） |
| 第二步 | [rules_drafts/manual_v1/](rules_drafts/manual_v1/review.md) | 用户通过（2026-12-22），模块上限 1 / 1 / 8 |
| 第三步 | [input.json](input.json)、[input_condense.md](input_condense.md) | 用户通过（2026-12-22） |
| 第四步 | [consistency_review.md](rules_drafts/manual_v1/consistency_review.md) | 用户确认方案（“按方案改”），规则已改 |
| 冻结 | 规则 manual_v1（62 条）`rule_status: FROZEN_BY_USER_INSTRUCTION`，台账 `frozen` | 用户 08:49Z：“好，开始进行完整的自动化评测流程。注意：1. GT自测环节花费不超过1元。如果超过，你就亲自担任Judge，完成剩余条件和判档。被测模型输出还是要由API来评测。2. 注意之前探讨过的提示词冗余问题”；预算 08:55Z：“现在开始没有总额，只有单份输出评测花费和GT自测花费”（每份输出 3 元） |
| 评测定稿 | [评测报告](../../evaluations/R02_20261117_static-v3/cases/case-248-T1/评测报告.md)：kimi 8.95、qwen 6.9、deepseek 3.8，台账 `reported` | 用户 09:33Z：“这改判变化很大，请你再次复核一遍，确认评分合理，不要出现过松或过紧的现象”；09:40Z 确认二次复核：“确认” |
