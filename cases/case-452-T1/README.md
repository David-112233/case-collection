# Pure CSS Aperol Spritz

来源：<https://codepen.io/hylobates-lar/pen/WNwRjbQ>（作者 hylobates-lar，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C530；档位：T1（按 GT 判定：GT 去掉了动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：高脚杯开胃酒，里面三块立体冰块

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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本 | 与作品和评分无关 |
| 气泡上升的动画写成第 0.8 秒的静态值 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 不足 620px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 天蓝底上一杯橙红色开胃酒：高脚杯的杯口、液面是两层带细白边的椭圆，杯身半透明，酒里浮着三块不同角度的半透明立体冰块，每块能看到六个面的叠影，还有几颗小气泡；杯沿插着一片带果瓣和橙皮的橙子；杯底椭圆底座，下面一片淡影。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 不足 620px 时等比缩小。
- **来源自带、未改：** 窗口较矮时底座下方留白会让页面出现纵向滚动，来源就是这样。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
