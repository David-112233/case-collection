# CSS CodePen Room Furniture Challenge Results!!

来源：<https://codepen.io/ivorjetski/pen/oNVwbzL>（作者 ivorjetski，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C324；档位：T3（按 GT 判定：点击后进入会保持的状态，按难度模型 v2.1 为 T3）。
- 特色：一点透视的卧室

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本、stopExecutionOnTimeout 脚本 | 与作品和评分无关 |
| 吊扇旋转和飞虫的动画写成第 1.5 秒的静态值 | 用户 2026-12-27：“只保留点击后变化的动效……不保留连续变化的动效” |
| 删除各处过渡 | 准静态要求去掉过渡 |
| 让墙上开关和落地灯拉绳能用鼠标点：外层容器不再挡住鼠标 | 来源写错，鼠标点不到；用户 2026-12-27：“两个都修” |
| 删除左下角作者签名链接 | 与作品无关 |
| 删除脚本 | 脚本不影响画面 |

- **静止状态：** 一间一点透视的卧室：蓝灰墙面和天花板，左墙白色窗户透光，右墙斜挂一幅彩色编织画和一个开关；正墙前是塞满书的书架和深色壁龛，中间白色床和两只紫色枕头，左边落地灯，地上菱格花纹地毯，顶上吊扇和筒灯，各处有明暗和投影。
- **保留的交互：** 点右墙开关，天花板四盏筒灯变亮，开关翻向另一侧，地板也稍微变亮；点落地灯的拉绳，灯罩、灯杆和上下两片光变亮，拉绳变长。两处互不影响，再点一次恢复。
- **外部资源：** 无。
- **窄屏：** 来源自带响应式：窄屏把床换成婴儿床或懒人沙发，不需要处理。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
