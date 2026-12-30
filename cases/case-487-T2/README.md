# Credit Card Pure CSS

来源：<https://codepen.io/FilipVitas/pen/ddLVZx>（作者 FilipVitas，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-30），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C591；档位：T2（按 GT 判定：悬停只改变银行卡自身，移开即还原，按难度模型 v2.1 为 T2）。
- 特色：珊瑚色银行卡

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

2026-12-27 筛选时被淘汰，原因是卡面有真实银行和发卡组织标志，写着真实姓名。用户 2026-12-30 从淘汰记录里选回（“捞回推荐的 16 个”）。

## GT 相对来源的改动（2026-12-30，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、尺寸、配色都不动。完整差异见 [review_20261230/source_to_gt.diff](review_20261230/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：两段运行脚本、apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性，以及末尾只有注释的脚本 | 与作品和评分无关 |
| 外链 reset-2.0 样式表改为内联 `<style>`，内容原样 | 外链页面样式表会使门禁 G4 不通过 |
| 删除开场翻转动画（来源打开后卡片在 2.5 秒里翻到背面再翻回正面） | 连续动画不保留；播完就是正面，GT 直接显示正面 |
| 删除悬停翻面的 0.7 秒过渡 | 悬停变化保留，直接到位 |
| 窗口 440px 及以下时，卡片和背景斜条按窗口宽度等比缩小（样式末尾新增一段媒体查询） | 来源窄于 400px 时卡片左右被切；用户 2026-12-30 原话：“都按建议做” |

- **静止状态：** 卡片正面，就是来源开场动画播完后的画面。左边深灰渐变、右边珊瑚色渐变的背景，两条斜边正好和卡片上的两条斜边接成一条线；卡片 400×250px，在页面正中。
- **保留的交互：** 指针移到卡片上，卡片直接显示背面（灰底、黑色磁条、白色签名栏里的 CCV 123、两段说明文字）；移开就回到正面。
- **标志和姓名：** 保留来源原样（用户 2026-12-30 原话：“都按建议做”）。卡面右上的银行标志、右下的双圆标志、“mr Filip Vitas”，以及背面说明里的 Monzo Bank 和 MasterCard 都没有改。
- **外部资源：** 只有 Montserrat 字体的 Google 样式表（“INVESTOR”、“CCV”和背面文字用它）。卡号字体内嵌在样式里。右下角的 inspiration 链接指向 dribbble，保留原样。
- **窄屏：** 宽于 440px 时与来源相同。440px 及以下，卡片保持 400:250 的比例缩小，两边留白约为窗口宽的 4.5%；背景斜边一起缩，仍和卡片上的斜边接成一条线。右下角的 inspiration 链接字号不缩。
- **来源自带、未改：** 竖屏窗口里，背景珊瑚色斜边靠近页面顶部和底部的一小段会变成竖直边（右侧背景只占窗口宽的 60%，斜边伸出去的部分被裁）；窗口较高时右上角有一条很淡的斜影；441 到约 465px 宽的瘦高窗口（如 441×800）右下角会露出一个小白角，440px 及以下已随等比缩小补上。
- **自检：** 见 [review_20261230/static_check.md](review_20261230/static_check.md)。2026-12-30 改窄屏后重新渲染核对：通过。
