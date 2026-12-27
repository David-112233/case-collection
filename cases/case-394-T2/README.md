# Bookshelf in pure CSS

来源：<https://css3dlab.edgarasneverdauskas.com/models/bookshelf/>（作者 None，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C283；档位：T2（按 GT 判定：悬停只改变物体自身，按难度模型 v2.1 为 T2）。
- 特色：立体书架／书脊书顶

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
| 删除抽书和放回的过渡，直接到位 | 准静态要求去掉过渡 |

- **静止状态：** 深蓝黑底上一块木色搁板，后面立着深蓝挡板，板上并排五本厚薄高矮不同的书：紫、橙、青、粉、深紫，书脊竖排白字和细横线，书口是米白色，最右一本露出封面圆形图案。
- **保留的交互：** 指针移到一本书上，这本书直接抽出并转过来露出封面，封面有圆形和标题；移开后直接放回。
- **外部资源：** 无。
- **窄屏：** 尺寸随窗口短边缩放，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
