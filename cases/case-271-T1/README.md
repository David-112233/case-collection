# Opening 3D Cardboard Box Animation made with Pure CSS.

来源：<https://codepen.io/eminqasimov/pen/QoJOKY>（作者 eminqasimov，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C075；档位：T1（按 GT 判定：GT 去掉了开箱动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：闭合纸箱、顶盖接缝（采集时的描述；GT 实际是箱盖翻开的敞口纸箱）

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，用户 2026-12-27 已通过（“通过，两处都修”） |
| `rules_drafts/manual_v1/` | 第二步：`eval_rules.json`、`review.md` 和生成脚本，用户 2026-12-28 已通过（“通过，上限按建议”） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照，用户 2026-12-28 已通过（“通过，不补，开始第四步”） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：三方一致性检查；用户 2026-12-28 “都按清单改”，input 一段、规则 7 条已改 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 要求开始构建（原话：“请你新开10个对话，继续按顺序进行案例构建。四步走”）。四步已完成，用户 2026-12-28 已冻结 GT、`input.json` 和规则（“冻结，做到 GT 自检停”）。评测准备、发布包和 GT 自检已完成（49 条全过，未调接口，规则没有修改；2026-12-30 用 GitHub Actions 的截图重做，替换 2026-12-28 的结果），记录见 [EVALUATION_NOTES.md](../../evaluations/R02_20261117_static-v3/cases/case-271-T1/evaluation/EVALUATION_NOTES.md)。下一步：等用户说有额度，再生成三个模型的输出。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 删除纸箱落下、弹跳、开盖共 6 段动画，箱盖角度直接写终态 | 一次性动画去掉时长，直接到终态 |
| 删除点击页面重播动画的脚本 | 没有动画可重播 |
| 删除正面左下角“易碎”贴图（i.imgur.com 外链图片），保留纸箱底色 | 云端访问不到这张图，无法核实它的样子 |
| 六个箱面和四片箱盖改为各自定位、按前后顺序叠放；箱内竖缝后面垫 2 像素深色 | 用户 2026-12-27 同意修（“通过，两处都修”），见文末 |
| 不足 420px 宽时纸箱等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 停在来源动画结束后的状态：纸箱落地，四片箱盖完全翻开。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 不足 420px 时等比缩小。
- **来源自带、未改：** 无（两处瑕疵已修，见下面“第一步核对 GT”）。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步核对 GT（2026-12-27）

代码里没有动画、过渡、悬停效果、声音、脚本和外链资源，画面静止。来源自带两处小瑕疵，用户 2026-12-27 “通过，两处都修”，GT 已改：

| 瑕疵 | 现象（1280×900） | 改法 |
|---|---|---|
| 左后箱盖上的玫红小点 | 箱盖上斜着排开三个单像素的点，透出背景色；放大后点会出现在别的面上 | 六个箱面和四片箱盖改为各自定位、按前后顺序叠放，不再由浏览器切开拼接 |
| 箱内竖缝透出背景色 | 两面内壁之间的细线偏暗紫红，应为近黑 | 在缝后面垫 2 像素深色 |

修改前后对比：[fix_trial_before_after.png](review_20261227/fix_trial_before_after.png)（上为修改前，下为修改后）。1280×900、1920×1080、768×1024 下只有这两处及边缘共约 70 个像素变化；500×800 和 375×667 下多出几百个像素的边缘抗锯齿细微差别。

## 第二步：规则（2026-12-28）

见 [rules_drafts/manual_v1/review.md](rules_drafts/manual_v1/review.md)：8 条 Requirement、49 条条件，其中 17 条是合并条件。模块上限由用户 2026-12-28 定：“通过，上限按建议”（页面背景 0.5、箱体和箱内 5、四片箱盖 4.5）。

## 第三步：input.json（2026-12-28）

见 [input_condense.md](input_condense.md)。规则条件没有改动；49 条在 input.json 里的来源见 [final_sources.py](rules_drafts/manual_v1/final_sources.py)。
