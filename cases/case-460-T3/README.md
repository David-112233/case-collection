# 3D First Person Art Gallery - No Javascript!

来源：<https://codepen.io/ivorjetski/pen/gOPOvdB>（作者 ivorjetski，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C314；档位：T3（按 GT 判定：点击墙上开关后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：第一视角画廊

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

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、尺寸、配色都不动。完整差异见 [review_20261229/source_to_gt.diff](review_20261229/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：运行脚本、apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、只有注释的页内脚本 | 与作品和评分无关 |
| 视角固定为来源的默认画面（正对房门）。删除铺满窗口的 39 格悬停感应区和左右转身按钮 | 转身角度随指针位置连续变化，不是能分清的两种状态 |
| 删除画的说明文字、按住画时的放大 | 只在转身后才会出现 |
| 删除作者链接：画的 CodePen 链接、房门上的主页链接、三块牌子的购买链接和提示文字；牌子和上面的字保留 | 作者推广入口，牌子是房间画面的一部分 |
| 删除镜头和牌子的过渡 | 准静态要求去掉过渡 |
| 删除因以上改动不再起作用的样式 | 避免留下无用代码 |

- **静止状态（亮灯）：** 站在房间里正对后墙的透视画面。蓝灰色的墙，白色天花板，棕色木地板向远处收拢；后墙中间一扇带四块嵌板的门，微微向里开着；门上方一块绿色安全出口牌（奔跑小人和向下箭头）；门左边三块牌子，写着 Buy the landscape、Buy the still life、Buy the portrait；门右边一个白色小开关；左右墙各有一个大画框，只露出一部分，右边是人像画，左边是静物画（外链图片）。
- **保留的交互：**
  - 点墙上的开关关灯，再点恢复。关灯后墙、天花板和地板接近全黑，带一点暗绿；两幅画也变暗，出口牌仍是绿色并向周围发光，开关边缘有绿色亮边。直接切换，没有过渡。
  - 指针移到三块牌子上，亮灯时牌子内部变亮；关灯时文字变绿、周围有绿光。没有过渡。
- **外部资源：** tinydesign.co.uk 的三张图片（portrait.jpg、landscape.jpg、still-life.jpg），与来源相同。用户 2026-12-30 先说“留黑底”，随后改为“不行，还是留原图吧”“尽量尊重源码”。风景画挂在镜头背后的墙上，画面里看不到，按源码保留。云端的网络设置不允许访问这个网址，所以没有看过图片内容；打不开时画框里是黑底，左上角可能有图片打不开的小图标。
- **窄屏：** 来源本来就随窗口宽度等比缩小，GT 没有另作处理（已告诉用户，用户没有提出修改）。所有尺寸随窗口宽度变化，窄屏不会溢出，房间仍铺满窗口，但后墙上的东西会很小：375px 宽时开关只有约 4px，点不准，牌子上的字约 2px，看不清。
- **来源自带、未改：**
  - 关灯后牌子的字是黑字压在暗绿底上，几乎看不见，指针移上去才变绿。
  - 牌子的字在 1280px 宽时约 8px 高，1920px 宽时约 12px；开关分别约 13px 和 19px 见方。
  - 来源截图里，天花板与后墙的交线有几处轻微错位。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。
