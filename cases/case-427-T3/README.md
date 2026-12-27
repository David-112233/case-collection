# Skeuomorphic Calculator

来源：<https://codepen.io/jkantner/pen/RwKxwdr>（作者 jkantner，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C642；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：拟物计算器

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
| 删除屏幕刷新时的闪一下（连同脚本里触发它的函数）和按键的过渡，直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 浅蓝灰底上一台拟物计算器：浅灰机身四边有高光和暗边，顶部蓝黑两色的 JK 标志，内凹的灰绿色液晶屏上显示 0，下面四列六行按键，深灰、蓝灰两种颜色，右上角蓝色 C 键，加号键占两行，每个键有高光、暗边和投影。
- **保留的交互：** 点按键会在屏幕上输入数字并计算，例如依次点 7、8、×、6、=，屏幕显示 468；点 M+ 后屏幕左侧出现小字 M，点 C 清零；按住按键时它陷下去。
- **外部资源：** Google Fonts 的 Hind、VT323 字体样式表。
- **窄屏：** 尺寸随窗口宽度变化，375px 宽时完整。
- **来源自带、未改：** 来源自带深色模式：系统设为深色时，机身和按键会换成另一套颜色。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
