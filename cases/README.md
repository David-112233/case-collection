# cases/ · 正式案例区

已被用户选中的案例在这里加工。**目录名、编号、文件格式与主仓库 `cases/` 完全一致**，加工完成后整个目录原样拷回主仓库。

- 编号从 `case-228` 起连续；编号只在入库时分配，不预留、不跳号。主仓库现有 `case-001`–`227` 的去重信息在 [reference/dedupe_index.csv](../reference/dedupe_index.csv)。
- 总览看 [INDEX.md](INDEX.md)（由台账生成，不要手写）；状态来源是 [registry.csv](registry.csv)。
- 谁写什么见 [AGENTS.md](../AGENTS.md) 第 3、4 节：dot 入库并建目录，duet 加工内容，`user_review` 只有用户能改。

## 加工顺序

按 [case-construction](../reference/skills/case-construction/SKILL.md) 执行（DEC-054）：**定稿 GT → `input_full.json` → 规则 → 精简改写的 `input.json` → 三方一致性检查 → 冻结。每一步做完就停下，用户通过后再做下一步。** 详细要求见 [AGENTS.md](../AGENTS.md) 第 4 节。

## 一个案例目录里有什么

| 文件 | 谁产生、何时 | 说明 |
|---|---|---|
| `README.md` | 入库时 dot，之后 duet 补 | 来源链接、状态、各文件用途、GT 相对来源的改动点 |
| `classification.json` `metadata.json` | 入库时 dot | 档位（暂定）、来源、哈希、批次 |
| `original_srcdoc.html` `source.html` `source_original.html` | 入库时 dot | 来源原文与副本，不改、不删 |
| `ground_truth.html` `review_<YYYYMMDD>/` | 准备步 | 准静态 GT 与自检记录 |
| `input_full.json` | 第一步 | 依据 GT 写的完整版 input |
| `rules_drafts/manual_v1/eval_rules.json`、`review.md` | 第二步 | 规则，依据完整版；可附生成脚本 |
| `input.json`、`input_condense.md` | 第三步 | 精简改写的最终版与删句对照表；覆盖旧 input 前先备份到 `versions/` |

## 阶段与审核关卡

`admitted` → `gt_ready` → `full_draft` → `rules_draft` → `input_draft` → `consistency_review` → `frozen` → `generated` → `evaluated` → `reported` → `synced`。

- 阶段名表示“这一步已做完”。离开 `gt_ready`、`full_draft`、`rules_draft`、`input_draft` 要带用户原话：`registry.py set-stage case-NNN-TX <下一阶段> --by-user "<原话>"`。
- 一次只能前进一步；回退要用 `--note` 写原因。
- `frozen`、`synced` 由用户或 Claude 在本地设置（加 `--local`）。
- 目录名里的档位是暂定的，GT 定稿后复核，用 `registry.py retier case-NNN-TX T1 --apply`（只在第二步之前）。

评测的文件布局见 [评测文件布局手册](../reference/docs/EVALUATION_FILE_MAP.md)。
