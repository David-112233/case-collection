# Animated 3D gift box (CSS only)

来源：<https://codepen.io/johnnyfekete/pen/NWRxmwG>（作者 johnnyfekete，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C422；档位：T1（按 GT 判定：GT 去掉了动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：三维蝴蝶结礼盒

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
| 礼盒固定在旋转动画的起点角度，能看到两个侧面和顶面 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |

- **静止状态：** 浅青、灰蓝、深蓝斜条纹底上悬着一只三维红色礼盒：盒身和略大的盒盖都有深色描边，白色丝带十字绕过三个可见面，盒顶用几十层细环叠出两个立体蝴蝶结圈和散开的丝带头，整个盒子带明显透视。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 375px 宽时礼盒完整，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
