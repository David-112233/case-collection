# CSS Only - Burger Customizer

来源：<https://codepen.io/hernandack/pen/qEEMoxm>（作者 hernandack，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C065；档位：T3（按 GT 判定：GT 没有动画和脚本；点击开关后配料保持显示或隐藏，按难度模型 v2.1 为 T3）。
- 特色：分层汉堡、切换配料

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
| 删除配料入场的 `filler` 动画及 `@keyframes`，改为终态 `transform: translateX(0)`（保留它是为了不改变各层的遮挡顺序） | 一次性入场动画去掉时长，直接到终态；配料重新打开时也不再播放 |
| 删除开关滑块 0.3 秒的过渡 | 点击后直接到终态 |
| 不足 560px 宽时整个页面内容等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 各层配料都已落位（来源入场动画的终态），开关为来源默认值：Patty、Lettuce、Cheese、Tomato、Pickles 打开，Onion、Ketchup、Mustard 关闭。
- **保留的交互：** 8 个开关，点击后对应配料出现或消失，汉堡和卡片高度随之变化。由复选框实现，没有脚本。
- **外部资源：** 无。
- **窄屏：** 不足 560px 时等比缩小。
- **来源自带、未改：** 没有指定字体，使用浏览器默认的衬线字体，未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
