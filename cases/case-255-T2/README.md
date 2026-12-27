# Paperfold

来源：<https://codepen.io/jhsu/pen/DjPdNG>（作者 jhsu，CodePen 公开作品，默认 MIT 许可）

当前阶段：`full_draft`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C051；档位：T2（按 GT 判定：折叠固定在半开状态后没有动画和脚本；只剩按钮悬停变色，只改自身、移开即还原，按难度模型 v2.1 为 T2）。
- 特色：折叠信息流、连续纸褶

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `input_full.json` | 第一步：由 GT 写的完整版需求（2026-12-27，待用户审核） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户审核 `input_full.json`；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第二步（写规则），每步做完停下等用户。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性 | 与作品和评分无关 |
| 删除全部脚本：CodePen 的 stopExecutionOnTimeout、Modernizr、prefixfree、jQuery、html5slider 和作者脚本 | 折叠状态已写成静态结构，不再需要；外链脚本也会使门禁 G4 不通过 |
| `.hidden` 由一份内容改为脚本生成的 2 组折页、4 个折面（每个折面裁出同一份内容的一段） | 脚本删除后仍保持折叠画面 |
| Time 滑杆和旁边的数字由 0 改为 60 | 与折叠程度一致 |
| 删除折叠、See More 的过渡 | 没有状态切换，过渡不再有作用 |
| 页面不足 886px 宽（侧栏加信息流的最小宽度）时，侧栏和信息流一起等比缩小，透视距离和透视中心同步缩放 | 用户 2026-12-27 原话：“窄屏改称等比缩小可以” |

- **静止状态：** 折叠停在展开 60% 的状态（用户 2026-12-27 原话：“我觉得C051可以保留，就保留成你发的这个总览图里的静止状态，折叠到中间状态，很考验模型生成阴影和空间的能力”）。原作脚本引用了没有定义的 `transformString` 和 `clock`；补上 `transformString` 后，用作者自己的 `open(0.6)` 算出各折面的角度、高度和底色，再把结果写成静态 HTML。
- **保留的交互：** 只剩 Open 按钮的悬停和按下变色（Post 按钮在来源和 GT 里都是隐藏的，页面上看不到；2026-12-27 更正）。点击 Open 和 See 5 More Posts 不再展开；滑杆、复选框、输入框能操作，但不影响画面（三个滑杆在来源里就没有绑定事件）。
- **外部资源：** 无。头像是内嵌的真人照片，保留原样；写 input 时怎么交代头像需要用户定。
- **来源自带、未改：** 页面高度低于约 720px 时，最下面的内容会被切掉，而且不能滚动（来源 `body` 是 `overflow: hidden`），未改。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。

## 第一步：`input_full.json`（2026-12-27，duet）

以 `ground_truth.html` 的代码和云端截图（1280×900 为主，另看 1920×1080、1280×640、900×900、500×800）为准。用户 2026-12-27 原话：“没问题，然后新开4个任务开始进行案例构建流程……第一步完成后找我审核后开始第二步。”

**待用户定（GT 未改）：**

1. **折线处的文字没有对齐。** 折面的裁切位置是按另一种字体的内容高度（315px）写死的，云端字体下内容高 309.5px，所以 Sebastian 正文第一行的上半截被切掉，Tom 正文的下半截在谷线下方重复露出一次，第一条谷线上还有一条细缝。用 Liberation Sans（与 Arial 等宽）时内容高 319.5px，同样会错位。
   改法：四个折面都改成 78.75px 高，裁切位置统一从内容顶部算起（0、−78.75、−157.5、−236.25px）。在仓库外试过，两种字体下文字都能跨折线接上，细缝消失；1280×900 截图中只有折叠区有变化。
2. **头像。** 页面上能看到 7 张不同的内嵌真人照片（Vera 的一张用了 3 次），`input_full.json` 先照实描述了每张照片的内容。被测模型拿不到这些照片。
3. **侧栏控件。** 滑杆能拖动，但旁边的数字和折叠程度都不变；`input_full.json` 照实写了。
