# Interactive Isometric 3D  CSS Illustration Stunt

来源：<https://codepen.io/toruskit/pen/poYEJGB>（作者 toruskit，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C638；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：等轴抽象方块海报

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
| 删除方块落下的开场动画和随指针转动视角 | 准静态要求去掉动画和连续变化 |
| 外部的 TorusKit 换成一小段页内脚本，只保留按钮切换 | 外链页面脚本和样式表会使门禁 G4 不通过 |
| 删除圆角变化的过渡，直接到位 | 准静态要求去掉过渡 |
| 删除右下角的工具库推广链接 | 与作品无关 |
| 不足 760px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 浅灰底上一组等轴方块拼成的抽象海报：深蓝、橙红、黄、青、粉、浅灰紫的立方体和长方体紧贴堆叠，部分只露出六边形剪影，几片细竖条纹平面穿插其间，下方沿地面方向斜着一行白字；右上角深蓝按钮 “Switch radius”。
- **保留的交互：** 点按钮，所有方块的每个面都变成圆形或椭圆，整组图形变成花瓣一样的圆润形状；再点恢复直角。
- **外部资源：** Google Fonts 的 Manrope 字体样式表。
- **窄屏：** 不足 760px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
