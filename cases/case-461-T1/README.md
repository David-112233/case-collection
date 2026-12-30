# PS  Controller #purecss

来源：<https://codepen.io/khr2003/pen/MxyyMN>（作者 khr2003，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C465；档位：T1（按 GT 判定：GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：PS4 手柄

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261229/` | GT 与来源的差异、来源截图、截图脚本和静态检查记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-29，duet）

`ground_truth.html` 以 `source.html` 为基础，来源的样式和页面结构一字未改，只在样式末尾加了一段窄屏规则。完整差异见 [review_20261229/source_to_gt.diff](review_20261229/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：运行脚本、apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 不足 700px 宽时整只手柄等比缩小（2026-12-30） | 用户 2026-12-30：“等比缩小” |

- **静止状态：** 来源本身就是静态的，不需要定格。米黄到白的斜向渐变背景上，正中一只灰色游戏手柄：左上十字键，右上三角、圆、叉、方四个按键，中间触摸板，两侧竖条小按键（SHARE、OPTIONS），下方两个摇杆、扬声器孔和圆形标志键，两侧握把末端为深灰。
- **保留的交互：** 无（来源也没有）。
- **外部资源：** 只有两个摇杆的底纹小图（transparenttextures.com 的 otis-redding.png），按图片可以外链的规则保留。这个网址在云端打不开。
- **窄屏：** 窗口不足 700px 时，手柄连同按键、描边和文字一起随窗口宽度等比缩小；700px 及以上与来源一致。来源原来的做法是机身固定 560px 宽、两侧被裁，顶部肩键与机身错位。
- **来源自带、未改：**
  - 十字键旁的四个浅色小三角是文字符号 ⯅（U+2BC5），没有指定能保证显示它的字体；电脑上没有这个字形时会变成方框或换样子。
  - SHARE、OPTIONS 两处文字约 8px 高，又被压扁，灰底白字，很难看清。
  - `.bevel` 样式、空的 `.body-bottom`、没有写 `content` 的 `.top-buttons::before` 都不产生画面。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。2026-12-30 已渲染核对：通过。
