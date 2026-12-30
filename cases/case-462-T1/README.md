# CSS Art Polariod Camera

来源：<https://codepen.io/kassandrasanch/pen/WNxJZyz>（作者 kassandrasanch，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C316；档位：T1（按 GT 判定：来源和 GT 都没有动画、脚本和交互，按难度模型 v2.1 为 T1）。
- 特色：宝丽来相机

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261229/` | GT 与来源的差异、截图脚本和检查记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## 入库经过

2026-12-27 筛选时被淘汰，原因只是“真实品牌是画面主体”和“拍立得已有 case-234”。用户 2026-12-29 从淘汰记录里选回（“C316 宝丽来相机”），并要求单独做 GT（“6个捞回的，请你分别开6个新任务做GT，任务命名为案例名称就行”）。品牌文字和图形按来源保留。

## GT 相对来源的改动（2026-12-29，duet）

`ground_truth.html` 以 `source.html` 为基础。作品自己的样式和相机的页面结构一字未改，只动了下表几处。完整差异见 [review_20261229/source_to_gt.diff](review_20261229/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本 | 与作品和评分无关 |
| 删除外链 jQuery 3.5.1 | 页面没有任何脚本用到它；外链页面脚本会使门禁 G4 不通过 |
| 外链 reset-2.0 样式表改为内联 `<style>`，内容原样 | 外链页面样式表会使门禁 G4 不通过 |
| 外链 Font Awesome 5.15.1 样式表改为内联，只留用到的 `.fas`、加号、减号三条规则；图标字体也内嵌在页面里，只含加号和减号两个字形 | 同上；字形轮廓、字宽和行高数据与原字体一致，所以图标的位置、大小和压印阴影不应改变 |

- **静止状态：** 白底中央一台黑色拍立得正面：左上白色闪光灯，旁边加号小按钮和圆形小窗；中间大镜头，下面一段红橙黄绿蓝彩虹条；右上取景窗，下面一个小滑钮，两侧是与机身同色、只靠明暗边显出来的减号和加号；左下红色快门钮，右下 “One Step+” 字样；下半部是更宽的出纸仓，中间有滑动开关和一道横向出片口，底部依次是五道横杠的标志、“Polaroid”、“I-TYPE CAMERA”。来源本身就是静态的，不需要定格。
- **保留的交互：** 无，来源也没有。
- **外部资源：** 无。文字用系统的 Arial，没有 Arial 的系统会用替代字体。
- **窄屏：** 相机按窗口短边等比缩放，宽约为短边的三分之二，375px 宽时也完整，没有另做处理。
- **来源自带、未改：** 边框线和镜头上的细同心环用固定像素写成，窗口越小，环数越少、边线显得越粗。“One Step+” 的字距也是固定像素，红色加号紧贴字母 p。浏览器标签页标题把 Polaroid 拼成了 “Polariod”，画面里的拼写是对的。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。2026-12-30 已渲染核对，六个视口都与来源逐像素相同。
