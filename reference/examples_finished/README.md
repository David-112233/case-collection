# 完成态样板

主仓库案例的逐字节副本，用来看成品长什么样。

| 样板 | 用途 |
|---|---|
| `case-231-T3` | **首选范例**：按 [case-construction](../skills/case-construction/SKILL.md) 做的完整一例，含 `input_full.json`、`input_condense.md`（删句对照表）、最终 `input.json`、GT、规则与生成脚本 |
| `case-227-T1` | 规则格式的最小样板（7 个 Requirement，30 条），附 GT 自查脚本 |
| `case-232-T2` | 规则格式：模块计分、并列条件合并、交互条件并入模块 |
| `case-217-T1` | 规则格式：空间、朝向、遮挡关系怎么写成可判定条件 |

注意：

- **写 input 只看 case-231。** 227、232、217 是旧流程做的，字段分工已作废（外观写在 `layout_constraints`），只看它们的规则格式。
- case-231 的模块分值、删除音频等是单案决定，不要照搬。
- 这是别人的案例，只看写法，不照抄内容。
- 规则自检：`python scripts/case_tools/check_rules.py reference/examples_finished/case-NNN-TX --rules rules_drafts/manual_vN/eval_rules.json`。
- `review.md` 里有些链接指向这里没带的文件，属正常。
