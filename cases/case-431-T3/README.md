# Isometric Stuff

来源：<https://codepen.io/mavrK/pen/rWyNKQ>（作者 mavrK，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C615；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：方块搭成的等轴水上建筑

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
| 删除 move、stop 两个按钮和随指针转动视角的功能 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 外部的 jQuery 换成一小段页内脚本，只保留换色 | 外链页面脚本和样式表会使门禁 G4 不通过 |
| 不足 800px 宽时建筑等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 深蓝黑星空底上用三百多个小立方体搭成的等轴建筑：中间一座带拱门、台阶、立柱和镂空塔顶的深灰高楼，立在方形水池上，塔顶也有一小块蓝色水面；左右各有一段折成尖角的水渠，围着矮墙，水面半透明发蓝。左上角有 light、dark 两个小按钮。
- **保留的交互：** 点 light，背景变成亮天蓝，全部方块变成白色，三个面深浅不同；点 dark 恢复深色夜景。
- **外部资源：** 无。
- **窄屏：** 不足 800px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
