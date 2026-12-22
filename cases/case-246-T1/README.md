# Simple CSS/SCSS 3D Bookshelf

> **2026-12-22 起按案例构建流程重做（DEC-054）。** 沿用现有 `ground_truth.html`。按用户要求删除了旧流程的文件（`versions/pre-dec054/` 里的旧 input 与规则草稿、`input_problem.md`、`review_20261124/`），需要时到 git 历史里找。当前进度：GT 已核对（[review_20261222](review_20261222/static_check.md)），按用户决定删了外链 normalize.css，第一步 [input_full.json](input_full.json) 已写，等用户审核。

来源：<https://codepen.io/ehckk/pen/WNzGYKy>（作者 ehckk，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C034；档位：T1（**暂定**，依据入库时的来源源码；`ground_truth.html` 完成后按 GT 的驱动方式重新判定，必要时用 `registry.py retier` 改名）。
- 特色：彩虹书架、书脊深度

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做，每步做完停下等用户。

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 由 `source.html` 复制，只删了与评分无关的 CodePen 样板，`<style>` 和作品的 HTML 逐字未动。完整差异见 [review_20261222/source_to_gt.diff](review_20261222/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 `apple-touch-icon`、`icon`、`mask-icon` 三个图标链接和 `apple-mobile-web-app-title` 元信息 | CodePen 页面样板，与作品和评分无关，且是外部请求 |
| 删除 `<link rel="canonical">` | CodePen 样板；来源链接已记在本 README 和 metadata.json |
| `<body translate="no">` 改为 `<body>` | CodePen 给页面加的属性，与渲染无关 |
| 删除外链 normalize.css 5.0.0（2026-12-22） | 用户原话“删掉”；外链样式表使 G4 不通过。删后 7 个视口截图与删前逐像素相同，页面不再有外部请求 |

未改但需要知道的地方：

- **无动画、无交互、无脚本。** 来源没有关键帧、过渡、悬停或任何脚本，GT 不需要固定静止状态。
- **外部资源：** 无。作者在 CodePen 设置里选的 normalize.css 已于 2026-12-22 按用户决定删除。
- **规模：** 一个书架（五层、两侧外板、背板、底板、四条腿）、120 本书、两面墙和地板，全部用 CSS 3D 盒子拼成，书的颜色和高度由 SCSS 编译出的逐本规则决定。
- **旧记录的“地板盖住最下层的书”不成立：** 那是无头浏览器不开 3D 渲染时的错误画面，用软件渲染参数截图时不存在，见 [review_20261222/static_check.md](review_20261222/static_check.md)。

## GT 自检

见 [review_20261222/static_check.md](review_20261222/static_check.md)。用 ANGLE SwiftShader 软件渲染参数截图核对；不加参数时无头 Chromium 会丢掉一块后墙，画面不对。

## 档位复核

GT 无任何动态：无动画、无过渡、无悬停或点击效果，也没有脚本。按难度模型 v2.1 仍为 **T1**，与目录名一致，不需要 retier。

## 案例构建进度（DEC-054）

| 步 | 产物 | 状态 |
|---|---|---|
| 准备 | [review_20261222/](review_20261222/static_check.md) | 已核对；外链 normalize.css 按用户“删掉”已删，画面不变 |
| 第一步 | [input_full.json](input_full.json) | 2026-12-22 写完，待用户审核 |
| 第二步起 | — | 未开始 |
