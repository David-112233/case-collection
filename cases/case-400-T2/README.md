# case-400-T2

来源：<https://codepen.io/SusCasasola/pen/mLREVP>（作者 SusCasasola，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C290；档位：T2（按 GT 判定：悬停只改变按钮自身，按难度模型 v2.1 为 T2）。
- 特色：404 页面／不可能阶梯环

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
| 删除星星明暗闪烁的循环动画，写成第 0.5 秒的静态值 | 准静态要求去掉循环动画 |
| 删除按钮变色的过渡，直接到位 | 准静态要求去掉过渡 |
| 不足 1040px 宽时卡片等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 深紫底上一张从蓝紫渐变到洋红的卡片，散布发光的小星星和三颗发光圆球；中间大字 “404”，其中的 0 是一个首尾相接的菱形不可能阶梯，上面站着小人；下面是一行提示和橙色圆角按钮 “Take me back”。
- **保留的交互：** 指针移到按钮上，橙色底直接变成透明，只剩橙色描边。
- **外部资源：** Google Fonts 的 Poppins 字体样式表。
- **窄屏：** 不足 1040px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
