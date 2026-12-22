# 案例总览

由 `data_intake/tools/registry.py render-index` 生成，**不要手写**。状态来源是 [registry.csv](registry.csv)。

阶段分布：frozen 4，generated 6，evaluated 3，reported 14

| 案例 | 档位 | 来源 | 特色 | 阶段 | 处理者 | 更新 | 用户审核 | 备注 |
|---|---|---|---|---|---|---|---|---|
| [case-236-T1](case-236-T1/) | T1 | [ricardoolivaalonso__QWJxYXE](https://codepen.io/ricardoolivaalonso/pen/QWJxYXE) | Switch机身、按键凹凸 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 原话：定下并推 main。得分 deepseek 7.5、kimi 5.45、qwen 2.9（qwen 12-22 重新生成）；GT 左肩键用户改判通过；release_ready_01 未写 |
| [case-237-T3](case-237-T3/) | T3 | [dustindwayne__bGyYoar](https://codepen.io/dustindwayne/pen/bGyYoar) | 唱片机、正面浮雕 | reported | duet | 2026-12-08 | pending | 2026-12-08 GT 自测 39 条全过（release_candidate_02）；10 处复核改判用户 14:44 UTC 确认，得分 kimi 5.75、qwen 7.75、deepseek 6.0；评测报告已写 |
| [case-238-T1](case-238-T1/) | T1 | [MadeByArne__bGWwRoX](https://codepen.io/MadeByArne/pen/bGWwRoX) | 磁带窗口、带芯叠层 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-239-T2](case-239-T2/) | T2 | [RaduBratan__MWyKrRZ](https://codepen.io/RaduBratan/pen/MWyKrRZ) | 立体磁带、卷轴与投影 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-240-T1](case-240-T1/) | T1 | [shunyadezain__QWyVwep](https://codepen.io/shunyadezain/pen/QWyVwep) | 合成器面板、旋钮浮雕 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-241-T1](case-241-T1/) | T1 | [meylon__qByaYVp](https://codepen.io/meylon/pen/qByaYVp) | 圆环凹面、错落连线 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-242-T1](case-242-T1/) | T1 | [zenete__BaMbmqW](https://codepen.io/zenete/pen/BaMbmqW) | 房间吊顶、扇叶遮叠 | reported | duet | 2026-12-22 | pending | 2026-12-22 评测报告.md 已写，分数待用户确认 |
| [case-243-T1](case-243-T1/) | T1 | [alvaromontoro__zxvqodP](https://codepen.io/alvaromontoro/pen/zxvqodP) | 四工位办公室、隔板交错 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 09:33Z 回复“定下”：第二遍复核定稿（看不见不扣、确认缺失才连带、同一事实扣一次），kimi 0、qwen 0、deepseek 0.5；报告 evaluations/R02_20261117_static-v3/cases/case-243-T1/评测报告.md |
| [case-244-T1](case-244-T1/) | T1 | [kevinleclair1__XJgQrr](https://codepen.io/kevinleclair1/pen/XJgQrr) | 交织五环、前后交替 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 原话：确认；09:22Z 要求复核判松判紧，09:30Z 原话：按方案改。得分 qwen 7.4、kimi 5.1、deepseek 2.3；GT 门禁 G4 照现状记录（用户原话：照现状记录： 和 case-237 一样，不写 release_ready_01。），release_ready_01 未写 |
| [case-245-T1](case-245-T1/) | T1 | [HunorMarton__BazeOpE](https://codepen.io/HunorMarton/pen/BazeOpE) | 埃舍尔方块、桥面穿插 | generated | duet | 2026-12-22 | pending | 三模型关推理生成，均 COMPLETE（generation/case-245_3models_non_thinking_20261222_01，0.799 元） |
| [case-246-T1](case-246-T1/) | T1 | [ehckk__WNzGYKy](https://codepen.io/ehckk/pen/WNzGYKy) | 彩虹书架、书脊深度 | reported | duet | 2026-12-22 | pending | 用户 09:29Z：用建议分（13 处改判确认）；最终 kimi 5.75、qwen 0.75、deepseek 1.0 |
| [case-247-T3](case-247-T3/) | T3 | [jh3y__XWdQBRx](https://codepen.io/jh3y/pen/XWdQBRx) | 立体工作室、室内遮挡 | generated | duet | 2026-12-22 | pending | 三模型关推理生成均 COMPLETE（共 1.67 元，每份都在 2 元生成额度内）；评测准备完成（6 条程序判定，GT 与 8 种合成变体单测通过；GT 本地采证），release_candidate_01 |
| [case-248-T1](case-248-T1/) | T1 | [lynnandtonic__PoZpjOr](https://codepen.io/lynnandtonic/pen/PoZpjOr) | 折痕海报、纸面光影 | reported | duet | 2026-12-22 | pending | 用户 09:40Z 确认二次复核：最终 kimi 8.95、qwen 6.9、deepseek 3.8（kimi 替代文字直引号按规则保留 FAIL） |
| [case-250-T1](case-250-T1/) | T1 | [thebabydino__NLWdwz](https://codepen.io/thebabydino/pen/NLWdwz) | 圆片信息图、编号叠盖 | evaluated | duet | 2026-12-22 | pending | 复核后 kimi 6.95、qwen 6.95、deepseek 3.15，待用户确认；Judge 已结算 4.83 元，另 4 次接口 400 计费未知 |
| [case-251-T1](case-251-T1/) | T1 | [thebabydino__eQvWLB](https://codepen.io/thebabydino/pen/eQvWLB) | 彩色折纸条、交替折角 | reported | duet | 2026-12-22 | pending | 用户 09:56Z 原话：确认（第二遍复核定分 kimi 7.2、qwen 6.55、deepseek 5.5） |
| [case-252-T1](case-252-T1/) | T1 | [thebabydino__pBmMaJ](https://codepen.io/thebabydino/pen/pBmMaJ) | 斜切编号条、圆标压层 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 09:50Z 原话：确认。二次复核后得分 kimi 8.75、qwen 2.8、deepseek 0.8（GT 10.0）；GT 自测 Judge 在 1 元内判 23 条、其余由 Claude 判，release_ready_01 未写 |
| [case-253-T2](case-253-T2/) | T2 | [ykadosh__bGKgxbe](https://codepen.io/ykadosh/pen/bGKgxbe) | 机械键盘、错排立体键帽 | reported | duet | 2026-12-22 | pending | 最终 kimi 4.0、qwen 3.25、deepseek 0（51 处复核改判由用户 09:50Z 确认） |
| [case-246-T1](case-246-T1/) | T1 | [ehckk__WNzGYKy](https://codepen.io/ehckk/pen/WNzGYKy) | 彩虹书架、书脊深度 | frozen | duet | 2026-12-22 | pending | 用户 08:56Z：可以，请你继续进行完整的自动化评测流程，注意：1. GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。被测模型评测还是用API，每份输出额度3元 2. 注意之前探讨过的提示词冗余问题 / 规则 manual_v1 按原话冻结（78 条），在生成之前 |
| [case-247-T3](case-247-T3/) | T3 | [jh3y__XWdQBRx](https://codepen.io/jh3y/pen/XWdQBRx) | 立体工作室、室内遮挡 | generated | duet | 2026-12-22 | pending | 三模型关推理生成均 COMPLETE（共 1.67 元，每份都在 2 元生成额度内）；评测准备完成（6 条程序判定，GT 与 8 种合成变体单测通过；GT 本地采证），release_candidate_01 |
| [case-248-T1](case-248-T1/) | T1 | [lynnandtonic__PoZpjOr](https://codepen.io/lynnandtonic/pen/PoZpjOr) | 折痕海报、纸面光影 | evaluated | duet | 2026-12-22 | pending | GT 自测（接口 0.28 元 + Claude 判 41 条）全过；三份输出 Judge 接口 kimi 1.14、qwen 1.05、deepseek 0.90 元；复核后 kimi 9.35、qwen 9.0、deepseek 4.8，改判待用户确认 |
| [case-248-T1](case-248-T1/) | T1 | [lynnandtonic__PoZpjOr](https://codepen.io/lynnandtonic/pen/PoZpjOr) | 折痕海报、纸面光影 | generated | duet | 2026-12-22 | pending | 三模型关推理生成均 COMPLETE（0.61 元）；评测准备完成（10 条程序判定，单测通过），release_candidate_01 |
| [case-249-T3](case-249-T3/) | T3 | [ricardoolivaalonso__RwBZMGB](https://codepen.io/ricardoolivaalonso/pen/RwBZMGB) | 开盖随身听、内腔层次 | evaluated | duet | 2026-12-22 | pending | Judge 接口评测与 Claude 复核完成：kimi 4.7、qwen 0.5、deepseek 0（待用户确认）；生成 1.138 元，Judge GT 0.49、kimi 2.108、qwen 2.093、deepseek 1.684 元 |
| [case-250-T1](case-250-T1/) | T1 | [thebabydino__NLWdwz](https://codepen.io/thebabydino/pen/NLWdwz) | 圆片信息图、编号叠盖 | frozen | duet | 2026-12-22 | pending | 用户 09:13Z：可以，请你继续进行完整的自动化评测流程（GT 自测最多 1 元，剩余由 Claude 判；每份输出 Judge 3 元；注意提示词冗余） / 规则 manual_v1 按原话冻结（122 条），在生成之前 |
| [case-251-T1](case-251-T1/) | T1 | [thebabydino__eQvWLB](https://codepen.io/thebabydino/pen/eQvWLB) | 彩色折纸条、交替折角 | frozen | duet | 2026-12-22 | pending | 用户 09:14Z 原话：可以，请你继续进行完整的自动化评测流程……（GT 自测≤1 元，三份输出 Judge API 各≤3 元）；规则 manual_v1 120 条冻结于生成之前 |
| [case-252-T1](case-252-T1/) | T1 | [thebabydino__pBmMaJ](https://codepen.io/thebabydino/pen/pBmMaJ) | 斜切编号条、圆标压层 | frozen | duet | 2026-12-22 | pending | 用户 09:11Z：可以，请你继续进行完整的自动化评测流程（GT 自测≤1 元、每份输出≤3 元）；规则 manual_v1（98 条）按原话冻结，在生成之前 |
| [case-253-T2](case-253-T2/) | T2 | [ykadosh__bGKgxbe](https://codepen.io/ykadosh/pen/bGKgxbe) | 机械键盘、错排立体键帽 | generated | duet | 2026-12-22 | pending | 三模型关推理生成，均 COMPLETE，1.090 元；GT 自测 Judge 0.50 元（32 条）+ 程序 8 条 + Claude 判 40 条，全部通过 |
| [case-254-T1](case-254-T1/) | T1 | [agathaco__JaGQPr](https://codepen.io/agathaco/pen/JaGQPr) | 夜景灯塔、光束与远山 | generated | duet | 2026-12-22 | pending | 三模型关推理生成均 COMPLETE（kimi 0.645、qwen 0.219、deepseek 0.132 元，共 0.997 元） |
