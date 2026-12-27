# 3D Printer

来源：<https://codepen.io/ricardoolivaalonso/pen/zYrgJzz>（作者 ricardoolivaalonso，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C673；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：等轴测老式打印机，点击出纸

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
| 打印时机身抖动、文字闪烁、纸分段吐出的循环动画，写成纸吐到一半、文字显示的一帧（动画第 7 秒） | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除打印声音 | 声音很难评测，AGENTS.md 要求移除 |
| 删除按键悬停的过渡 | 准静态要求去掉过渡 |

- **静止状态：** 浅蓝底上一台等轴测视角的老式打印机：米白机身由十几个长方体拼成，每个面深浅不同，左侧斜切侧板、上盖凹槽、内凹的浅蓝屏幕、白色控制面板上五个小按键和一个紫色 START 键，前方有出纸口和托板；机身下是拼接出的深蓝投影。
- **保留的交互：** 点打印机，出纸口伸出一张带浅蓝横条的长纸，屏幕左上出现 PRINTING 字样；再点收回。指针移到 START 键上，键面颜色变深。
- **外部资源：** 无。
- **窄屏：** 尺寸随窗口宽度变化，375px 宽时完整。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
