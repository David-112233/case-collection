# CSS-Bash

来源：<https://codepen.io/amit_sheen/pen/GRByvQe>（作者 amit_sheen，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C685；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：三维棋盘盒

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261229/` | GT 与来源的差异、来源截图、几何推算图、截图脚本和静态检查记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-29，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261229/source_to_gt.diff](review_20261229/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：运行脚本、apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除 twitterButton 脚本（来源右下角的链接小图标） | 作者推广，外链脚本 |
| 20 秒一圈的自转定格在 `rotateX(60deg) rotateZ(330deg)`（来源第 18.33 秒的角度） | 连续动效定格在一帧；这个角度下打开后 30 枚棋子都看得到，合上时能看到顶面和两个侧面 |
| 删除盒子开合、棋子下落、Close 上移的过渡，以及 30 枚棋子各自的延迟 | 点击变化直接到位 |
| 合上时棋子改为不显示 | 来源把棋子停在棋盘上方 15em 处，只是下落动画的起点；窗口高过约 1030px 时会露在画面上方 |
| 合上时 Close 改为不显示，打开时直接出现在页面底部（位置与来源打开后相同） | 来源把它停在页面底边以外，只是上移动画的起点；合上时页面因此能多往下滚一行 |

- **静止状态（合上）：** 黑底正中一只斜放的浅色木盒，顶面是 4×8 的深浅棋盘格，带灰色细边，三面有木边，靠合页的一侧棋盘格直到盒边。
- **保留的交互：** 点盒子，盒盖翻开，变成左右两半的双陆棋盘：24 个三角（实心和细线轮廓交替）、30 枚立体圆棋子（深棕、浅木色各 15 枚），底部居中出现白色文字 “Close”；点 Close 回到合上的样子。
- **外部资源：** 木纹图 `assets.codepen.io/1948355/wood04.png`（454×626，2026-12-29 从云端能取到），按图片可以外链的规则保留；取不到时只剩纯色。
- **窄屏：** 待用户决定。字号 42px 写死，盒子不随窗口缩小：窗口窄于约 840px 时打开的棋盘被裁，窄于约 600px 时合上的盒子也被裁；375px 宽时打开后左右约各裁掉 200px 和 230px。
- **来源自带、未改，待用户决定：** 8 枚带 `moveable` 标记的棋子（每叠最靠里的一枚）本来应该点一下抬起，但来源的选择器写成了 `~ div`，而棋子是用 `<i>` 拼的，所以点了没有任何反应。改成 `~ i` 就会抬起 0.5em，再点放下。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。
