# Impossible Staircase

来源：<https://codepen.io/jkantner/pen/vXBPLV>（作者 jkantner，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C059；档位：T3（按 GT 判定：GT 没有动画和脚本；点击楼梯后视角保持在另一侧，再点恢复，按难度模型 v2.1 为 T3）。
- 特色：闭环楼梯、红球与缺口

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `input_full.json` | 第一步：由 GT 写的完整版需求（2026-12-27 用户通过） |
| `rules_drafts/manual_v1/` | 第二步：规则草稿和审核稿 `review.md`（2026-12-27 用户通过并定上限） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照（2026-12-27 用户通过） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：一致性检查的问题清单（2026-12-27 用户确认，已修改） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

四步已全部完成，GT、`input.json` 和规则已冻结。评测准备、发布包和 GT 自检已完成：92 条全过，规则没有改动，没有调用接口，见 [评测记录](../../evaluations/R02_20261117_static-v3/cases/case-261-T3/evaluation/EVALUATION_NOTES.md)。下一步：等用户说有额度，再生成三个模型的输出。

用户 2026-12-27 原话：“冻结，并开始评测，做到 GT 自检停”。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除红球的 `rollBall` 和传送带的 `runBelt` 循环动画及其 `@keyframes` | 准静态要求去掉循环动画 |
| 删除视角旋转和侧面变色的 0.6 秒过渡、`will-change` | 点击后直接到终态 |
| 不足 480px 宽时根据宽度缩小字号（楼梯全部用 em），箭头宽度由 118px 改为等值的 2.36em 一起缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 红球停在来源动画 42.857% 的关键帧，也就是正好压在一级台阶正中（`translate3d(3em, 5em, 3.889em)`）；连接缺口的传送带停在起始位置。
- **保留的交互：** 点击楼梯切换两个视角，另一侧能看到缺口和传送带；指针在楼梯上时，下方显示转向箭头。切换由隐藏的复选框实现，没有脚本。
- **外部资源：** 无。
- **窄屏：** 不足 480px 时等比缩小。
- **来源自带、未改：** 页面比视口高 16px，但 `body` 是 `overflow: hidden`，不能滚动，未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：input_full.json（2026-12-27）

[input_full.json](input_full.json) 的静态部分按“页面整体 → 红球 → 楼梯”写默认视角；动效部分按“转向箭头 → 切换视角 → 另一侧视角的画面 → 静止”写，缺口和传送带只在点击后出现，所以写在动效部分。比例按 GT 的几何尺寸计算，并与 1280×900 的截图核对。

- **左右的写法：** 楼梯没有正反面，左右、前后都指画面方向，文件里已写明。
- **动效核对：** 点击后直接到终态，没有过渡和连续变化；1920、1280、375 三个宽度下，再次点击后的画面与最初逐像素相同。
- **来源自带、未改，也未写入：**
  - 红球原有的一圈阴影与台阶面在同一平面上，被台阶面盖住，画面上看不到，所以需求写“没有投影”。
  - 楼梯周围的一小片黑色空白也会响应悬停或点击（有看不见的承载面），评测时只在楼梯和红球上操作。
  - 相邻方柱的共面外墙之间有极细的拼接线，是浏览器渲染造成的。

## 第二步：规则（2026-12-27，duet）

见 [rules_drafts/manual_v1/review.md](rules_drafts/manual_v1/review.md)：14 条 Requirement、92 条条件（第四步后）。模块由用户 2026-12-27 定：背景 0.5、视角与切换（两种视角）2、楼梯（两种视角）、箭头和红球 7.5。

## 第三步：`input.json`（2026-12-27，duet）

见 [input_condense.md](input_condense.md)。规则条件没有改动。

## 第四步：一致性检查（2026-12-27，duet）

见 [consistency_review.md](rules_drafts/manual_v1/consistency_review.md)。GT 和 input 不用改；规则 11 条已按清单改（93 → 92 条），来源换成最终 input.json。
