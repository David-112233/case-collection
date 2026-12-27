# ClimaCode

来源：<https://codepen.io/RAFA3L/pen/ZEmBzEv>（作者 RAFA3L，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C259；档位：T3（按 GT 判定：点击电源和旋钮后画面切换并保持，按难度模型 v2.1 为 T3）。
- 特色：山景舷窗／天气拨盘／山脊遮日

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
| 删除全部过渡和云、雨、雪、星星、闪电的循环动画；雷雨停在一道闪电亮起时，下雪停在雪花飘到中间时 | 准静态要求去掉动画 |
| 温度数字直接跳到新值，去掉切换时闪一下的进度条 | 准静态要求去掉动画 |
| 三个小图标键只保留点亮和熄灭，去掉火箭、水怪、飞机飞过的动画 | 一次性动画结束后什么也不留下 |

- **静止状态：** 灰紫渐变墙面上嵌着一扇深灰金属圆形舷窗，左下拖着厚重阴影；上半是半圆窗口，下半是控制板：电源键、三个小图标键、带刻度的大旋钮、温度屏和 °F/°C 键。开始时没通电，窗口全黑。
- **保留的交互：** 点电源，窗口亮起雪山湖景、按键图标和温度 34°F 发亮；每点一次旋钮转 60 度，依次切换晴、日落、月夜、多云、雷雨、下雪，温度跟着变；点 °F/°C 换算单位；三个小图标键点亮或熄灭。
- **外部资源：** cdnfonts.com 的温度字体样式表，云端打不开，显示为备用字体。
- **窄屏：** 舷窗按窗口短边缩放，不需要处理。
- **来源自带、未改：** 代码约 750KB，主要是插画的路径数据；云端用 SwiftShader 软件渲染时，768×1024 和 1024×768 的截图里下方面板会缺一块，来源也一样，Chromium 默认渲染下正常。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
