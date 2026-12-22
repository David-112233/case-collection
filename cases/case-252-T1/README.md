# Responsive banners (clean markup, CSS grid & variables)

> **2026-12-22 起按案例构建流程重做（DEC-054）。** 沿用现有 `ground_truth.html`。旧流程的文件（`versions/pre-dec054/` 里的旧 input 与规则草稿、`input_problem.md`）已删，需要时到 git 历史里找；旧的 GT 记录 `review_20261124/` 暂时保留（里面有 GT 相对来源的差异），是否删除待用户统一。当前进度：GT 已核对（[review_20261222](review_20261222/static_check.md)），按用户决定删了外链 prefixfree 脚本，第一步 [input_full.json](input_full.json) 用户已通过（“可以进入第二步”），第二步规则草稿 [rules_drafts/manual_v1](rules_drafts/manual_v1/review.md) 已写，模块上限用户已定（页面 1、投影 0.5、横幅 8.5）。

来源：<https://codepen.io/thebabydino/pen/pBmMaJ>（作者 thebabydino，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-11-24），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C041；档位：T1（入库时暂定，GT 完成后复核仍为 T1）。
- 特色：斜切编号条、圆标压层

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做，每步做完停下等用户。

## GT 相对来源的改动（2026-11-24，duet）

`ground_truth.html` 由 `source.html` 复制后只做以下改动，`<style>` 与 `<body>` 内容逐字不动（完整差异见 [review_20261124/source_to_gt.diff](review_20261124/source_to_gt.diff)）：

| 改动 | 原因 |
|---|---|
| 删除 `apple-touch-icon`、`apple-mobile-web-app-title`、`icon`、`mask-icon` 四个 CodePen 图标与元信息，删除 `<link rel="canonical">`，`<body translate="no">` 改为 `<body>` | CodePen 页面样板，与评分无关（用户同意删除）；来源与作者见本文件开头 |

- **prefixfree 脚本：** 2026-11-24 时保留，2026-12-22 按用户原话“删掉”已删除（见下节）。
- **保留：** 两种版式之间的响应式切换（775px 以下变为窄屏版式，这是作品的一部分）。
- **静止状态：** 来源没有任何动画、过渡或交互，默认画面即静止画面，无需另选。
- **档位复核：** 仍为 **T1**（无任何动态、无交互），目录名不变。
- **自检：** 截图测量脚本 [review_20261124/shot_gt.py](review_20261124/shot_gt.py)，渲染核对见 [review_20261124/static_check.md](review_20261124/static_check.md)。

## GT 核对与第一步（2026-12-22，duet）

- GT 核对见 [review_20261222/static_check.md](review_20261222/static_check.md)：唯一的外部资源是 prefixfree 脚本，会使 G4 不通过。用户原话“删掉”，已从 GT 删除这一行 `<script>`；删后 10 个视口截图与删前逐像素相同，页面不再有外部请求。新的完整差异见 [review_20261222/source_to_gt.diff](review_20261222/source_to_gt.diff)。
- 第一步 [input_full.json](input_full.json)：宽屏、窄屏两种版式都写了（窄屏是作品“Responsive banners”的一部分），窄屏一节按用户原话“留着”保留。
- 第二步规则草稿 [rules_drafts/manual_v1/](rules_drafts/manual_v1/review.md)（2026-12-22）：9 条 Requirement、98 条 Evidence（按“取值不同要拆开”复查后由 83 条拆到 98 条），由 `build_rules.py` 生成，`check_rules.py` 通过；合并与未合并的条件、模块上限建议见 review.md。
- 第三步（2026-12-22，用户原话“可以开始第三步”）：最终 [input.json](input.json)（功能 8 段、动效 1 段），删句与改写对照见 [input_condense.md](input_condense.md)；规则 98 条未改，第四步再把来源改到最终 input。
- 第四步（2026-12-22）：一致性检查见 [consistency_review.md](rules_drafts/manual_v1/consistency_review.md)，用户“可以”后已改 input 三处、input_full 4.8.3、规则 16 条判定文字和全部来源；GT 未改。等用户冻结。

## 冻结与评测（2026-12-22，duet）

- 用户 09:11Z 原话“可以，请你继续进行完整的自动化评测流程”，规则 manual_v1（98 条）在生成之前冻结。
- R02 评测见 [评测报告](../../evaluations/R02_20261117_static-v3/cases/case-252-T1/评测报告.md)：二次复核后 kimi-k3 8.75、qwen3.8-max 2.8、deepseek-v4-pro-0813 0.8，GT 10.0；生成 0.39 元，Judge 3.83 元。用户 09:50Z“确认”，得分定下。
