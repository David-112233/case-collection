# Glitches in the weave

来源：<https://codepen.io/ccprog/pen/RNwMPoo>（作者 ccprog，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C056；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：经纬织纹、交替遮挡

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，用户 2026-12-27 已通过（“通过，开始第二步”） |
| `rules_drafts/manual_v1/` | 第二步：`eval_rules.json`、`review.md` 和生成脚本，用户 2026-12-27 已通过（“通过，上限按建议”） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照，用户 2026-12-27 已通过（“通过，不补，开始第四步”） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：三方一致性检查；用户 2026-12-27 “都按清单改”，14 条规则已改 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 已冻结 GT、`input.json` 和规则（“冻结并做到 GT 自检”）。评测准备、发布包和 GT 自检已完成（74 条全部通过，不调接口），记录见 [EVALUATION_NOTES.md](../../evaluations/R02_20261117_static-v3/cases/case-259-T1/evaluation/EVALUATION_NOTES.md)。自检发现断口处断开的是哪根带子写反了，用户“改正并复查”后已改 input.json 第 9 段、input_full.json 3.3.2 和 SR-06.C6。停在生成模型输出之前，等用户有额度。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除 Google Fonts 的 Medula One 字体样式表 | 页面里没有文字使用它，对画面没有作用 |

- **静止状态：** 来源本身就是静态的，不需要另选。
- **保留的交互：** 无（来源没有）。
- **外部资源：** 无。
- **窄屏：** 织纹铺满任意宽度，不需要处理。
- **来源自带、未改：** 页面比视口高 4px，但 `body` 是 `overflow: hidden`，不能滚动，看不出来，未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：input_full.json（2026-12-27）

[input_full.json](input_full.json) 按“页面整体 → 编织面 → 人像”写，由简到难。比例按 GT 的几何尺寸计算，并与约 1280×900 的截图核对。

- **动效：** GT 没有动画、过渡、脚本和悬停点击，画面始终静止，`motion_constraints` 留空，GT 不用改。
- **左右的写法：** 画面是平面的，左右都指页面方向；人像脸朝页面右侧。
- **竖长页面（用户 2026-12-27 定：保持现状）：** 页面高宽比超过约 1.23 时（如 768×1024、375×667），人像的断口和深色在肩部下方中断，下端不封口，下面仍是编织面。来源就是这样，GT 未改；完整版 3.1.3 按现状写。
- **较难看清：** 轮廓内的背景只比外面略深一点（约 #393d8a 对 #40459b），完整版 3.4 写了“只差一点，但能看出来”。
