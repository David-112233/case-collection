# CSS Cassette

来源：<https://codepen.io/tomhazledine/pen/RwxeVw>（作者 tomhazledine，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C386；档位：T2（按 GT 判定：悬停只改变被指向的元素自身，按难度模型 v2.1 为 T2）。
- 特色：磁带与展开的内页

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
| 删除带卷和转轴的过渡，直接到位；转轴由转 369 度改成转 9 度，最终画面相同 | 准静态要求去掉过渡 |
| 不足 620px 宽时等比缩小 | 用户 2026-12-27 确认按建议执行：窄屏放不下时等比缩小 |

- **静止状态：** 青绿底上两件东西上下排：上面一盘灰色磁带，四角螺丝、白色标签上有手写体 “My Best Mixtape!”、橙黑条纹、两只带齿的转轴和露出磁带卷的小窗，底部有梯形凸起和孔；下面是展开的磁带内页，顶部翻折的盒脊上文字倒着，下面分 A、B 两栏写着说明；两件都有硬边投影。
- **保留的交互：** 指针移到磁带上，左边带卷变小、右边带卷变大，两只转轴略微转动。
- **外部资源：** Google Fonts 的 Lato 和 Shadows Into Light 字体样式表。
- **窄屏：** 不足 620px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
