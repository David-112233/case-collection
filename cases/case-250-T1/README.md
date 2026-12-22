# Responsive infographic banners with CSS variables

> **2026-12-22 起按案例构建流程重做（DEC-054）。** 沿用现有 `ground_truth.html`，核对后按用户决定修了一处（中等宽度下 02、04 文字左端被切），见下面“GT 核对（2026-12-22）”。旧流程的 `input.json`、规则草稿和 `input_problem.md` 已按用户要求删除（git 历史和标签 `pre-dec054` 里可查），**不要参照它们写新版**；旧的 GT 记录 `review_20261124/` 暂时保留。第一步 [input_full.json](input_full.json) 用户已通过（“可以开始第二步”）；第二步规则见 [rules_drafts/manual_v1/review.md](rules_drafts/manual_v1/review.md)（123 条，上限 2/1/7 由用户定，用户已通过）；第三步最终 [input.json](input.json) 与删句对照 [input_condense.md](input_condense.md) 已写；第四步一致性检查按用户同意的方案修改完（规则 122 条，来源改到最终 input）。用户 2026-12-22 09:13Z 要求开始完整自动化评测，规则按原话冻结（`rule_status: FROZEN_BY_USER_INSTRUCTION`，台账 `frozen`）；评测材料在 `evaluations/R02_20261117_static-v3/cases/case-250-T1/`。下文“GT 核对（2026-12-22）”之前的各节是 2026-11-24 入库时的记录，其中提到旧 input 的内容已过时。

来源：<https://codepen.io/thebabydino/pen/NLWdwz>（作者 thebabydino，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C039；档位：T1（**暂定**，依据入库时的来源源码；`ground_truth.html` 完成后按 GT 的驱动方式重新判定，必要时用 `registry.py retier` 改名）。
- 特色：圆片信息图、编号叠盖

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做，每步做完停下等用户。

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 由 `source.html` 复制后只删 CodePen 样板，样式、结构、文案一律不动。完整差异见 [review_20261124/source_to_gt.diff](review_20261124/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical，`<body translate="no">` 改为 `<body>` | CodePen 样板，与作品和评分无关（用户同意删除）。来源没有脚本 |

- **静止状态：** 来源本身没有动画、过渡和交互，默认画面就是静止画面，无须另选。
- **保留不动：** 三个响应式断点（625、480、225px）；标题前的 emoji 图标（经灰度滤镜显示为灰色，具体字形取决于系统 emoji 字体）；字体栈 `trebuchet ms, verdana, sans-serif`（系统字体，不加载外部字体）。
- **档位复核：** GT 无动态、无交互，仍为 **T1**，目录名不变。
- **自检：** 见 [review_20261124/static_check.md](review_20261124/static_check.md)。已用云端浏览器经 raw.githack.com 在 1280、600、500 宽下核对，480px 以下用自检辅助页 `frame_view.html`（把 GT 放进 450px 宽的 iframe，不属于 GT）核对，渲染与来源一致，GT 不需要修改。来源在 600、500 宽时 02、04 横幅的文字左端被切，GT 照来源保留，见 `input_problem.md`。

## input 草稿（2026-11-24，duet）

[input.json](input.json) 由 GT 和渲染截图写出，写了宽屏、中等宽度、窄屏三套版式，等用户审核 GT 与 input。取舍和待定问题见 [input_problem.md](input_problem.md)。

## GT 核对（2026-12-22，duet）

记录、截图脚本和测量值见 [review_20261222/static_check.md](review_20261222/static_check.md)。无外部资源、无动画和交互；1280×900 下整组完整显示不滚动。

| 改动 | 原因 |
|---|---|
| `article` 的 `rotatey(calc(var(--s)*(1 - var(--narr, 0))*.1deg))` 改为 `rotatey(calc(var(--s)*var(--wide)*.1deg))`，即 ±0.1° 的绕竖轴旋转只在宽屏保留 | 来源瑕疵：页面宽度介于横幅宽度和约 1.3 倍之间时，02、04 两条横幅的图标和说明文字最左一两个字母被切掉。用户原话：“修复”（2026-12-22） |

改后对比：1920×1080、1280×900、1280×640、768、626、480、450、375、220 宽整页截图与改前逐像素相同；625、600、500、481 宽只有 02、04 被切的文字恢复完整，其余肉眼无差别（625、481 宽有亚像素级的边缘差异）。档位不变，仍为 T1。
