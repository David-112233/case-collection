# OKAY: CSS Poster Art

来源：<https://codepen.io/Bathansneard/pen/RwPjjKL>（作者 Bathansneard，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C053；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：OKAY厚字、字形盖压

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，用户 2026-12-27 已通过（“通过，开始第二步”） |
| `rules_drafts/manual_v1/` | 第二步：`eval_rules.json`、`review.md` 和生成脚本，用户 2026-12-27 已通过（“通过，上限按建议”） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照，用户 2026-12-27 已通过（“通过，开始第四步”） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：三方一致性检查；用户 2026-12-27 “按方案改”，11 条规则已放宽 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

GT 用户已通过（2026-12-27 原话：“没问题”）。用户 2026-12-27 已冻结 GT、`input.json` 和规则（“好的，可以冻结。然后请你复述下一步评测流程”）。评测准备、发布包和 GT 自检已完成（用户“开始，做到自检停”）：79 条全过，规则没有改动，见 [评测记录](../../evaluations/R02_20261117_static-v3/cases/case-256-T1/evaluation/EVALUATION_NOTES.md)。下一步：等用户说有额度，再生成三个模型的输出（顺序见 [AGENTS.md](../../AGENTS.md) 4.5）。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 外链 normalize.css 5.0.0 改为内联 `<style>`，内容原样 | 外链页面样式表会使门禁 G4 不通过；它把 `body` 边距清零，影响版式，所以内联而不是删除 |
| 字和边框本来就随页面宽度缩放，但厚度用 rem 写成固定值，页面越窄字越显厚。不足 1280px 时根字号改为 1.25vw，厚度也随宽度缩小 | 用户 2026-12-27 原话：“窄屏改称等比缩小可以” |

- **静止状态：** 来源本身就是静态的，不需要另选。
- **保留的交互：** 无（来源没有）。
- **外部资源：** 只有 Google Fonts 的 Montserrat 900 字体样式表（`@import`）。
- **来源自带、未改：** 海报高度由宽度决定（约 1:1.41），页面比海报高时下方露出白底，例如 500×800 时约 93px。来源在同样视口下也是这样，不是等比缩小造成的，未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
