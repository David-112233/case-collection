# Winter papercut

来源：<https://codepen.io/LiaTsernant/pen/RwJrzBg>（作者 LiaTsernant，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C064；档位：T1（按 GT 判定：GT 把飘雪改成固定雪点，没有脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：冬夜纸雕、树枝遮月

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 要求开始构建（原话：“请你新开10个对话，继续按顺序进行案例构建。四步走”）。第一步已通过，GT 三处已改（见下表）。第二步规则在 [rules_drafts/manual_v1/](rules_drafts/manual_v1/review.md)，用户 2026-12-28 通过，上限 0.5 / 3 / 6.5。第三步 [input.json](input.json) 和 [input_condense.md](input_condense.md) 用户 2026-12-28 通过。第四步问题清单在 [consistency_review.md](rules_drafts/manual_v1/consistency_review.md)，用户 2026-12-28 回复“都按清单改”，已改；用户 2026-12-28 已冻结 GT、`input.json` 和规则（“冻结，做到 GT 自检停”）。评测准备、发布包和 GT 自检 2026-12-30 完成，91 条和五道门禁全过；下一步是生成模型输出，等用户说有额度（顺序见 [AGENTS.md](../../AGENTS.md) 4.5）。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 删除 particles.js 和作者脚本；飘雪改为 42 个（后减为 21 个，见下）固定的 SVG 圆点，位置、半径、透明度取自固定随机种子下的来源画面 | 持续动画；来源每次打开雪点位置都不同；外链脚本也会使门禁 G4 不通过 |
| 不足 732px 宽时整组纸雕等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |
| 后排左边那棵树下移 14px，树尖不再被第三层洞口切平 | 来源瑕疵；用户 2026-12-27 原话：“通过，三处都改，开始第二步” |
| 窗口矮于 500px 时整组纸雕也等比缩小 | 同上 |
| 删掉 21 个看不见的雪点（半径或透明度接近 0，或被完全挡住），留 21 个 | 同上 |
| 删掉来源多写的一层 `<body>`（2026-12-30，冻结之后，生成之前） | 两层 body 使门禁 G4 不通过，浏览器本来就忽略第二层；用户 2026-12-30 原话：“都按建议做” |

- **静止状态：** 纸雕部分本来就是静态的；飘雪固定在载入后约 1.5 秒的一帧。
- **保留的交互：** 无（来源没有）。
- **外部资源：** 无。
- **窄屏和矮屏：** 宽不足 732px 或高不足 500px 时等比缩小。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
