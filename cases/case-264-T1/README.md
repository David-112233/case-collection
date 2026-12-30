# Paper cutout parallax

来源：<https://codepen.io/Enrichr-Dev/pen/yyMGqWe>（作者 Enrichr-Dev，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C063；档位：T1（按 GT 判定：GT 去掉了自动漂移、指针视差和星点闪烁，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：品牌页、镂空纸层

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，用户 2026-12-27 已通过（“通过，三处都改”） |
| `rules_drafts/manual_v1/` | 第二步：`eval_rules.json`、`review.md` 和生成脚本，用户 2026-12-27 已通过（“通过，上限按建议”） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照，用户 2026-12-27 已通过（“通过，开始第四步”） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：三方一致性检查；用户 2026-12-27 “都按清单改”，5 条规则已改 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 要求开始构建（原话：“请你新开10个对话，继续按顺序进行案例构建。四步走”）。四步已完成，用户 2026-12-27 看过本地截图后已冻结 GT、`input.json` 和规则（“截图没问题，冻结”）。评测准备、发布包和 GT 自检已完成（67 条全部通过，规则未改），等生成额度，见 [评测记录](../../evaluations/R02_20261117_static-v3/cases/case-264-T1/evaluation/EVALUATION_NOTES.md)。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 删除作者脚本；脚本算出的各层颜色直接写进 CSS，尺寸单位改为等值的 `1vw` | 持续动画和视差去掉后不再需要脚本 |
| 删除洞底的星点（来源由画布随机绘制） | 又小又淡，大多被纸、阴影或文字盖住，无法评测。用户 2026-12-27 原话：“通过，三处都改” |
| 删除品牌名自己的 `text-shadow`，整组文字的投影保留 | 字是用渐变底色镂出来的，这层阴影会盖在字上，把米白色压灰。用户原话同上 |
| 页面四角由 16 像素圆角改为直角 | 圆角外露出近黑的底色，是来源作为组件嵌入时留下的。用户原话同上 |
| 删除纸层的过渡、抓取手形指针和不再使用的 `data-speed` | 没有状态切换和拖动 |

- **静止状态：** 停在作者为“减少动态效果”设置准备的静止状态：所有纸层居中、不偏移不倾斜。
- **保留的交互：** 无。来源的指针视差是持续跟随，已删除。
- **外部资源：** 只有 Google Fonts 的字体样式表（Parkinsans、Bebas Neue 等）。
- **窄屏：** 按视口宽度自适应，不需要处理。
- **来源自带、未改：** 纸洞随窗口比例拉伸，窄屏时变成竖长的椭圆（来源就是这样），未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：input_full.json（2026-12-27）

[input_full.json](input_full.json) 按“页面整体 → 最深处的底面 → 纸层 → 纸层的阴影 → 品牌文字”写，大小以约 1280×900 的页面为准。

- **核对方法：** 这次没有用浏览器截图。形状、位置、颜色和阴影由 GT 代码里的数值算出，并用图形库按同样的数值重画了 1280×900、1920×1080、375×667 三张图来对照。文字用的是同一套 Google Fonts 字体文件。
- **动效检查（读代码）：** 没有脚本、动画、过渡、悬停或点击变化，没有声音。外链只有 Google Fonts 字体样式表。
- **GT 问题：** 星点、品牌名阴影、页面四角三处，用户同意后已改，见上面的改动表；完整版里相应的两句（星点、四角）已删。
- **第二步时更正的两句：** 3.8 原写最外面两圈的右侧都只在上下两角露出，按 GT 数值重算，第七圈只有中间一小段伸出页面，第八圈才是只露两角，已分开写；2.2 删去“往下逐渐变亮”，因为文字的投影也压暗了底面中段。

## 第二步：规则（2026-12-27）

见 [rules_drafts/manual_v1/review.md](rules_drafts/manual_v1/review.md)：10 条 Requirement、67 条条件，其中 13 条是合并条件。模块和上限由用户 2026-12-27 定：“通过，上限按建议”（页面整体和底面 0.5、纸层和阴影 6.5、品牌文字 3）。

## 第三步：input.json（2026-12-27）

见 [input_condense.md](input_condense.md)。规则没有改动；67 条在 input.json 里的来源见 [final_sources.py](rules_drafts/manual_v1/final_sources.py)。
