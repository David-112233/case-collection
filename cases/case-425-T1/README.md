# Coffee-Machine

来源：<https://codepen.io/ArshiShayesta/pen/xgbdaN>（作者 ArshiShayesta，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C486；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：金属咖啡机与玻璃杯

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
| 外部图标样式表改成只声明用到的咖啡杯图标 | 外链页面脚本和样式表会使门禁 G4 不通过 |
| 去掉正文里重复的一套文档外壳和一个打不开的样式表引用 | 来源把整页 HTML 又贴进了正文 |
| 不足 620px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 灰底上一台黑色金属咖啡机：上部机头是黑到浅灰的金属渐变，右侧三个小按键 Espresso、Latte、Hot Water；下面左边镀铬出液口正流出咖啡，落进一只双层玻璃杯，杯口和液面是椭圆；右边透明奶罐装着半罐牛奶，插着奶管；底座是带透视的黑色台面，前沿有金属反光。
- **保留的交互：** 无。
- **外部资源：** cdnjs.cloudflare.com 的 Font Awesome 4.2 图标字体文件。
- **窄屏：** 不足 620px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
