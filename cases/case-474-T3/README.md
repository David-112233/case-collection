# Futuristic Car Dashboard

来源：<https://codepen.io/Manoj-EU/pen/MYeoZvb>（作者 Manoj-EU，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-30），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C419；档位：T3（按 GT 判定：点 IGNITE 后切换到会保持的整块仪表盘，点 SHUTDOWN 返回；驾驶模式四选一也会保持，按难度模型 v2.1 为 T3）。
- 特色：科幻汽车仪表

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261230/` | GT 与来源的差异、截图脚本和检查记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## 入库经过

2026-12-27 筛选时被淘汰，记的原因是“默认只有一个启动按钮，内容要点击后播放动画才出现”。用户 2026-12-30 从复查清单里选回（“捞回推荐的 16 个”），清单里写的改法是“固定时间和数值，去掉声音，点启动出现整块仪表盘”。

## GT 相对来源的改动（2026-12-30，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261230/source_to_gt.diff](review_20261230/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本、stopExecutionOnTimeout 脚本 | 与作品和评分无关；外链页面脚本会使门禁 G4 不通过 |
| 删除 three.js、gsap、RGBELoader 三个外链脚本 | 作品代码没有用到 |
| 删除 `styles.css`、`script.js` 两个引用 | 来源里就没有这两个文件，内容已经写在页面里 |
| 删除全部声音代码和右下角 SOUND ON 按钮 | 用户要求去掉声音 |
| 启动页和背景的循环动画定格在打开后 2.5 秒：标题渐变、四个圆环、底部提示的明暗、背景网格、扫描线 | 不保留连续动效；这一刻和筛选截图一致 |
| 仪表盘的循环动画：左右面板顶部亮线定格在最亮；两圈刻度停在起始位置；删除用不到的闪烁动画 | 不保留连续动效 |
| 点启动后直接出现仪表盘，点 SHUTDOWN 直接返回：删除抖动变色、淡入淡出、指针扫一圈的开场，以及全部过渡和延迟 | 点击和悬停的变化直接到位 |
| 行车数值固定在作者模拟程序的第 10 秒，随机抖动取零 | 数值不再变化 |
| 时间固定为 10:24:36 AM 和 10:24 AM，日期固定为 2025-01-01 | 原来读电脑时钟；日期取来源占位的那一天，格式按来源脚本 |

- **启动页：** 近黑的深蓝底，中间是青到粉渐变的 QUANTUM DRIVE 标题、一行小字、带三圈彩色圆环的圆形 IGNITE 按钮，最下面一行提示。最里面第四圈在来源里就被按钮挡住，看不见。
- **仪表盘：** 顶部一条信息栏；中间三栏，左边转速表、右边车速表，中间是档位、驾驶模式、系统监视、G 值和控制台；底部六格数据。固定的数值：转速 4757、车速 75、BOOST 8.8、TORQUE 238、TURBO 26（条 88%）、POWER 381、THROTTLE 49%、LAT-G 0.27、LONG-G -0.15、档位 D。其余数值来源本来就是固定的。
- **保留的交互：** 点 IGNITE 显示仪表盘，点 SHUTDOWN 返回；ECO、NORMAL、SPORT、TRACK 四选一，点中的变成青底黑字，不影响数值；启动按钮、SHUTDOWN 和模式按钮的悬停样式，启动按钮按下时略微缩小。
- **外部资源：** 只有 Google Fonts 的 Orbitron 和 Rajdhani 字体样式表。电源、灯泡、水滴、电池等小图标是文字符号，由电脑自带字体显示，不同系统样子会不同。
- **窄屏：** 来源自带两档布局：900px 以下中间栏移到最上面、左右表并排，600px 以下全部排成一列。按尺寸计算 375px 宽时横向放得下，未改。
- **来源自带、未改：**
  1. 两个表盘的 28 根刻度没有围着表盘排开，而是挤在顶端成一小簇。原因是旋转中心写成了刻度自己的高度，不是表盘的中心。
  2. 转速显示四位数 4757，下面的单位却是 RPM×1K，数字也几乎顶满中间的小圆；窗口高度低于 800px 时会略微超出小圆。
  3. 车速指针按满量程 260 计算，刻度数字到 270，所以指针比数字多偏约 3°。
  4. 启动前仪表盘虽然看不见，但仍占位置；窗口矮或窄时，启动页也能上下滚动。
- **自检：** 见 [review_20261230/static_check.md](review_20261230/static_check.md)。GT 还没有在浏览器里打开核对过。
