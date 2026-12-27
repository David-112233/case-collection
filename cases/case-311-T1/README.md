# 3D Windmill (Animated)

来源：<https://codepen.io/grantjenkins/pen/PoQvPNR>（作者 grantjenkins，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C150；档位：T1（按 GT 判定：GT 去掉了动画和跟随鼠标的旋转，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：风车叶轮／遮挡塔身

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
| 删除场景旋转、扇叶和齿轮转动的循环动画，写成第 0.7 秒的静态值 | 准静态要求去掉循环动画 |
| 删除鼠标移动时旋转整个场景的脚本 | 连续跟随鼠标属于复杂交互 |
| 删除台阶悬停变亮 | 只有细微的亮度变化，且原本要转动场景才看得清 |

- **静止状态：** 风车从斜上方俯视，四片扇叶停在交叉的 X 形，塔身、台阶、齿轮和草地可见。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 全部尺寸用 vmin，窄屏自动缩小，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
