# Pure CSS Sandwich - Hover Animation #cpc-sandwich

来源：<https://codepen.io/rafaelavlucas/pen/WBWxwv>（作者 rafaelavlucas，CodePen 公开作品，默认 MIT 许可）

当前阶段：`full_draft`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C068；档位：T2（按 GT 判定：GT 没有动画和脚本；指针移到三明治上各层分开，移开即还原，按难度模型 v2.1 为 T2）。
- 特色：三明治拆层、镂空奶酪

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `review_20261227/gt_fix_trial/` | 两处来源瑕疵的改法试验截图，左为现在的 GT，右为改后；GT 未改，等用户同意 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，待用户审核 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-27 要求开始构建（原话：“请你新开10个对话，继续按顺序进行案例构建。四步走”）。用户还没有单独确认 GT。下一步：用户审核 `input_full.json`，并决定下面两处 GT 瑕疵改不改；通过后写规则。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除右下角作者的社交链接菜单（主页、Dribbble、LinkedIn，含 4 张外链图标） | 作者推广入口，与作品无关 |
| 删除各层分开、合拢的过渡，以及没有对应关键帧的 `animation: anime` | 悬停后直接到终态 |
| 不足 720px 宽时整个画面等比缩小 | 沿用用户 2026-12-27 对 C051–C055 的决定：“窄屏改称等比缩小可以” |

- **静止状态：** 三明治合拢的默认状态；悬停时的分层状态取来源过渡的终态。
- **保留的交互：** 指针移到三明治上，顶层面包、奶酪、番茄、生菜分开；移开合拢。
- **外部资源：** 只有 Google Fonts 的 Kalam 字体样式表（`@import`）。
- **窄屏：** 不足 720px 时等比缩小。
- **来源自带、未改：** 见下面“来源瑕疵”；另外上层面包右侧下角有一个很小的折角，不影响观感，建议不改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：input_full.json（2026-12-27）

依据 1280×900 下静止和悬停两种状态的画面。静止画面写在 `functional_requirements`，散开后才看得清的内容（奶酪孔洞、番茄切面、生菜叶脉）写在 `motion_constraints`。

### 来源瑕疵（待用户决定，GT 未改）

| 问题 | 改法 | 试验结果 |
|---|---|---|
| 下层面包左右两侧的弧面错位：右侧多出一块凸起并带一道深色阴影，左侧翘出一个尖角，两种状态都看得到 | 改用上层面包那组弧面位置 | 下层面包变成与上层一样的完整圆角厚片，其余部分不变；见 `gt_fix_trial/` |
| 指针停在三明治正下方的空白处（约 25 到 100 像素）或奶酪左端时，合拢和散开每帧来回切换，不停闪烁：夹层上移后离开指针，悬停随即失效 | 生菜、番茄、奶酪三层不再接收指针，只由三明治所在的方形区域和面包触发 | 六个位置各观察 40 帧，改前两处闪烁，改后都稳定；代价是指针只停在奶酪左端伸出的小尖上时不散开 |

`input_full.json` 的下层面包按改好的样子写（5.1“上下两片大小和形状相同”）。用户决定不改时，补写右侧凸起和左侧尖角。
