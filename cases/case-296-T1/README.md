# A Pure CSS 3D Maze!

来源：<https://codepen.io/ivorjetski/pen/poQpveN>（作者 ivorjetski，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C124；档位：T1（按 GT 判定：GT 去掉了走动和转向，没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：第一视角迷宫／墙体纵深

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 删除进场动画和全部过渡 | 准静态要求去掉动画 |
| 删除走动、转向、升降台、画质、帮助等 40 多个单选按钮和方向键 | 迷宫走动属于复杂交互，价值保留在第一画面的纵深和光影 |
| 删除从第一个画面看不到的房间，保留的房间改用类名定位 | 看不到的部分无法评测；逐个隐藏比对确认画面不变 |
| 删除右上角作者标志和通关画面 | 作者推广入口，与作品无关；通关画面到不了 |

- **静止状态：** 固定在进入迷宫后的第一个画面：站在走廊里看向尽头，左侧有一个岔口，地面和墙面随距离变暗。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 来源在 480px 以下自带缩小，不需要另外处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
