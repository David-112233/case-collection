# The Jam - Swissted

来源：<https://codepen.io/petebarr/pen/BaymYWg>（作者 petebarr，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C060；档位：T1（按 GT 判定：GT 去掉了入场和循环动画，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：JAM海报、叠字裁切

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，用户 2026-12-27 已通过（“通过，开始第二步”） |
| `rules_drafts/manual_v1/` | 第二步：`eval_rules.json`、`review.md` 和生成脚本，用户 2026-12-27 已通过（“通过，上限按建议”） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照，用户 2026-12-27 已通过（“通过，开始第四步”） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：三方一致性检查；用户 2026-12-27 “都按清单改”，GT 边缘细线已修，6 条规则已放宽 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 要求仿照 case-255 至 258 开始构建。四步已完成，用户 2026-12-27 已冻结 GT、`input.json` 和规则（“冻结，做到自检停”）。评测准备、发布包和 GT 自检已完成：94 条全过，没有调用接口（记录见 [EVALUATION_NOTES.md](../../evaluations/R02_20261117_static-v3/cases/case-262-T1/evaluation/EVALUATION_NOTES.md)）。下一步：等用户说有额度，再生成模型输出。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 删除 GSAP 3.0.4 和作者脚本，并去掉海报初始的 `visibility: hidden` 和手形指针 | 动画去掉后不再需要；外链脚本也会使门禁 G4 不通过 |
| 来源脚本按视口高度缩小海报（高度不足 1008px 时），改写为等效的 CSS；宽度不足 716px 时也按宽度缩小 | 保持来源的缩放效果；窄屏部分沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |
| 外链 normalize.css 5.0.0 改为内联 `<style>`，内容原样 | 外链页面样式表会使门禁 G4 不通过 |
| 删除 Adobe Fonts 样式表（neue-haas-grotesk-display） | 云端访问不到，无法核实；留着会让云端和本地字形不一致。字体栈保留，实际使用后备的 Helvetica Neue、Helvetica 或系统无衬线字体。只影响小字，三个大字母是矢量图形 |
| 灰白色不再整块铺在红色下面，改成只在 j、m 的形状里画灰白色和 a（蒙版反过来用，去掉上层的红色矩形，红色由海报底色提供） | 海报缩放后，底下的灰白色会从边缘透出一条 1 像素宽的浅粉色细线；用户 2026-12-27 第四步同意修改（“都按清单改”） |

- **静止状态：** 停在来源时间轴第 6 秒：三个大字母和全部文字都已到位，还没开始移出，也就是完整的海报。
- **保留的交互：** 无。来源点击海报会从头播放动画，已随动画删除。
- **外部资源：** 无。
- **窄屏：** 不足 716px 时等比缩小。
- **来源自带、未改：** 无（边缘细线已修，见上表）。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
