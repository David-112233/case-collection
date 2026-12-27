# CSS Animated 3D Toaster 👇😎

来源：<https://codepen.io/jh3y/pen/KKVjLrx>（作者 jh3y，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C670；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：三维笑脸烤面包机，点击弹出吐司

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
| 点击后吐司反复弹跳翻转的动画，写成弹到半空、翻转途中的一帧（动画第 0.7 秒） | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除悬停时机身抖动和眨眼的动画、删除点击的过渡 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除指针移到窗口边缘时整个场景持续旋转 | 属于连续动效 |
| 删除机身上的外链小熊贴纸 | 是作者个人标志 |
| 删除只有注释的脚本 | 没有任何作用 |

- **静止状态：** 灰蓝底上一块粉白格子布，带厚度，斜放成三维视角；布上一台会笑的银色烤面包机，正面有两道斜向反光、两只带高光的黑眼睛和微笑的嘴，右侧有竖槽和黑色拨杆，四只小脚，机身下有柔和投影；顶部开槽里露出半片带焦边的吐司。
- **保留的交互：** 点烤面包机，吐司弹到半空并翻转，露出另一面的笑脸，机身的嘴张开露出红舌头；再点回到原样。指针移到机身上，微笑变成小圆嘴。
- **外部资源：** 无。
- **窄屏：** 尺寸随窗口短边变化，375px 宽时完整。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
