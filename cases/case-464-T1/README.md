# Cafe illustration

来源：<https://codepen.io/walickialbert/pen/eYBqbPa>（作者 walickialbert，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C440；档位：T1（按 GT 判定：来源和 GT 都没有动画、过渡和交互，GT 没有脚本，按难度模型 v2.1 为 T1）。
- 特色：遮阳棚咖啡店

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

## 入库经过

2026-12-27 筛选时被淘汰，原因是“带描边的扁平插画，没有立体和光影，考查点少”。用户 2026-12-29 从淘汰记录里选回（“C440 遮阳棚咖啡店”）。

## GT 相对来源的改动（2026-12-29，duet）

`ground_truth.html` 以 `source.html` 为基础，页面结构和插画各部件的样式一字未改，只有最外层容器多了小窗口的等比缩小。完整差异见 [review_20261229/source_to_gt.diff](review_20261229/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：运行脚本、apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除右下角固定的 “Follow @albertwalicki” 白色小框（`.twitter` 的元素、样式和 platform.twitter.com 外链脚本） | 作者的推广按钮，不属于插画；外链页面脚本会使门禁 G4 不通过。它固定在窗口角上，不参与排版，删掉不影响插画位置 |
| 最外层 `.wrapper` 固定为原来的最大宽度 706px，窗口窄于 800px 或矮于 860px 时用 `transform: scale()` 整幅等比缩小 | 来源在小窗口里会裁切和重叠；用户 2026-12-30 同意（“都按建议做”） |

- **静止状态：** 来源本身就是静态的，不需要定格。浅灰底中央是一间深紫色描边的扁平小店：
  - 顶上一条粉色横梁，下面是白黄相间九条的梯形遮阳棚，棚沿是灰、深黄相间的九片圆弧垂边；
  - 粉色墙面散布深粉砖块，左右各一扇蓝色窗，有斜向反光，窗内有两椅一桌的淡影，下方是米色窗台，墙脚左右各一块深粉基座；
  - 中间是米色门框和蓝色玻璃门，有竖直把手和一块斜挂的白色小牌；
  - 右侧紧靠一个白色细高箱子（源码里叫 dustbin），左侧是棕色花盆里的两团绿色树冠；
  - 底部一条地面线，上方三朵平底白云。
- **保留的交互：** 无（来源也没有）。
- **外部资源：** 无。页面里没有文字。
- **小窗口：** 整幅等比缩小，倍数取“窗口宽 ÷ 800”和“窗口高 ÷ 860”里较小的一个，最大为 1，所以 1280×900 及更大的窗口画面与来源一致。来源原来的问题：窗口矮于 852px 时顶上的大云被切，窄于 796px 时左边的云被切，窄于约 670px 时花盆压到房子上，窄于 544px 时房子超出右边并出现横向滚动条。
- **来源自带的其他瑕疵：** 没有发现。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。2026-12-30 改窄屏后已渲染核对：通过。
