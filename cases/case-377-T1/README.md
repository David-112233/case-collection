# CSS 等轴仓储首屏

来源：<https://mmrahmanbappi.github.io/100-css-designs/08-3d-depth/072-isometric/demo.html>（作者 None，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C263；档位：T1（按 GT 判定：GT 去掉了传送带循环动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：等轴测仓储首屏／彩色货箱／传送带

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
| 删除传送带条纹移动的循环动画 | 准静态要求去掉循环动画 |
| 删除页脚的模板署名和链接 | 推广内容，与评分无关 |
| 不足 410px 宽时整页等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 仓储公司首屏：左侧大标题、说明和深色按钮，右侧一块等轴测白色方格地面，上面立着七个高低不同的黄、蓝货箱（有两个叠放），前沿一条深色条纹传送带；下方三张数据卡。
- **保留的交互：** 无。
- **外部资源：** Google Fonts 的 Chakra Petch、Inter Tight 字体样式表。
- **窄屏：** 来源自带单列规则，但 375px 时方格地面把页面撑到 408px、文字被裁，改为不足 410px 时等比缩小。
- **来源自带、未改：** 货箱右侧面的朝向与顶面没有完全接上，露出缺口，是来源自己的效果。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
