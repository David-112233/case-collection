# 3D Bookcase

来源：<https://codepen.io/austinkregel/pen/nqJVaW>（作者 austinkregel，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-30），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C448；档位：T3（按 GT 判定：点击后进入会保持的状态（翻面、打开），按难度模型 v2.1 为 T3）。
- 特色：三维书本展示页

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261230/` | GT 与来源的差异、来源截图、几何推算图、截图脚本和静态检查记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-30，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261230/source_to_gt.diff](review_20261230/source_to_gt.diff)。

用户 2026-12-30 按清单选定捞回，清单写的是“补画封面，改掉封底的暴力简介，点击翻面或打开”。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：运行脚本、apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 补画三张封面图（页内 SVG，自己画的）：第一本是橙子片猫脸，第二本是戴红领结的灰猫，第三本是坐在麦穗中的棕猫；第三本封底的图用同一张 | 来源的 `../images/1.png`、`2.png`、`3.png` 没有随作品发布，封面是空的 |
| 第三本封面图的位置由 `100% 95%` 改为 `100% 100%` | 新画的猫和麦穗要贴着封面底边，否则悬空 10px |
| 第二本的标题字体换成 Stint Ultra Condensed 的子集（SIL OFL 1.1，内嵌，改名 Cover Condensed），书名字号 138px 改为 100px | 来源的字体文件没有随作品发布，书名超出封面；新字体很窄，书名、“by”、“A novel”和 i 上的黄点仍在来源的位置 |
| 第一本封底简介：抢劫、强奸、酷刑、谋杀改为偷鱼、打碎花瓶、半夜嚎叫，“入狱”改为“被禁足” | 暴力内容 |
| 第二本封底简介：“Tyrant, blackmailer, racketeer, murderer”改为“Charmer, dealmaker, schemer, strategist”，“deadliest”改为“craftiest” | 同上，语气较轻，一并改掉 |
| 删除书本转动、封面翻开、内页切换的过渡 | 点击和悬停的变化直接到位 |
| jQuery 1.8.3、打不开的 `js/books1.js`、Modernizr 换成等效的页内脚本；`<html>` 直接写上 Modernizr 会加的 `no-touch` | GT 不留外链脚本 |
| 删除不起作用的样式：Modernizr 的回退规则、页面没有用到的木纹和书架背景图规则、Lato 字体的 `@import` | 木纹和书架图没有元素使用；`@import` 写在其他规则后面，浏览器本来就忽略 |
| 删除顶部细栏（两个 Codrops 链接）、Demo 1、Demo 2 导航和橙色小字“Best viewed in WebKit browsers”，连同只给它们用的样式（2026-12-30） | 站外链接、不存在的页面和浏览器提示；用户 2026-12-30：“都按建议做” |
| 标题区下内边距由 40px 改为 85px（2026-12-30） | 补回被删内容占的 45px，标题到书的距离与来源相同；不补时打开第二本，翻开的封面会盖住标题 |

- **静止状态：** 浅灰底。左上方是标题“3D Book Showcase”。主体横排三本书（橙、黑、绿），正面朝前，书下有投影；每本书下方有 Flip、View inside 两个按钮，再下面是作者、书名和简介。
- **保留的交互：**
  - 点 Flip，书翻到封底；再点回到正面。
  - 点 View inside，书稍微放大，封面向左翻开约 160 度，露出白色内页，按钮变深红；再点合上。同时只能打开一本，打开另一本时前一本自动合上。翻到封底的书也可以直接点 View inside。
  - 打开后点内页上方的“<”“>”翻页，每本三页；再次打开回到第一页。
  - 指针移到正面朝前的书上，书直接转约 35 度，露出书脊；移开恢复。
- **没有连续动效，不需要定格。**
- **外部资源：** 无。正文字体仍按来源的 Lato、Calibri、Arial 顺序取本机字体。
- **窄屏：** 保留来源自己的换行，不另作处理（用户 2026-12-30：“都按建议做”）。书固定 300px 宽，窗口变窄时三本变成两列、一列；900px 宽时两列，768px 及以下一列，375px 宽时书和内页都完整。
- **来源自带、未改：**
  - 打开靠左的书时，翻开的封面有一部分伸到页面左边以外（1280px 宽时第一本约伸出 220px）。伸出的部分是纯色，没有内容。
  - 打开第二、第三本时，翻开的封面会盖住左边那本书。
  - 有一本处于封底、又打开着另一本时，再去打开第三本，前一本合上后悬停不再转动，点一下它的 Flip 两次即恢复。
- **自检：** 见 [review_20261230/static_check.md](review_20261230/static_check.md)。2026-12-30 已渲染核对：通过。
