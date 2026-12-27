# MatryoshBox (CSS)

来源：<https://codepen.io/amit_sheen/pen/WNEOPQa>（作者 amit_sheen，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C055；档位：T1（按 GT 判定：GT 去掉了全部循环动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：套盒传送带、盖壁遮挡

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求（2026-12-27 用户通过） |
| `rules_drafts/manual_v1/` | 第二步：规则草稿和审核稿 `review.md`（2026-12-27 用户通过并定上限） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照（2026-12-27 用户通过） |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

四步已全部完成，GT、`input.json` 和规则已冻结（用户 2026-12-27 原话：“仿照case-255继续进行下一步评测。”）。评测准备、发布包和 GT 自检已完成：95 条全过，规则没有改动，没有调用接口，见 [评测记录](../../evaluations/R02_20261117_static-v3/cases/case-258-T1/evaluation/EVALUATION_NOTES.md)。下一步：等用户说有额度，再生成三个模型的输出。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除 7 段 `@keyframes` 和所有 `animation`，改为静态的位置、角度、颜色 | 准静态要求去掉循环动画 |
| 删除作者的推特按钮脚本 `twitterButton-2.1.0.js`（右下角的链接图标，同时加载 Raleway 字体和 5 张图标） | 作者推广入口，与作品无关；外链脚本也会使门禁 G4 不通过 |
| 不足 1280px 时，场景字号（所有尺寸的单位）和透视距离等比缩小 | 用户 2026-12-27 原话：“窄屏改称等比缩小可以” |

- **静止状态：** 固定在来源动画的 5.94 秒：黄盒打开，深蓝小盒正在里面，其余三个盒子沿传送带排开（用户 2026-12-27 原话：“C055也可以保留成总览图中的样子，阴影和立体感是它的难点”）。位置、盒盖角度、变暗后的颜色和地面花纹偏移都取该时刻的计算值。
- **保留的交互：** 无。
- **外部资源：** 无。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：input_full.json（2026-12-27）

[input_full.json](input_full.json) 按“页面整体 → 地面 → 盒子的共同特征 → 阴影 → 三个合着的盒子 → 打开的橙黄色盒子 → 小盒子”写，由简到难。大小以约 1280×900 的页面为准；角度、宽窄比按 GT 的几何尺寸投影计算，并与截图核对。没有交互，画面始终静止。

- **左右的写法：** 盒子没有正反面，所以这里的左右都指页面方向，文件里已写明。
- **未写入：** 浏览器拼接相交的立体面时，画面上会出现少量一两像素大的暗点（1280×900 约 24 个像素），不是设计内容。

用户 2026-12-27 原话：“通过，开始第二步”。

## 第二步：规则（2026-12-27，duet）

见 [rules_drafts/manual_v1/review.md](rules_drafts/manual_v1/review.md)：11 条 Requirement、96 条条件（第四步放宽后为 95 条）。模块上限由用户定（用户原话：“按照我说的划分模块：页面整体1分、地面和阴影3分、所有盒子6分”），每个模块对应 input_full 的整节。

用户 2026-12-27 原话：“通过，开始第三步”。

## 第三步：`input.json`（2026-12-27，duet）

见 [input_condense.md](input_condense.md)。规则条件没有改动。

用户 2026-12-27 原话：“通过，按建议，开始第四步”。

## 第四步：三方一致性检查（2026-12-27，duet）

见 [rules_drafts/manual_v1/consistency_review.md](rules_drafts/manual_v1/consistency_review.md)。同意过的放宽和清单里的 10 处（用户原话：“都按清单改”）都已改完，规则 95 条，来源换到最终 input.json。
