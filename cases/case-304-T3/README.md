# CSS  refrigerator

来源：<https://codepen.io/tonkec/pen/eREBqr>（作者 tonkec，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C135；档位：T3（按 GT 判定：冰箱门和底部抽屉点击后保持打开，按难度模型 v2.1 为 T3）。
- 特色：冰箱翻门／多层货架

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
| 开关门和抽屉的动画改为直接到达终态 | 准静态要求去掉动画 |
| 删除 jQuery 外链脚本，换成一小段内联脚本，点击逻辑不变 | 外链脚本会使门禁 G4 不通过 |
| 删除不足 680px 时盖住整页的“Sorry not responsive”提示，改为不足 720px 时等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |
| 删除指向作者主页的图标链接 | 作者推广入口，图标字体也未引入，本来就看不见 |

- **静止状态：** 来源本身就是静态的，不需要另选。
- **保留的交互：** 点上门或下门，对应的门直接翻开 180 度露出层架和食物；点门内侧关上；点底部抽屉直接拉开，再点推回。
- **外部资源：** 无。
- **窄屏：** 不足 720px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
