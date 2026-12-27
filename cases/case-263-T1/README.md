# CSS Art - School Building - Fully Responsive

来源：<https://codepen.io/walickialbert/pen/OJxOOGX>（作者 walickialbert，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C062；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：学校入口、树冠盖柱

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，用户 2026-12-27 已通过（“通过，两处都修”） |
| `rules_drafts/manual_v1/` | 第二步：`eval_rules.json`、`review.md` 和生成脚本，用户 2026-12-27 已通过（“通过，开始第三步”） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照，用户 2026-12-27 已通过（“通过，不补，开始第四步”） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：三方一致性检查；用户 2026-12-27 “都按清单改”，input 2 句、规则 9 条已改 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 要求开始构建（原话：“请你仿照case-255-258，再开5个新任务分别处理case-259-263”）。四步已完成，用户 2026-12-27 已冻结 GT、`input.json` 和规则（“冻结，做到 GT 自检停”）。评测准备、发布包和 GT 自检已完成：186 条全过，没有调用接口（记录见 [EVALUATION_NOTES.md](../../evaluations/R02_20261117_static-v3/cases/case-263-T1/evaluation/EVALUATION_NOTES.md)）。下一步：等用户说有额度，再生成模型输出。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 外链 reset-2.0.min.css 改为内联 `<style>`，内容原样 | 外链页面样式表会使门禁 G4 不通过；它影响边距和行高，所以内联 |
| 两座塔楼大窗两侧的小圆点由固定 5px 改为随页面缩放（1280×900 下大小不变） | 圆点不缩放，375×667 时每列只剩 3 个，又大又稀。用户 2026-12-27 原话：“通过，两处都修” |
| 塔楼尖顶、小塔塔顶、老虎窗尖顶、山墙这几个三角形各下移 1 像素 | 它们与下方墙面之间有约 1 像素的细缝（浏览器取整造成）。用户 2026-12-27 原话：“通过，两处都修” |

- **静止状态：** 来源本身就是静态的，不需要另选。
- **保留的交互：** 无（来源没有）。
- **外部资源：** 无。
- **窄屏：** 全部尺寸用 vmin，窄屏自动缩小，不需要处理。
- **来源自带、未改：** 各小窗的竖窗棂略偏左，个别窗格有一两像素的宽窄差别。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：input_full.json（2026-12-27）

[input_full.json](input_full.json) 按“页面整体 → 地面 → 树 → 主楼 → 两端的塔楼 → 屋顶中央的小塔 → 中央的门廊 → 墙上的阴影”写。大小以约 1280×900 的页面为准，位置和比例对照 GT 代码与截图量取。左右都指页面方向，文件里已写明。

- **动效检查：** GT 没有动画、过渡、悬停或点击变化，整页静止，不需要处理。
- **GT 瑕疵：** 发现圆点不随页面缩放、几处约 1 像素细缝两处，用户同意后已修，见上面的改动表。
- **未写入：** 各小窗的竖窗棂略偏左、个别窗格一两像素的宽窄差别。

## 第二步：规则（2026-12-27）

见 [rules_drafts/manual_v1/review.md](rules_drafts/manual_v1/review.md)：15 条 Requirement、186 条条件，其中 80 条是合并条件。模块和上限由用户 2026-12-27 定：“模块改成页面背景0.5分，主楼、塔楼和中央小塔、门廊、阴影等7.5分，地面和树2分”。

## 第三步：input.json（2026-12-27）

见 [input_condense.md](input_condense.md)。规则条件没有改动；186 条在 input.json 里的来源见 [final_sources.py](rules_drafts/manual_v1/final_sources.py)。
