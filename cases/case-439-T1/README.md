# CSS only - Winter scene

来源：<https://codepen.io/cssmfcpro/pen/PoGKPMv>（作者 cssmfcpro，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C494；档位：T1（按 GT 判定：GT 去掉了动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：雪夜雪人与长椅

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
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本 | 与作品和评分无关 |
| 雪花飘落、云移动、星星闪烁和小鸟跳动的动画写成第 3 秒的静态值 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除悬停树冠、云和帽子时的晃动 | 来源是持续晃动的动画 |
| 删除小鸟的说话气泡和作者介绍弹窗 | 内容是作者自述，与作品无关 |
| 不足 1000px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 深蓝夜空下的雪地：左上黄色弯月半掩在两层半透明的云里，满天星星和雪花；白色弧形雪坡上三棵由大小椭圆叠成树冠的树，树后有斜长的黑影，树间一张红木长椅，前面一个戴帽子的雪人，帽子是一只倒扣的黑杯子，手里插着一支咬过的橙色雪糕，长椅和帽子旁各停着一只蓝色小鸟。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 不足 1000px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
