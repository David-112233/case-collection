# Day/Night Lighthouse Illustration - CSS

来源：<https://codepen.io/josetxu/pen/RwdGmqp>（作者 josetxu，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C201；档位：T3（按 GT 判定：点击切换昼夜并保持，按难度模型 v2.1 为 T3）。
- 特色：灯塔昼夜／水面倒影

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
| 删除灯光旋转的循环动画，写成第 0.9 秒的静态值 | 准静态要求去掉循环动画 |
| 删除图标出现时的旋转动画 | 准静态要求去掉动画，直接到终态 |
| 删除点灯塔暂停灯光的隐藏开关 | 灯光已不动，留着没有作用 |

- **静止状态：** 红色黄昏里的红白灯塔，身后是半个太阳，灯光扫向一侧，海面有灯塔和太阳的倒影。
- **保留的交互：** 点底部的月亮图标切到夜晚：天空变深蓝并出现星星，灯塔变暗、窗户亮灯，太阳变成月亮，图标变成太阳；再点切回。
- **外部资源：** 无。
- **窄屏：** 高度占满、宽度裁切，窄屏时灯塔仍在正中，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
