# Responsive infographic/ CSS variables, grid layout

> **2026-12-22 起按案例构建流程重做（DEC-054）。** 沿用现有 `ground_truth.html`，已重新确认 GT（[review_20261222](review_20261222/static_check.md)），按用户决定改了两处（见下方改动表），并写好第一步 [input_full.json](input_full.json)，等用户审核。旧流程的 `input.json`、规则草稿和 `input_problem.md` 已删除（git 历史里可找回）；旧的 GT 记录 `review_20261124/` 暂时保留。本文下面“input 草稿（2026-11-24）”一节已过时。

来源：<https://codepen.io/thebabydino/pen/eQvWLB>（作者 thebabydino，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C040；档位：T1（**暂定**，依据入库时的来源源码；`ground_truth.html` 完成后按 GT 的驱动方式重新判定，必要时用 `registry.py retier` 改名）。
- 特色：彩色折纸条、交替折角

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做，每步做完停下等用户。

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 由 `source.html` 复制后只删 CodePen 样板，样式、结构、文案、字体与图片引用一律不动。完整差异见 [review_20261124/source_to_gt.diff](review_20261124/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical，`<body translate="no">` 改为 `<body>` | CodePen 样板，与作品和评分无关（用户同意删除）。来源没有脚本 |
| 2026-12-22：`html` 的 `height: 100%` 改为 `min-height: 100%` | 页面比内容矮时，最后一张卡片贴着页面底边、投影被切掉。用户原话：“两处都改”。改后高屏截图逐像素不变，矮屏底部多出约 16 像素间距 |
| 2026-12-22：删除 `@media (max-width: 15em)` 文字缩小到 0.75em 的断点 | 约 240 像素以下才生效，实际遇不到。用户原话同上 |

- **静止状态：** 来源本身没有动画、过渡和交互，默认画面就是静止画面，无须另选。
- **保留不动：** Google Fonts 的 KoHo 字体样式表；页面背景图（s3-us-west-2.amazonaws.com 上的 `kreator_rockharz_july_2018.jpg`，上面盖一层 80% 白）；两个断点（39em、15em；15em 已于 2026-12-22 删除）；卡片里的水果 emoji；内联样式里未被使用的 `--idx` 变量；选择器 `article :after`（带空格，作用于卡片内所有子元素的 `::after`，来源如此）。
- **档位复核：** GT 无动态、无交互，仍为 **T1**，目录名不变。
- **自检：** 见 [review_20261124/static_check.md](review_20261124/static_check.md)。已用云端浏览器经 raw.githack.com 在 1280、600、500 宽下核对：KoHo 字体和背景图都加载，宽屏胶囊卡片与窄屏横条两套版式渲染正常，GT 不需要修改。

## input 草稿（2026-11-24，duet，已过时）

旧流程的 input.json 和 input_problem.md 已于 2026-12-22 删除，见上方说明。

## 第二步规则草稿（2026-12-22，duet）

用户通过第一步（“通过”）后，按“开始第二步”由 input_full.json 写出 [rules_drafts/manual_v1/](rules_drafts/manual_v1/review.md)：9 条 Requirement、103 条 Evidence，由 `build_rules.py` 生成。合并了哪些条件、没合并的和较难判定的见 review.md。模块上限由用户定为页面 1.5、卡片 8.5（“按 1.5 和 8.5”）。下一步第三步，等用户通过。

## 第三步精简改写（2026-12-22，duet）

用户通过第二步（“可以，开始进行第3步”）后，把 input_full.json 精简改写为 [input.json](input.json)（11 段），删句与改写对照见 [input_condense.md](input_condense.md)。规则没有改动，来源仍指向 input_full，第四步一致性检查后再改到最终 input。

## 第四步一致性检查（2026-12-22，duet）

检查清单与修改结果见 [consistency_check.md](consistency_check.md)。用户确认“可以，按照这个方案改”后：input.json 删去底色两半各自的细微渐变；规则拆开取值不同的 9 处、放宽 3 条、来源改到最终 input，共 120 条。GT 未改。冻结由用户做。

## 冻结（2026-12-22）

用户 09:14Z：“可以，请你继续进行完整的自动化评测流程……”。规则 manual_v1（120 条）、input.json、GT 按原话冻结，在生成和读取任何模型输出之前。评测在 `evaluations/R02_20261117_static-v3/cases/case-251-T1/`。
