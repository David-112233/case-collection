# CSS Shapes Forest Collection

来源：<https://codepen.io/pehaa/pen/ExjzwKy>（作者 pehaa，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C217；档位：T3（按 GT 判定：点击后画面整体切换并保持，按难度模型 v2.1 为 T3）。
- 特色：森林解构／灌木遮熊／部件散开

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
| 删除拆开和拼回的过渡，点击后直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 森林场景：松树、灌木、云和十几种动物前后遮挡，熊只露出上半身，下方是 “Click me” 按钮。
- **保留的交互：** 点 “Click me”，场景直接拆成三行的方格图鉴，每格一个完整的动物或植物；再点一次拼回森林。
- **外部资源：** Google Fonts 的 Holtwood One SC 字体样式表。
- **窄屏：** 全部尺寸用 vmin，窄屏自动缩小，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
