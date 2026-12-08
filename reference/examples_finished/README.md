# 完成态样板：GT → input → 规则

五个主仓库案例的**真实完成件**，逐字节复制，看“一个加工完成的案例”长什么样，尤其是 `eval_rules.json` 怎么写。规则都是现行格式 `semantic-eval-rules/3.0`，都能通过 `python scripts/case_tools/check_rules.py reference/examples_finished/case-NNN-TX --rules rules_drafts/manual_vN/eval_rules.json`。2026-12-07 已按主仓库最新版刷新（并列条件已合并，含 `score_modules` 模块封底计分）。

每个样板有三样：`ground_truth.html`（第一步）、`input.json`（由 GT 写出）、`rules_drafts/manual_vN/` 的 `eval_rules.json` 与 `review.md`（用户通过 input 之后才写）。

| 样板 | 类型 | 规则规模 | 适合学什么 |
|---|---|---|---|
| `case-227-T1` | 静态卡片页 | 7 个 Requirement，30 条 | **最小的完整样板**，先看；另附 `gt_selfcheck.py` |
| `case-232-T2` | 完整网页加悬停翻折 | 8 个，46 条 | 最新写法：模块计分、25 条“三卡共有”条件合并、交互条件并入模块 |
| `case-222-T2` | 多画布大页面加悬停、聚焦 | 19 个，137 条 | 并列条件合并后的大页面；另附 GT 自查脚本与结果 |
| `case-221-T1` | 完整网页（统计看板） | 12 个，79 条 | 完整页面怎么拆；含常识条目（`source: common_sense`，理由写在 `common_sense_reason`） |
| `case-217-T1` | 静态空间关系（等距塔楼） | 13 个，56 条 | 空间、朝向、遮挡关系怎么写成可判定条件；`review.md` 记着用户的确认决定 |

## 使用时注意

- **这是别人的案例，只看写法，不要照抄内容。** 条件的数量和粒度取决于你自己的 input：一个可独立失败的事实写一条，不为增加扣分拆细，也不把能独立失败的事实合并。
- **来源引文必须出现在 input 里**（可用 …… 省略中间，各段按顺序出现）；常识条目不引 input，但必须写理由，且不得引入新的业务内容或具体样式数值。
- 条件的判定方式分两种：能从样式、几何、DOM 直接读出的由程序判，定性的交给 Judge。看样板里 `kind`、`decider` 怎么标。
- `review.md` 里指向 `build_rules.py` 的链接是断的：那是各案例专用的辅助脚本，这里没带。
- 主仓库里更早的案例用过其他规则格式，**不要参照**。
- 这些样板的 GT 和 input 是它们当时的版本；**新案例的 GT 要做成准静态（无动画、只留简单交互），规则只依据 input，不依据 GT**。
