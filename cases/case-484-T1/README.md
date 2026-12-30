# Interactive 70's radio player / Pure CSS/Jquery

来源：<https://codepen.io/swordys/pen/rMygjR>（作者 swordys，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-30），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C387；档位：T1（按 GT 判定：来源只有拖动旋钮，固定在默认位置后 GT 没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：木壳与网布材质／旋钮和面板的高光阴影／刻度盘小字排布

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261230/` | GT 与来源的差异、来源截图、截图脚本和静态检查记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## 入库经过

2026-12-27 筛选时被淘汰，原因是“木纹、网布和金属面板都靠外部图片，其中一张已经打不开；正面有真实品牌名 SANGEAN”。用户 2026-12-30 从淘汰记录里选回（“捞回推荐的 16 个”）。

## GT 相对来源的改动（2026-12-30，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、尺寸、配色都不动。完整差异见 [review_20261230/source_to_gt.diff](review_20261230/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：运行脚本、stopExecutionOnTimeout 脚本、apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、外面多套的一层 `<body translate="no">` | 与作品和评分无关 |
| 删除页内脚本和 jQuery、jQuery UI、GSAP 三个库：三个旋钮不能再拖动，固定在来源打开时的位置；控制声音的代码一并删掉 | 拖动是连续变化，清单里已写明固定；声音难以评测 |
| 指示灯直接写上 `power_glow` 类（深绿色） | 来源的脚本一打开就会给它加上这个类，因为开关旋钮停在 OFF。脚本删掉后要写在页面里，画面才不变 |
| 删除旋钮和指示灯的过渡（0.1 秒、0.2 秒） | 没有状态变化了，用不到 |
| 删除没有用到的两个字体引用（Kaushan Script、Monoton） | 页面里没有文字用它们 |

- **定格的状态：** 来源打开时的样子。VOLUME 旋钮刻线朝正上方（0°），OFF/FM/AM 旋钮偏左指向 OFF（-25°），TUNE 大旋钮没有刻线，频率指针在刻度盘 5 附近（`left: 150px`），大旋钮上方的指示灯是深绿色。
- **静止状态：** 黄色径向渐变背景正中，一台正面的木壳收音机，圆角木纹外壳，底下露出两只黑色小脚。
  - 左边：浅色圆点网布喇叭，边缘有一圈白色内阴影。
  - 右边：米黄色面板。上面是深棕色刻度盘，有 0–10 标尺、AM 和 FM 两行频率、一排细刻度线、白色指针和斜向的玻璃反光；中间三个旋钮带斜向的长影子；底部是 SANGEAN 和 2 BANDS RECEIVER。
- **保留的交互：** 无。旋钮的手形指针没有动，但点击和拖动没有反应。
- **外部资源：** 三张图片和三种 Google 字体（Russo One、Asap、Pathway Gothic One）沿用来源的外链。
  - 木纹 `wood2.jpg`、网布 `dotty_mini.jpg`：复查淘汰案例时查过能打开，来源截图里也显示正常。
  - 拉丝金属 `brushed.jpg`（s21.postimg.org）：**能不能打开没有核对到**。来源截图里右侧面板是平整的米黄色，看不到拉丝，说明当时在云端没有加载出来。它只以 30% 的透明度盖在面板上，打不开时面板就是截图里的样子，不缺其他东西。
- **木纹、网布、品牌名（等用户定）：** 清单原先写“木纹、网布、金属改用 CSS，去掉品牌名”。核对后木纹和网布能打开，用户在 case-460 又说过“尽量尊重源码”，所以先保留原样，由频道统一问用户。
- **窄屏（未改，等用户定）：** 收音机宽度写死为 802px（含边框）。窗口窄于 802px 时左右都会被裁，左边那部分滚也滚不过去：768px 宽时每边少 17px，500px 宽时每边少约 151px，375px 宽时每边少约 214px，只剩喇叭右半和刻度盘左半。窗口高度小于约 382px 时上下也会被裁。
- **建议的改法：** 窗口窄于 840px 时整台收音机等比缩小，两边留一点空，840px 及以上不变。
- **来源自带、未改：** 指针正好压住 AM 一行里 1000 的首位数字，AM 的 1000 看起来像“000”；这是默认位置造成的，不是错误。大旋钮的外圈渐变有一处拼写错误（`rrgb`），浏览器会忽略这一行，用前一行同样颜色的写法，画面不受影响。
- **自检：** 见 [review_20261230/static_check.md](review_20261230/static_check.md)。GT 还没有在浏览器里打开核对过。
