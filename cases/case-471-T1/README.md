# Frank Lloyd Wright Stained Glass CSS Grid

来源：<https://codepen.io/wendee/pen/ybpPar>（作者 wendee，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C411；档位：T1（按 GT 判定：来源和 GT 都没有动画、过渡和交互，GT 没有脚本，按难度模型 v2.1 为 T1）。
- 特色：赖特风格彩色玻璃窗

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

2026-12-27 筛选时被淘汰，原因是“只有横竖直线分格和人字纹，底色近乎一样，平面、难点少”。用户 2026-12-29 从淘汰记录里选回（“C411 彩色玻璃窗”）。

## GT 相对来源的改动（2026-12-29，duet）

`ground_truth.html` 以 `source.html` 为基础，窗户本身的样式和页面结构一字未改。完整差异见 [review_20261229/source_to_gt.diff](review_20261229/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：运行脚本、apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 外链的 normalize 5.0.0 样式表改成页内 `<style>`，内容相同（只去掉末尾的 sourceMap 注释） | GT 不留外链样式（门禁 G4）。对画面有作用的只有 `body{margin:0}` |

- **静止状态：** 来源本身就是静态的，不需要定格。黑底中央一扇 1024×824 的窗，由约 8px 粗的黑色窗棂分格，玻璃大多是白到灰绿的竖向渐变：
  - 最上一排五块：两端红色小方块，中间三块横长玻璃；
  - 左右两侧对称：一块矮横格，一块两倍高的横格，再一排三个小方格（中间一格深蓝），下面三根竖长玻璃；
  - 中间是三组 V 形，上下叠三层（共 18 片斜玻璃，斜度 35 度），每片从上到下由灰绿变白；V 形下面接六根竖长玻璃，比两侧的长；
  - 最下一排四块等宽的棕色玻璃，由左到右变深。
- **保留的交互：** 无（来源也没有）。
- **外部资源：** 无。页面里没有文字。
- **小窗口：** 待用户决定。以下按样式推算，没有实际看过：
  - 高度小于 824px 时，窗的顶部被切掉，滚动也看不到；1280×720 时切掉 52px，最上一排（含两块红色）只剩约 16px 高的一条。
  - 宽度小于 1024px 时，窗跟着变窄但高度不变，而斜玻璃不会同比变窄，于是互相压住：768px 宽时每片超出约 10px，V 形两半在中缝错开约 7px，V 形之间的竖黑线被盖住；375px 宽时超出约 20px、错开约 14px，两侧竖格只剩约 22px 宽。
  - 建议：窗口小于约 1056×864 时整扇窗等比缩小。尺寸全用 rem 和 em，只需按窗口大小设一个根字号；1280×900 及更大的窗口画面不变。
- **来源自带的其他瑕疵：** 没有发现。来源里有几条没用到的样式（`.item-6`、`.grid-2` 的底色因该元素高度为 0 而看不见），对画面没有影响，保留原样。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。2026-12-30 已渲染核对：通过，窄屏待定。
