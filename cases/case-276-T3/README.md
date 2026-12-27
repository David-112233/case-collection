# Deep Sea Surprise!

来源：<https://codepen.io/MandySVG/pen/KKWdaeg>（作者 MandySVG，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C081；档位：T3（按 GT 判定：GT 没有动画；点击灯后保持开灯或关灯，按难度模型 v2.1 为 T3）。
- 特色：深海拉绳灯、显露鱼身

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
| 删除 GSAP、Draggable、MorphSVG 三个外链脚本和鱼眨眼、摆尾、摆鳍的循环动画 | 准静态要求去掉循环动画；外链脚本会使门禁 G4 不通过 |
| 点击切换的脚本改写为等效的页内代码 | 来源脚本在注册动画插件时报错，点击可能根本不生效；按作者写的切换函数恢复 |
| 删除背景变色和拉绳移动的过渡 | 直接到终态 |

- **静止状态：** 关灯状态（来源默认）：只看得见灯泡和拉绳。
- **保留的交互：** 点击灯泡或拉绳，灯亮、鱼显现、背景变亮；再点恢复。指针移到灯上，拉绳下移。由一小段页内脚本切换类名。
- **外部资源：** 无。
- **窄屏：** 矢量图随宽度缩小，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
