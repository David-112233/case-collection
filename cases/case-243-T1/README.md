# CSS: Severance Office

来源：<https://codepen.io/alvaromontoro/pen/zxvqodP>（作者 alvaromontoro，CodePen 公开作品，默认 MIT 许可）

当前阶段见 [registry.csv](../registry.csv)（入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C029；档位：T1（入库时按来源源码暂定为 T3，GT 完成后复核改为 T1，见下文“档位复核”）。
- 特色：四工位办公室、隔板交错

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |
| `ground_truth.html` | 准静态参考页（见下文“GT 相对来源的改动”） |
| `review_20261124/` | GT 自检：来源差异、静态检查与渲染核对记录、本地测量脚本 |
| `input_full.json` | 第一步：由 GT 写出的完整版需求 |
| `rules_drafts/manual_v1/` | 第二步：依据 input_full 写的规则草稿（`eval_rules.json`、`review.md`）；生成脚本在 `evaluations/R02_20261117_static-v3/cases/case-243-T1/evaluation/preparation/build_rules.py` |
| `input.json` | 第三步：精简改写后的最终 input |
| `input_condense.md` | 第三步：删句与改写对照、换成大致说法的数值、逐条对照结果 |
| `versions/pre-dec054/` | 切换案例构建流程（DEC-054）前的旧 input、旧 input_problem.md 和 12 月 8 日的旧规则草稿，只作历史保留 |

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 以 `source.html` 为基础，四个工位和中央立柱的结构、样式数值都不动，只删 CodePen 样板和旋转动画。完整差异见 [review_20261124/source_to_gt.diff](review_20261124/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 头部样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical；`<body translate="no">` 改为 `<body>` | 与作品和评分无关（用户同意删除） |
| 删除 `article` 的 `animation: spin 20s -13s linear infinite` 和 `@keyframes spin` | 勾选后整个场景绕竖轴持续旋转，准静态要求去掉 |
| `article` 的 `transform` 由 `… rotate3d(0,0,1,-30deg) translate3d(0px, 100px, -100px)` 改为 `… rotate3d(0,0,1, 234deg)` | 固定在来源打开时的默认画面，见下 |
| 删除左上角的“Animate”复选框（`<label><input type="checkbox"> Animate</label>`）、它的 `label` 样式，以及“未勾选时暂停动画”的 `body:has(input:not(:checked)) *` 规则 | 复选框唯一的作用是开关旋转；旋转去掉后它没有任何效果，留着会误导 |

- **静止状态：** 来源打开时复选框未勾选，动画以 `-13s` 的延迟暂停，画面停在关键帧的 13/20 处，即绕竖轴 234°；由于动画一直生效（只是暂停），`article` 上原来写的 `rotate -30deg` 加平移从来不会显示。GT 把这一默认画面写成静态 `transform`（数值由关键帧线性插值得出，与 `spin` 关键帧同一写法），所以 GT 与来源打开时看到的画面相同。另一个可选做法是改用 `article` 原来写的 `-30deg` 加平移，那是作者写下却从未显示的姿态，没有选。
- **保留的交互：** 无（来源唯一的交互是开关旋转的复选框）。
- **外部资源：** 无。
- **档位复核：** 去掉旋转和复选框后，GT 没有任何动态和交互，按难度模型 v2.1 为 T1，由暂定 T3 改为 T1（`registry.py retier`）。
- **作品价值：** 旋转只是展示用的可选动画，作品的空间价值在四个工位围绕中央立柱交错排列、隔板与电脑和桌面的遮挡、抽屉厚度、键盘与地面投影，静止后都在，所以照常改造。
- **自检：** 静态检查通过；用云端浏览器经 raw.githack 在 1280 与 500 宽视口截图核对，GT 与来源默认画面除复选框外一致，GT 不改。本地测量脚本 `review_20261124/gt_check.py` 已备好（同时截来源作对比）。见 [review_20261124/static_check.md](review_20261124/static_check.md)。

## 案例构建流程（DEC-054，2026-12-22，duet）

按 `reference/skills/case-construction/SKILL.md` 进行。第一、二步完成时流程刚切换，没有用 `registry.py set-stage --by-user` 记录，用户的通过原话记在这里；第三步通过后用 `--by-user` 记为 `consistency_review`。冻结由用户做。

| 步 | 产物 | 用户的话 |
|---|---|---|
| 准备 GT | 沿用 2026-11-24 的 GT | 2026-12-22 04:34 UTC：“请你按照以上要求，依据case-243的GT，完成第一步” |
| 第一步 | `input_full.json` | 06:58 UTC：“然后开始第二步。” |
| 第二步 | `rules_drafts/manual_v1/` | 07:13 UTC：“模块上限改成页面背景0.5，地面0.5，方柱0.5，工位8……其他没什么问题，继续第三步可以”；07:14 UTC：工位“改成8.5” |
| 第三步 | `input.json`、`input_condense.md` | 08:01 UTC：“好，可以开始进行第四步，做一致性检查……我确认后再进行修改”（台账记 `consistency_review`） |
| 第四步 | 改正 input 两处、删去 GT 里看不见的三句、规则改正 2 条、删 4 条、放宽 11 条，来源改到最终 input（150 条） | 08:14 UTC：“按方案修改”；待用户确认后冻结 |

**渲染基准：** 云端截图用 `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`、1280×800、像素比 1。默认参数下左侧两块隔板会缺块、随像素比变化，换成软件渲染后与代码几何一致。

**第一步的取舍：**
- 默认画面里完全看不见、没写的：对面工位的笔筒和铅笔（被隔板和方柱挡住，0 像素）、桌面走线孔（被显示器挡住）、电脑下的淡阴影、对面工位显示器多出的后仰角度，以及显示器下的八角形垫块、两立柱间的横杆、显示器底面（都不到 20 像素）。
- 很小但看得见、照实写了的：浅青色薄板（约 86 像素）、纸巾盒里的纸巾（约 360 像素）、地面的中心暗带。显示器背面（只露出边，约 140 像素）、背面格栅和地面的淡斜纹第一步写了，第四步核对后判为看不见，从最终 input 和规则删去。
- 用户补充的写法：同级由简到难；立体物体的左右以物体自身为准（工位按坐在桌前、面对电脑的人算，方柱在桌子左端）。
- 用户删改：椅垫“伸到桌子底下”判为错误，从 input_full 和规则删去；“隔板右端伸到地面中部方块的边上”看不出，从 input_full 删去；各工位椅垫露出多少按用户要求写回并设条件。

**第四步一致性检查（用户 08:14 UTC 同意）：** 用软件渲染截图逐项对照，并把某个细节去掉再截图比较像素，判断看不看得见。
- 改正：显示器侧面细缝是半高处一道前后方向的横缝，不是竖缝（input_full 4.8.6.2、最终 input 第 11 段、SR-4.8.6.C6）；方柱只有朝左手工位那面的竖条看得见，最终 input 第 5 段和 SR-3.4.C3 只写这一条。
- 删去：显示器背面与格栅、地面斜纹（input 和规则同步删）；由其他条件推出的抽屉柜离地高度（原 SR-4.6.C4，input 描述保留）。
- 放宽：数值换成大致说法的 11 条规则，改用同样的说法判；SR-1.1.C2 只判明显多余的标题、说明、按钮。
- 来源：每条规则的 source_quote、source_refs、source_basis 改为最终 input，SR-1.1.C2、SR-2.1.C2 记为推断。
- 看过不改：屏幕边框两个小圆点很淡（去掉后像素最多差 18/255），放大看得清，保留；方柱侧面的淡渐变保留。
