# Ship CSS Drawing

来源：<https://codepen.io/red-tyger-the-looper/pen/KKNgMyK>（作者 red-tyger-the-looper，CodePen 公开作品，默认 MIT 许可）

当前阶段：`full_draft`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C070；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：海浪夹船、近浪遮船底

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `input_full.json` | 第一步：由 GT 写的完整版需求，待用户审核 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户审核 `input_full.json`，并决定下面的来源瑕疵改不改；通过后做第二步（写规则）。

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
- **来源自带、未改（2026-12-27 放大检查后列出，待用户同意再改）：**

| 瑕疵 | 正常大小下 | 改法（已试做，未写入 GT） |
|---|---|---|
| 船尾甲板上方露出半个远浪的浪尖，像一根小刺 | 看得见 | 裁掉远浪在船尾后面的这一小段 |
| 烟囱红顶的右边、船头红色饰带的前缘各有一条细黑边 | 隐约看得见 | 红色与黑色部分的边缘对齐 |
| 船头饰带与后段饰带相接处有一个小黑缺口 | 隐约看得见 | 后段饰带往船头方向延长一点 |
| 每个浪峰正下方有一条很短的漏色细缝 | 放大才明显 | 用同色填上 |

- **来源自带、建议保留：** 插画只有 300px 见方、贴着页面顶部，下面全是空白。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
