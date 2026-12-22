# 3D Walkman - Pure CSS Art

> **2026-12-22 起按案例构建流程重做（DEC-054）。** 沿用现有 `ground_truth.html`，核对见 [review_20261222/static_check.md](review_20261222/static_check.md)；按用户要求删去了音频（见下表最后一行）。按用户要求删除了旧流程生成的文件：`versions/pre-dec054/` 里的旧 input 与规则草稿、`input_problem.md`、`review_20261124/`（git 历史里仍可查到）。第一步 [input_full.json](input_full.json) 已由用户通过（原话：“可以，继续第二步”）。第二步规则草稿在 [rules_drafts/manual_v1/](rules_drafts/manual_v1/review.md)：17 条 Requirement、184 条条件，并列合并 33 条，用户通过并定上限 0.5、1、8.5（原话：“可以，继续进行第三步”）。第三步最终 [input.json](input.json) 与删句对照 [input_condense.md](input_condense.md) 已由用户通过（两处较弱推断不补）。第四步一致性检查清单见 [consistency_review.md](rules_drafts/manual_v1/consistency_review.md)，已按用户确认的方案修改（原话：“按照你的建议和方案改”）：input 改 5 处，规则放宽 3 条、同步 4 条，来源全部改到最终 input。用户 2026-12-22 09:07Z 要求开始完整评测（“可以，请你继续进行完整的自动化评测流程……”），规则按原话冻结，在生成任何模型输出之前。

来源：<https://codepen.io/ricardoolivaalonso/pen/RwBZMGB>（作者 ricardoolivaalonso，CodePen 公开作品，默认 MIT 许可）

当前阶段：`frozen`（入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C038；档位：T3（**暂定**，依据入库时的来源源码；`ground_truth.html` 完成后按 GT 的驱动方式重新判定，必要时用 `registry.py retier` 改名）。
- 特色：开盖随身听、内腔层次

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做，每步做完停下等用户。

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 以 `source.html` 为基础，结构、各部件的样式数值、文案、id 与 class 都不动。完整差异见 [review_20261222/source_to_gt.diff](review_20261222/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`stopExecutionOnTimeout` 脚本、`<body translate="no">` 的属性、`//# sourceURL=pen.js` | 与作品和评分无关（用户同意删除） |
| 删除拖动旋转：脚本里的 `h`、`unit`、`mouseDown`、`mouseUp`、`moveFunc` 及 `#h` 的 `mousedown`、`body` 的 `mouseup` 监听；删除 `body` 的 `cursor: grab` | 按住拖动随鼠标改变视角属于复杂交互，固定在来源的初始视角（`.main` 样式里的 `perspective(700vmin) rotateX(66deg) rotateZ(40deg) translateZ(-28vmin)`，与拖动公式在画面中心时的结果相同）；没有拖动后抓手光标会误导 |
| 删除播放键侧面格栅边框的 `animation: btn` 及 `@keyframes btn` | 边框由灰蓝到黄色每秒循环一次的提示闪烁，属于持续动画。静止状态取基础样式的灰蓝色 `#9ebec7`（关键帧起点，不用另写数值）；黄色只是循环的一端 |
| 删除 `.cr` 规则及 `@keyframes circle` | 播放时第二个耳机插孔中心的条纹圆片每 4 秒转一圈，属于持续动画。删去后圆片停在基础样式（关键帧终点除旋转外与基础样式相同），脚本对 `.cr` 类的切换保留，不再产生效果 |
| 7 条声波条的 `animation`（`wave`、`wave-2`、`wave-3`）改为固定高度，删除三组 `@keyframes` | 播放时地面上的声波条持续起伏，属于持续动画。静止状态取页面载入后 1300ms 那一帧（按关键帧和 ease-in 计算）：7 条全部可见、中间最高，像均衡器，最能代表“正在播放”；从左到右高度为 8.75、7.94、7.74、11.375、9.41、7.94、8.75vmin。其他时刻两端两条常为 0 高度，看不出是一组声波 |
| 脚本中 `setTimeout(() => waveElement.classList.add('is-wave-playing'), 1100)` 改为点击时立即添加 | 点击后的一次性延时，按“一次性过渡去掉时长、直接到终态”处理 |
| 删除仓门 `.c`、`.is-c-close` 的 300ms 过渡和播放键 `.button5`、`.is-button-pressed` 的 100ms 过渡 | 同上，点击后直接到终态 |
| 2026-12-22 删除音频：去掉 `<audio id="a">`（外链 `audio.mp3`）；脚本去掉 `playRadio`、`stopRadio` 和 `ended` 监听，改为点击播放键切换三项样式（`toggleStyles`），再点一次恢复 | 用户原话：“GT有问题：删去音频这一动效。这种动效很难评测。”没有音频就没有“播完自动复原”，结束方式改为再点一次恢复，与 case-231 一致。改前改后 7 个视口的默认态和播放态截图对比无差异（只有云端渲染每次都有的投影模糊噪点） |

- **静止状态：** 默认态即来源的初始画面：仓门以页面左侧的竖边为轴向外转开约 19°，露出深色内腔，播放键在原位。播放态见上表，声波条固定在 1300ms 那一帧。
- **保留的交互：** 点击机身侧面的播放键：播放键被按下（向机身内移动），仓门合上，地面上出现 7 条声波条；再点一次恢复默认态，可以反复切换。切换都是瞬时的。没有声音。
- **外部资源：** 无（音频已删）。没有外部字体和图片，文字用通用字体族。
- **档位复核：** GT 有“点击后进入并保持播放态”（按键、仓门、声波条保持到再次点击），按难度模型 v2.1 为 **T3**，与暂定一致，目录名不变。
- **自检：** 2026-12-22 重新核对，见 [review_20261222/](review_20261222/)：7 个视口、真实鼠标点击，点击进入播放态、再点恢复、第三次点击再进入均通过。截图要用软件渲染参数，否则标签和侧面插孔会丢失。
