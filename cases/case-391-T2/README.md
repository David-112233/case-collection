# Pure CSS Bookshelf

来源：<https://codepen.io/tlauffs/pen/mdzzQZX>（作者 Tim Lauffs (tlauffs)，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C279；档位：T2（按 GT 判定：悬停只改变物体自身，按难度模型 v2.1 为 T2）。
- 特色：-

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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除书本跳动、果子掉落、瓶盖弹起、气泡和快门按下这些播完就回到原样的悬停动画 | 准静态要求去掉动画，结束后画面没有变化 |
| 删除其余悬停效果的过渡，直接到位 | 准静态要求去掉过渡 |
| 柜门悬停时，门原来的位置也算在悬停范围内 | 门滑开后会离开指针，没有过渡时会来回跳 |
| 删除标题下的作者署名和链接 | 与作品无关 |

- **静止状态：** 淡紫墙和灰紫地面前立着一只深棕色书架，右侧有投影：上层是彩色书脊和红花盆，中层是横放的书、仙人掌、试管架和三只玻璃瓶，下层是一排书和垂下的藤蔓，底部两扇柜门，柜顶放着相机，左上是标题 “Pure CSS Bookshelf”。
- **保留的交互：** 指针移到柜门上，这扇门直接滑开，左边露出纸箱，右边露出木宝箱；移到相机、试管、仙人掌、花盆、叠放的书和最右的瓶子上，对应部件直接换到另一个固定位置；移开后恢复。
- **外部资源：** 无。
- **窄屏：** 尺寸随窗口短边缩放，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
