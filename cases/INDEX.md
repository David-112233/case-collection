# 案例总览

由 `data_intake/tools/registry.py render-index` 生成，**不要手写**。状态来源是 [registry.csv](registry.csv)。

阶段分布：input_draft 3，consistency_review 8，frozen 3，generated 3，reported 7

| 案例 | 档位 | 来源 | 特色 | 阶段 | 处理者 | 更新 | 用户审核 | 备注 |
|---|---|---|---|---|---|---|---|---|
| [case-236-T1](case-236-T1/) | T1 | [ricardoolivaalonso__QWJxYXE](https://codepen.io/ricardoolivaalonso/pen/QWJxYXE) | Switch机身、按键凹凸 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 原话：定下并推 main。得分 deepseek 7.5、kimi 5.45、qwen 2.9（qwen 12-22 重新生成）；GT 左肩键用户改判通过；release_ready_01 未写 |
| [case-237-T3](case-237-T3/) | T3 | [dustindwayne__bGyYoar](https://codepen.io/dustindwayne/pen/bGyYoar) | 唱片机、正面浮雕 | reported | duet | 2026-12-08 | pending | 2026-12-08 GT 自测 39 条全过（release_candidate_02）；10 处复核改判用户 14:44 UTC 确认，得分 kimi 5.75、qwen 7.75、deepseek 6.0；评测报告已写 |
| [case-238-T1](case-238-T1/) | T1 | [MadeByArne__bGWwRoX](https://codepen.io/MadeByArne/pen/bGWwRoX) | 磁带窗口、带芯叠层 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-239-T2](case-239-T2/) | T2 | [RaduBratan__MWyKrRZ](https://codepen.io/RaduBratan/pen/MWyKrRZ) | 立体磁带、卷轴与投影 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-240-T1](case-240-T1/) | T1 | [shunyadezain__QWyVwep](https://codepen.io/shunyadezain/pen/QWyVwep) | 合成器面板、旋钮浮雕 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-241-T1](case-241-T1/) | T1 | [meylon__qByaYVp](https://codepen.io/meylon/pen/qByaYVp) | 圆环凹面、错落连线 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-242-T1](case-242-T1/) | T1 | [zenete__BaMbmqW](https://codepen.io/zenete/pen/BaMbmqW) | 房间吊顶、扇叶遮叠 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-243-T1](case-243-T1/) | T1 | [alvaromontoro__zxvqodP](https://codepen.io/alvaromontoro/pen/zxvqodP) | 四工位办公室、隔板交错 | generated | duet | 2026-12-22 | pending | 三模型生成完成（generation/case-243_3models_non_thinking_20261222_01，关推理，均 COMPLETE、finish=stop，1.334 元） |
| [case-244-T1](case-244-T1/) | T1 | [kevinleclair1__XJgQrr](https://codepen.io/kevinleclair1/pen/XJgQrr) | 交织五环、前后交替 | generated | duet | 2026-12-22 | pending | 2026-12-22 三模型生成完成（关推理，0.34 元）；GT 与三份输出 Judge 接口评测（1.17 元），复核改判与模块计分：qwen 8.0、kimi 6.45、deepseek 2.65，待用户确认；GT 门禁 G4 不过（嵌套 html 骨架），release_ready_01 未写 |
| [case-245-T1](case-245-T1/) | T1 | [HunorMarton__BazeOpE](https://codepen.io/HunorMarton/pen/BazeOpE) | 埃舍尔方块、桥面穿插 | generated | duet | 2026-12-22 | pending | 三模型关推理生成，均 COMPLETE（generation/case-245_3models_non_thinking_20261222_01，0.799 元） |
| [case-246-T1](case-246-T1/) | T1 | [ehckk__WNzGYKy](https://codepen.io/ehckk/pen/WNzGYKy) | 彩虹书架、书脊深度 | frozen | duet | 2026-12-22 | pending | 用户 08:56Z：可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题 / 规则 manual_v1 按原话冻结（78 条），在生成之前 |
| [case-247-T3](case-247-T3/) | T3 | [jh3y__XWdQBRx](https://codepen.io/jh3y/pen/XWdQBRx) | 立体工作室、室内遮挡 | consistency_review | duet | 2026-12-22 | pending | 第四步：三方一致性检查，已列出不一致与修改方案，待用户确认后再改 / 用户通过 input_draft：开始第四步 |
| [case-248-T1](case-248-T1/) | T1 | [lynnandtonic__PoZpjOr](https://codepen.io/lynnandtonic/pen/PoZpjOr) | 折痕海报、纸面光影 | frozen | duet | 2026-12-22 | pending | 用户 08:49Z：好，开始进行完整的自动化评测流程……（GT 自测≤1 元、每份输出≤3 元）；规则 manual_v1（62 条）冻结于生成之前 |
| [case-249-T3](case-249-T3/) | T3 | [ricardoolivaalonso__RwBZMGB](https://codepen.io/ricardoolivaalonso/pen/RwBZMGB) | 开盖随身听、内腔层次 | frozen | duet | 2026-12-22 | pending | 用户 09:07Z：可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题 |
| [case-250-T1](case-250-T1/) | T1 | [thebabydino__NLWdwz](https://codepen.io/thebabydino/pen/NLWdwz) | 圆片信息图、编号叠盖 | consistency_review | duet | 2026-12-22 | pending | 第四步：按用户同意的方案修改（投影去掉倾斜、宽度改为比横幅窄，4 条规则放宽，来源改到最终 input） / 用户通过 input_draft：可以，按照这个方案改 |
| [case-251-T1](case-251-T1/) | T1 | [thebabydino__eQvWLB](https://codepen.io/thebabydino/pen/eQvWLB) | 彩色折纸条、交替折角 | consistency_review | duet | 2026-12-22 | pending | 第四步：一致性检查清单已列（细微渐变 2 处、取值不同拆开 9 处、放宽 2 条、来源改到最终 input），等用户确认修改方案 / 用户通过 input_draft：维持现在的写法，第四步按推断保留这条规则 |
| [case-252-T1](case-252-T1/) | T1 | [thebabydino__pBmMaJ](https://codepen.io/thebabydino/pen/pBmMaJ) | 斜切编号条、圆标压层 | consistency_review | duet | 2026-12-22 | pending | 第四步检查清单：标签亮度 input 与 GT 不符 1 处、窄屏描边与折行 2 处、规则界限去掉 15 条、来源改到最终 input；等用户确认 / 用户通过 input_draft：可以，进入第四步，做一致性检查，检查GT，input，eval_rules三方有没有不匹配的地方。如果有，就列出并提出修改方案，我确认后再进行修改 |
| [case-253-T2](case-253-T2/) | T2 | [ykadosh__bGKgxbe](https://codepen.io/ykadosh/pen/bGKgxbe) | 机械键盘、错排立体键帽 | consistency_review | duet | 2026-12-22 | pending | 第四步：用户“可以”，已按方案修改（字头方向、数字区采证、7 处界限、来源改到最终 input）；待用户冻结 / 用户通过 input_draft：可以，进入第四步，做一致性检查 |
| [case-249-T3](case-249-T3/) | T3 | [ricardoolivaalonso__RwBZMGB](https://codepen.io/ricardoolivaalonso/pen/RwBZMGB) | 开盖随身听、内腔层次 | consistency_review | duet | 2026-12-22 | pending | 第四步已按用户“按照你的建议和方案改”修改：input 改 5 处，规则放宽 3 条、同步 4 条，来源改到最终 input；待用户冻结 / 用户通过 input_draft：不用补，继续进行第四步。做一致性检查，检查GT，input，eval_rules三方有没有不匹配的地方。如果有，就列出并提出修改方案，我确认后再进行修改 |
| [case-250-T1](case-250-T1/) | T1 | [thebabydino__NLWdwz](https://codepen.io/thebabydino/pen/NLWdwz) | 圆片信息图、编号叠盖 | input_draft | duet | 2026-12-22 | pending | 第三步：最终 input.json（功能 12 段、交互 1 段）与 input_condense.md，规则 123 条未改，待用户审核 / 用户通过 rules_draft：可以（09:01）；做第三步。 |
| [case-251-T1](case-251-T1/) | T1 | [thebabydino__eQvWLB](https://codepen.io/thebabydino/pen/eQvWLB) | 彩色折纸条、交替折角 | consistency_review | duet | 2026-12-22 | pending | 第四步：用户“可以，按照这个方案改”，已改（删细微渐变 2 处、取值不同拆开 9 处、放宽 3 条、来源改到最终 input），120 条；GT 未改；等用户冻结 / 用户通过 input_draft：维持现在的写法，第四步按推断保留这条规则 |
| [case-252-T1](case-252-T1/) | T1 | [thebabydino__pBmMaJ](https://codepen.io/thebabydino/pen/pBmMaJ) | 斜切编号条、圆标压层 | input_draft | duet | 2026-12-22 | pending | 第三步：最终 input.json 8 段、input_condense.md 删句对照；规则 98 条未改，模块上限 1/0.5/8.5（用户定） / 用户通过 rules_draft：可以开始第三步 |
| [case-253-T2](case-253-T2/) | T2 | [ykadosh__bGKgxbe](https://codepen.io/ykadosh/pen/bGKgxbe) | 机械键盘、错排立体键帽 | consistency_review | duet | 2026-12-22 | pending | 第四步：一致性检查清单待用户确认 / 用户通过 input_draft：可以，进入第四步，做一致性检查 |
| [case-254-T1](case-254-T1/) | T1 | [agathaco__JaGQPr](https://codepen.io/agathaco/pen/JaGQPr) | 夜景灯塔、光束与远山 | input_draft | duet | 2026-12-22 | pending | 第三步：最终 input.json（15 段）与 input_condense.md；规则 188 条未改，上限为用户定的 4 组 / 用户通过 rules_draft：可以开始第三步 |
