# CSS is cake 🍰 (Tap the slices! 👇)

来源：<https://codepen.io/jh3y/pen/KKVGoGJ>（作者 Jhey Tompkins，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C288；档位：T3（按 GT 判定：点击蛋糕片后这一片移动并保持，按难度模型 v2.1 为 T3）。
- 特色：可切开的黄油蛋糕／托盘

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
| 删除点击后不停循环的效果：第 1 片的背景变色、第 2 片翻跟头、第 3 片整排起伏 | 用户 2026-12-27：“确保只保留点击后变化的动效（就是可以清晰地分成两种状态进行评测的页面），不保留连续变化的动效” |
| 第 3 片点击后改成和第 1、2 片一样抬起 | 来源里它只做整排起伏，去掉起伏后点击没有变化 |
| 删除第 5 片点击后飞出再落回的动画，只保留抬起 | 准静态要求去掉动画 |
| 删除抬起、转动和影子的过渡，直接到位 | 准静态要求去掉过渡 |
| 删除窗口左右两侧悬停时整块蛋糕不停旋转的感应区 | 准静态要求去掉循环动画 |
| 删除一段只有注释的脚本 | 没有任何作用 |

- **静止状态：** 蓝灰底上一块长方形蛋糕放在白色托盘里，外面裹着淡黄色杏仁膏，三个可见面深浅不同；蛋糕其实由六片紧贴的薄片组成。
- **保留的交互：** 点第 1、2、3、5 片，这一片直接向上抬起并后仰，露出粉黄相间的四格切面；点第 4 片，它升到上方并转 90 度，切面上有字 “CSS is awesome”；点第 6 片，它翻倒在托盘右侧，切面朝上。再点一次任意位置放回。悬停在某一片上，它先微微抬起。
- **外部资源：** 第 6 片切面上有一张 assets.codepen.io 的图片。
- **窄屏：** 尺寸随窗口短边缩放，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
