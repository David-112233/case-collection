# Neumorphism Weather App

来源：<https://codepen.io/travisw/pen/JjoaadE>（作者 travisw，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C684；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：浅色深色两张新拟物天气界面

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
| 外部图标样式表改成只声明用到的两个箭头图标 | 外链页面脚本和样式表会使门禁 G4 不通过 |
| 删除按钮的过渡 | 按钮没有任何状态变化，过渡不起作用 |
| 删除只有注释的脚本 | 没有任何作用 |

- **静止状态：** 浅灰底上并排两张手机天气界面，一张浅色、一张深色，内容相同：圆角卡片向右下投出很大的影子；里面有返回键和标题 Weather Stats、时间范围条、一只双层凸起的圆形旋钮，周围一圈蓝色刻度，中间温度计图标和 7°F、Cool 和 Warm 两张带图标的方卡、底部 Update Settings 按钮；每个部件都靠左上亮、右下暗的双重阴影做出浮起的质感。
- **保留的交互：** 无。
- **外部资源：** Google Fonts 的 Roboto 字体样式表，cdnjs.cloudflare.com 的 Font Awesome 5.11.2 图标字体文件。
- **窄屏：** 来源自带响应式，不足 800px 时两张卡片上下排列，375px 宽时完整。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
