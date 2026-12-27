# CSS 3D Shaheed Minar 🌅

来源：<https://codepen.io/ShadowShahriar/pen/BaKxrMw>（作者 ShadowShahriar，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C286；档位：T1（按 GT 判定：镜头固定，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：纪念碑阶台／斜柱红日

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
| 删除镜头控制面板（旋转、平移、缩放、透视八根滑杆）、“Spin 360°” 自转和脚本，镜头固定在来源的默认位置 | 用户 2026-12-27：“不保留连续变化的动效……截取一帧比较有代表性的、或是比较复杂的画面固定下来” |
| 删除镜头变化的过渡 | 准静态要求去掉过渡 |
| 不足 1280px 宽时整个模型等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 浅灰径向渐变底上的纪念碑模型：灰白台面下三层宽台阶，台阶表面有细密条纹；台面上五座白色竖框一字排开，中间一座最高、上半段向前折弯，后面立着一个红色圆盘，每座框和台阶都有投影。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 不足 1280px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
