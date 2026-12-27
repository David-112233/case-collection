# Firewatch-style SVG parallax landscape - static

来源：<https://codepen.io/accudio/pen/eYBYEWz>（作者 accudio，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C178；档位：T1（按 GT 判定：没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：山湖远景／前景林线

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
| 删除底部的演示标题和教程链接 | 与画面无关，指向外部网站 |
| 页面高度由 200vh 改为 100vh | 多出来的一屏是空白，只为演示滚动 |

- **静止状态：** 黄昏的山湖：云、三重远山、两层山谷、湖面、前景林线，由浅黄到深紫逐层变暗。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 来源按高度裁切风景，窄屏只看中间一段，不需要处理。
- **来源自带、未改：** 来源标题写明仿某款游戏的画风，写输入时不点名。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
