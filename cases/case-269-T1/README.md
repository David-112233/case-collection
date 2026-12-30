# Ship CSS Drawing

来源：<https://codepen.io/red-tyger-the-looper/pen/KKNgMyK>（作者 red-tyger-the-looper，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C070；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：海浪夹船、近浪遮船底

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，用户 2026-12-28 已通过（“通过，四处都修”） |
| `rules_drafts/manual_v1/` | 第二步：`eval_rules.json`、`review.md` 和生成脚本，用户 2026-12-28 已通过（“通过，按建议分值”） |
| `input.json`、`input_condense.md` | 第三步：精简后的需求和删句对照，用户 2026-12-28 已通过（“通过，开始第四步”） |
| `rules_drafts/manual_v1/consistency_review.md` | 第四步：三方一致性检查；用户 2026-12-28 “都按清单改”，input 1 处、规则 11 条已改 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

用户 2026-12-28 已冻结 GT、`input.json` 和规则（“冻结，做到 GT 自检停”）。评测准备、发布包和 GT 自检已完成：101 条全过，规则没有改动（2026-12-30 用 GitHub Actions 的截图重做，替换 2026-12-28 的结果），见 [评测记录](../../evaluations/R02_20261117_static-v3/cases/case-269-T1/evaluation/EVALUATION_NOTES.md)。下一步：等用户说有额度，再生成三个模型的输出（顺序见 [AGENTS.md](../../AGENTS.md) 4.5）。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |

- **静止状态：** 来源本身就是静态的，不需要另选。
- **保留的交互：** 无。
- **外部资源：** 无。
- **窄屏：** 375px 宽时主体仍然完整，不需要处理。
- **动效：** 没有任何动画、过渡、悬停、点击变化，也没有声音（2026-12-27 第一步前复查）。
- **来源自带、保留：** 插画只有 300px 见方、贴着页面顶部，下面全是空白。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步核对 GT 后修的瑕疵（2026-12-28，用户：“通过，四处都修”）

| 编号 | 原来的现象 | 已改 |
|---|---|---|
| 1 | 船尾甲板上方露出半个远浪的浪尖，像一根小刺 | 裁掉远浪在船尾后面的这一小段 |
| 2 | 烟囱红顶的右边、船头红色饰带的前缘各有一条细黑边 | 烟囱的红色和黑色改成画在同一个形状里；饰带前缘的斜度与船头对齐 |
| 3 | 船头饰带与后段饰带相接处有一个小黑缺口 | 后段饰带往船头方向延长 6 像素，上边缘接成完整的斜线 |
| 4 | 每个浪峰正下方有一条很短的漏色细缝 | 每个浪多加一层同色的填充 |

改后核对了 1920×1080、1280×900、900×900、768×1024、500×800、375×667 六种视口：画面位置和大小不变，变化只在这四处，外加浪边和画面底角边缘不到 1 像素的渲染细差。`input_full.json` 不用随之改。远层的浪尖放大后是约 2 像素的平顶，保留。
