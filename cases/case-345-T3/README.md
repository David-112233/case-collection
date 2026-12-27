# Only CSS: Showcase Car

来源：<https://codepen.io/YusukeNakaya/pen/ZadZxL>（作者 YusukeNakaya，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C208；档位：T3（按 GT 判定：十四个复选框各自改变汽车状态并保持，按难度模型 v2.1 为 T3）。
- 特色：车门前盖／打开露舱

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
| 删除展台旋转的循环动画，固定在第 1 秒的角度 | 准静态要求去掉循环动画 |
| 删除各部件开合的过渡，勾选后直接到位 | 准静态要求去掉过渡 |
| 不足 700px 宽时整页等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 一辆用平面拼成的绿色小汽车，从斜前上方看，地上有模糊的影子，左侧是十四个复选框。
- **保留的交互：** 每个复选框直接切到终态：夜晚背景、车灯弹起、车窗降下、前盖、后备箱、车门、剪刀门、敞篷、降低车身、蓝色改装、底盘灯光、开走、放大、进入车内；可以叠加。
- **外部资源：** Google Fonts 的 Encode Sans Condensed 字体样式表。
- **窄屏：** 不足 700px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
