# Combination padlock

来源：<https://css3dlab.edgarasneverdauskas.com/models/padlock/>（作者 Edgaras Neverdauskas (Evirtual)，CSS 3D Lab 公开作品；页面注明代码片段为 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-29），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C722；档位：T3（按 GT 判定：点击转轮按钮会改变并保持数字，三位对上后锁梁打开并保持，按难度模型 v2.1 为 T3）。
- 特色：三位密码挂锁，数字转轮和可打开的锁梁

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 来源副本，不改。代码逐段抄自来源页面公开的代码框，外面只加了居中和底色的最小外壳 |
| `source.html` | 来源预览，与上一个文件相同 |
| `source_original.html` | 修改前的来源副本，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261229/` | GT 与来源的差异、画面和检查记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-29，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261229/source_to_gt.diff](review_20261229/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除数字转轮、锁梁抬起和转开、锁身下沉、三角标记变亮、按钮按下的全部过渡和延迟 | 点击后的变化去掉过渡，直接到位 |
| 删除四处说明过渡的源码注释 | 注释要和代码一致 |

- **静止状态：** 浅灰紫底中央是一把紫色挂锁，从右上方略微斜看，锁身是有厚度的圆角方块；上方是银色 U 形锁梁，两脚都插在锁身里；锁身正面三列，每列上下各一个深色箭头按钮，中间一排白底黑字显示 2、0、3；数字左右各有一个暗淡的青色三角；锁下方写着 Code 3 · 1 · 4。
- **保留的交互：** 点上箭头该位加一，点下箭头减一，9 之后回到 0；聚焦按钮后按键盘上下键效果相同；按住按钮时按钮下陷、整把锁略微下压。每位各点一次上箭头，数字变成 3、1、4，锁梁直接抬起并向后转开，右脚离开锁身，锁身略微下移，两个青色三角变亮；任何一位再改动，锁直接合上。
- **外部资源：** 无。样式里写了 Inter 字体但来源没有附带字体文件，电脑没装时用系统字体，字形和字宽会略有不同。
- **窄屏：** 全部尺寸随窗口短边等比缩放，不需要处理。
- **来源自带、未改：** 没有发现。
- **自检：** 见 [review_20261229/static_check.md](review_20261229/static_check.md)。GT 文件本身还没有在浏览器里打开核对过。
