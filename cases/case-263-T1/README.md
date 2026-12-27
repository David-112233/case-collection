# CSS Art - School Building - Fully Responsive

来源：<https://codepen.io/walickialbert/pen/OJxOOGX>（作者 walickialbert，CodePen 公开作品，默认 MIT 许可）

当前阶段：`full_draft`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C062；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：学校入口、树冠盖柱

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

用户 2026-12-27 要求开始构建（原话：“请你仿照case-255-258，再开5个新任务分别处理case-259-263”）。下一步：用户审核 [input_full.json](input_full.json)，并决定下面两处 GT 瑕疵改不改；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第二步。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 外链 reset-2.0.min.css 改为内联 `<style>`，内容原样 | 外链页面样式表会使门禁 G4 不通过；它影响边距和行高，所以内联 |

- **静止状态：** 来源本身就是静态的，不需要另选。
- **保留的交互：** 无（来源没有）。
- **外部资源：** 无。
- **窄屏：** 全部尺寸用 vmin，窄屏自动缩小，不需要处理。
- **来源自带、未改（2026-12-27 第一步时发现，待用户决定）：** 见下面“第一步”。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：input_full.json（2026-12-27）

[input_full.json](input_full.json) 按“页面整体 → 地面 → 树 → 主楼 → 两端的塔楼 → 屋顶中央的小塔 → 中央的门廊 → 墙上的阴影”写。大小以约 1280×900 的页面为准，位置和比例对照 GT 代码与截图量取。左右都指页面方向，文件里已写明。

- **动效检查：** GT 没有动画、过渡、悬停或点击变化，整页静止，不需要处理。
- **GT 瑕疵一，塔楼大窗两侧的小圆点不随页面缩放：** 圆点写成固定 5px，其余尺寸都随页面缩放。1280×900 时每列 6 个，375×667 时只剩 3 个，显得又大又稀。改法：圆点大小改成与其余部分相同的缩放单位。已在副本上试过，1280×900 和 900×900 逐像素不变，窄屏每列圆点变小变密。
- **GT 瑕疵二，几处约 1 像素的细缝：** 塔楼尖顶与墙面之间、小塔塔顶与白檐之间、老虎窗尖顶与窗身之间、山墙与横梁之间，由浏览器取整造成，随页面大小时有时无。改法：这几个三角形各下移 1 像素。已在副本上试过，1280×900 的细缝消失，其余部分不变。
- **未写入：** 上述细缝；各小窗的竖窗棂略偏左、个别窗格一两像素的宽窄差别。
