# 案例总览

由 `data_intake/tools/registry.py render-index` 生成，**不要手写**。状态来源是 [registry.csv](registry.csv)。

<<<<<<< Updated upstream
阶段分布：gt_ready 3，full_draft 1，rules_draft 2，input_draft 1，consistency_review 3，frozen 1，generated 1，reported 7
=======
阶段分布：gt_ready 3，full_draft 3，rules_draft 3，consistency_review 1，frozen 1，generated 1，reported 7
>>>>>>> Stashed changes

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
| [case-244-T1](case-244-T1/) | T1 | [kevinleclair1__XJgQrr](https://codepen.io/kevinleclair1/pen/XJgQrr) | 交织五环、前后交替 | frozen | duet | 2026-12-22 | pending | 用户 08:34Z：删掉 然后可以开始完整的自动化评测流程。注意：1. GT自测花费不得超过1元。超过后你来亲自担任Judge。2. 注意我们之前探讨过的提示词冗余问题 / 规则 manual_v1 按原话冻结（27 条），在生成之前 |
<<<<<<< Updated upstream
| [case-245-T1](case-245-T1/) | T1 | [HunorMarton__BazeOpE](https://codepen.io/HunorMarton/pen/BazeOpE) | 埃舍尔方块、桥面穿插 | consistency_review | duet | 2026-12-22 | pending | 第三步补回三处弱推断；第四步一致性检查清单已列给用户，待确认后修改 / 用户通过 input_draft：三处都补 |
| [case-246-T1](case-246-T1/) | T1 | [ehckk__WNzGYKy](https://codepen.io/ehckk/pen/WNzGYKy) | 彩虹书架、书脊深度 | consistency_review | duet | 2026-12-22 | pending | 第四步：一致性检查清单已列，等用户确认修改方案 / 用户通过 input_draft：开始第四步 |
| [case-247-T3](case-247-T3/) | T3 | [jh3y__XWdQBRx](https://codepen.io/jh3y/pen/XWdQBRx) | 立体工作室、室内遮挡 | input_draft | duet | 2026-12-22 | pending | 第三步：最终 input.json（功能 14 段、交互 3 段）与 input_condense.md 已写，规则未改，待用户审核 / 用户通过 rules_draft：开始第三步 |
| [case-248-T1](case-248-T1/) | T1 | [lynnandtonic__PoZpjOr](https://codepen.io/lynnandtonic/pen/PoZpjOr) | 折痕海报、纸面光影 | consistency_review | duet | 2026-12-22 | pending | 第四步：用户“按方案改”，规则已改（来源改到最终 input、去掉 9 处多余界限、3 处从宽），62 条；GT 与 input 未改；等用户冻结 |
| [case-249-T3](case-249-T3/) | T3 | [ricardoolivaalonso__RwBZMGB](https://codepen.io/ricardoolivaalonso/pen/RwBZMGB) | 开盖随身听、内腔层次 | gt_ready | duet | 2026-12-22 | pending | 按案例构建流程：GT 按用户要求删去音频（改为再点一次恢复），input_full 已同步，待用户审核 GT 与第一步 |
| [case-250-T1](case-250-T1/) | T1 | [thebabydino__NLWdwz](https://codepen.io/thebabydino/pen/NLWdwz) | 圆片信息图、编号叠盖 | rules_draft | duet | 2026-12-22 | pending | 第二步规则草稿 manual_v1（12 条 Requirement、104 条 Evidence），模块上限待用户定 / 用户通过 full_draft：可以开始第二步 |
| [case-251-T1](case-251-T1/) | T1 | [thebabydino__eQvWLB](https://codepen.io/thebabydino/pen/eQvWLB) | 彩色折纸条、交替折角 | full_draft | duet | 2026-12-22 | pending | 第二步规则草稿 manual_v1（9 条 Requirement、103 条 Evidence），模块上限待用户定 / 第一步 input_full 用户审核通过（GT 已按“两处都改”修改）；下一步写规则，等用户指示 / 用户通过 gt_ready：通过 |
| [case-252-T1](case-252-T1/) | T1 | [thebabydino__pBmMaJ](https://codepen.io/thebabydino/pen/pBmMaJ) | 斜切编号条、圆标压层 | gt_ready | duet | 2026-12-22 | pending | 按案例构建流程：GT 已核对，按用户原话“删掉”删除外链 prefixfree 脚本（截图逐像素不变），旧流程文件已删，input_full 已写，待用户审核第一步 |
=======
| [case-245-T1](case-245-T1/) | T1 | [HunorMarton__BazeOpE](https://codepen.io/HunorMarton/pen/BazeOpE) | 埃舍尔方块、桥面穿插 | rules_draft | duet | 2026-12-22 | pending | 第二步规则草稿 manual_v1（13 条 Requirement、75 条条件；模块上限待用户定） / 用户通过 full_draft：可以，按照以上建议改GT，然后开始第二步。第二步注意要按能独立失败的事实来划分条件，同时注意并列对象的合并。 |
| [case-246-T1](case-246-T1/) | T1 | [ehckk__WNzGYKy](https://codepen.io/ehckk/pen/WNzGYKy) | 彩虹书架、书脊深度 | rules_draft | duet | 2026-12-22 | pending | 第二步规则草稿 manual_v1（7 条 Requirement、81 条 Evidence；模块上限待用户定） / 用户通过 full_draft：可以，按照以上建议改GT，然后开始第二步。第二步注意要按能独立失败的事实来划分条件，同时注意并列对象的合并。 |
| [case-247-T3](case-247-T3/) | T3 | [jh3y__XWdQBRx](https://codepen.io/jh3y/pen/XWdQBRx) | 立体工作室、室内遮挡 | rules_draft | duet | 2026-12-22 | pending | 第二步规则草稿 manual_v1（28 条 Requirement、242 条条件），模块上限待用户定，待用户审核 / 用户通过 full_draft：可以，开始第二步。 |
| [case-248-T1](case-248-T1/) | T1 | [lynnandtonic__PoZpjOr](https://codepen.io/lynnandtonic/pen/PoZpjOr) | 折痕海报、纸面光影 | consistency_review | duet | 2026-12-22 | pending | 第四步：三方一致性检查清单已列（rules_drafts/manual_v1/consistency_review.md），等用户确认后修改规则；GT 与 input 不改 / 用户通过 input_draft：可以，进入第四步，做一致性检查，检查GT，input，eval_rules三方有没有不匹配的地方。如果有，就列出并提出修改方案，我确认后再进行修改 |
| [case-249-T3](case-249-T3/) | T3 | [ricardoolivaalonso__RwBZMGB](https://codepen.io/ricardoolivaalonso/pen/RwBZMGB) | 开盖随身听、内腔层次 | gt_ready | duet | 2026-12-22 | pending | 按案例构建流程：GT 按用户要求删去音频（改为再点一次恢复），input_full 已同步，待用户审核 GT 与第一步 |
| [case-250-T1](case-250-T1/) | T1 | [thebabydino__NLWdwz](https://codepen.io/thebabydino/pen/NLWdwz) | 圆片信息图、编号叠盖 | gt_ready | duet | 2026-12-22 | pending | 按案例构建流程：GT 已核对并按用户决定修复中等宽度 02、04 文字被切，旧流程文件已删，input_full 已写，待用户审核第一步 |
| [case-251-T1](case-251-T1/) | T1 | [thebabydino__eQvWLB](https://codepen.io/thebabydino/pen/eQvWLB) | 彩色折纸条、交替折角 | full_draft | duet | 2026-12-22 | pending | 第一步 input_full 用户审核通过（GT 已按“两处都改”修改）；下一步写规则，等用户指示 / 用户通过 gt_ready：通过 |
| [case-252-T1](case-252-T1/) | T1 | [thebabydino__pBmMaJ](https://codepen.io/thebabydino/pen/pBmMaJ) | 斜切编号条、圆标压层 | full_draft | duet | 2026-12-22 | pending | GT 已按用户原话“删掉”去掉外链脚本；input_full 窄屏一节按用户原话“留着”保留 / 用户通过 gt_ready：可以进入第二步 |
>>>>>>> Stashed changes
| [case-253-T2](case-253-T2/) | T2 | [ykadosh__bGKgxbe](https://codepen.io/ykadosh/pen/bGKgxbe) | 机械键盘、错排立体键帽 | gt_ready | duet | 2026-12-22 | pending | 按案例构建流程：GT 已核对并按用户意见修改（去掉 React 与音效、内联重置样式、窄屏缩放；前侧面暗影保留），旧流程文件已删，input_full 已写，待用户审核第一步 |
| [case-254-T1](case-254-T1/) | T1 | [agathaco__JaGQPr](https://codepen.io/agathaco/pen/JaGQPr) | 夜景灯塔、光束与远山 | rules_draft | duet | 2026-12-22 | pending | 第二步规则草稿 manual_v1（14 条 Requirement、188 条 Evidence），模块上限待用户定 / 用户通过 full_draft：可以，开始第二步 |
