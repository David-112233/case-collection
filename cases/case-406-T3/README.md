# Macintosh 1984: Pure CSS interactive interface!

来源：<https://codepen.io/sgiannangeli/pen/PoqGwKg>（作者 sgiannangeli，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C322；档位：T3（按 GT 判定：双击图标打开窗口、点菜单打开说明框，状态都会保持，按难度模型 v2.1 为 T3）。
- 特色：1984 年 Macintosh 黑白桌面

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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 外部的 jQuery、jQuery UI 和滚动条插件换成一小段页内脚本，只保留打开、置顶、关闭和说明框 | 外链页面脚本和样式表会使门禁 G4 不通过 |
| 窗口的拖动和拉伸不再支持 | 拖动的结果不能分成两种清晰状态 |
| 滚动条固定在来源的初始位置 | 来源的滚动条由外部插件实时生成 |
| 删除开合的淡入淡出和屏幕扫描闪烁 | 准静态要求去掉过渡 |
| 不足 1064px 宽时屏幕等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 黑底上一块 1984 年 Macintosh 桌面：顶部白色菜单栏（苹果图标、File、Edit、View、Special），灰色网点桌面，右侧磁盘、软盘和垃圾桶图标；左上打开着 System Disk 窗口，有条纹标题栏、文件夹图标和带箭头的滚动条，全部只用黑白像素画。
- **保留的交互：** 双击右侧的软盘图标打开 Games 列表窗口，双击垃圾桶打开 Trash 窗口，双击磁盘重新打开 System Disk；点窗口会置顶，点标题栏左上角方块关闭。指针移到苹果图标出现下拉菜单，点第一项打开说明框，点说明框关闭。
- **外部资源：** Google Fonts 的 VT323 字体样式表。
- **窄屏：** 不足 1064px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
