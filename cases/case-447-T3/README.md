# Electronic Boarding pass

来源：<https://codepen.io/dffontes/pen/PomVbyE>（作者 dffontes，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C708；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：手机电子登机牌，三套配色切换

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
| 删除切换配色的过渡，直接到位 | 准静态要求去掉过渡 |
| 删除右下角指向参考设计的链接 | 与作品无关 |

- **静止状态：** 浅灰蓝底上一部黑边圆角手机，四周有很宽的柔和阴影，屏幕是一张白底电子登机牌：顶上 BWI、SAN 六个超大粗体字母，两侧被屏幕边缘裁掉一点；下面是乘客名、红色 Boarding Pass 标题和红线、两列对齐的出发到达、航班座位、日期时间、航站楼登机口，底部一排粗细不同的条形码；手机下方三个圆形配色按钮，选中的有蓝色光晕。
- **保留的交互：** 点下方三个圆钮，登机牌在白底、黑底、橙底三套配色之间切换，文字、标题和条形码颜色一起变，选中的圆钮出现光晕。
- **外部资源：** fonts.gstatic.com 的 Hind 字体文件。
- **窄屏：** 尺寸随窗口短边变化，375px 宽时完整。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
