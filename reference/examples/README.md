# input 写法样例（6 个）

已入库案例的 `input.json` 和与写 input 相关的材料，用来看**题目怎么写**：只写结果、不写实现手段，数量、顺序、位置、文字都写具体，能写出大量可判定的事实。完成态的 GT、input、规则一起看 `reference/examples_finished/`。

## input-creator 的参照案例（完整材料）

[input-creator skill](../skills/input-creator/SKILL.md)（2026-12-07 同步）点名的三个参照案例，每个带 input、GT、来源源码、README 和审核记录，路径与主仓库相同（`case-NNN-TX/…`）：

| 案例 | skill 里的用途 | 重点文件 |
|---|---|---|
| `case-213-T1` | 尺度和字段分工 | `input.json`（当前）、`versions/v1/input.json` 与 `versions/v2/input.json`（旧版，做改写对照）、`input_problem.md` 与 `input_revision_plan_v2.md`（逐句问题与修改方案）、`review_20261115_draft/review.md` 与同目录 `input.json`（源码逐段分析、新 input 逐句取舍） |
| `case-224-T1` | 纯视觉 3D 题 | `input.json`、`ground_truth.html`、`source.html`、`review_20261117_draft/review.md` |
| `case-226-T1` | 本 skill 的经验来源 | `input.json`、`case-226-input.md`、`review_20261117_draft/review.md`（源码审核与逐句取舍） |

只复制了文本文件；截图、探针输出（`probe/`）、各案例的规则草稿和评测材料没有带来。各案例 `README.md` 里指向这些文件的链接是断的，属正常。这三个案例的 `ground_truth.html` 是它们当时的版本，**新案例的 GT 要做成准静态（无动画、只留简单交互）**。

## 其他 input 写法样例（只有 input）

| 案例 | 类型 | 看什么 |
|---|---|---|
| `case-004-T2` | 电商首页 | 多区块大页面的写法，细节密度。早期案例，仿知名站点属于现行标准里不再收的类型，**只看写法** |
| `case-009-T2` | 个人主页长页 | 整页很长、区块多时怎么分段描述 |
| `case-152-T3` | 项目看板 | 悬停、隐藏菜单、焦点保持这类简单交互怎么写成结果 |

字段分工：部件清单进 `functional_requirements`，视角、位置、外观进 `layout_constraints`；`forbidden` 必须非空。
