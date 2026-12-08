# 案例总览

由 `data_intake/tools/registry.py render-index` 生成，**不要手写**。状态来源是 [registry.csv](registry.csv)。

阶段分布：input_draft 26，ready_for_review 1

| 案例 | 档位 | 来源 | 特色 | 阶段 | 处理者 | 更新 | 用户审核 | 备注 |
|---|---|---|---|---|---|---|---|---|
| [case-228-T3](case-228-T3/) | T3 | [RaduBratan__mdPrWmo](https://codepen.io/RaduBratan/pen/mdPrWmo) | iPod Nano、凹屏与滚轮 | input_draft | duet | 2026-11-24 | pending | GT 仅静态自检，渲染自检待本地运行 review_20261124/gt_check.py；input 外观按源码推断，待核对（见 input_problem.md）；档位复核仍为 T3 |
| [case-229-T1](case-229-T1/) | T1 | [fossheim__VweaNYW](https://codepen.io/fossheim/pen/VweaNYW) | 卡西欧键盘、黑白键叠压 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；云端无浏览器，外观由 CSS 推算，截图待本地运行 gt_selfcheck.py |
| [case-230-T1](case-230-T1/) | T1 | [glennphilp__DBLzOW](https://codepen.io/glennphilp/pen/DBLzOW) | 剪纸叠字、倾斜阴影 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；外观由 CSS 推算，截图待本地运行 shot_gt.py |
| [case-231-T3](case-231-T3/) | T3 | [ricardoolivaalonso__ExPpgqG](https://codepen.io/ricardoolivaalonso/pen/ExPpgqG) | 立体收音机、磁带仓与凹槽 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；云端无浏览器，外观由 CSS 推算，待本地运行 review_20261124/gt_check.py 核对（见 input_problem.md） |
| [case-232-T2](case-232-T2/) | T2 | [Ak-407__MYgKoME](https://codepen.io/Ak-407/pen/MYgKoME) | 折叠卡片、页面折角 | input_draft | duet | 2026-11-24 | pending | input 已由 GT 写出，等用户审核；外观由 CSS 推算待本地渲染核对 |
| [case-233-T3](case-233-T3/) | T3 | [bofengbu__JjvYZoJ](https://codepen.io/bofengbu/pen/JjvYZoJ) | 分层蛋糕、夹心切面 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；已用云端浏览器渲染核对并按截图修正 input（盘子为多边形、只见一个切面、面板外观等），见 input_problem.md；说明面板留不留待定（删则改 T1） |
| [case-234-T1](case-234-T1/) | T1 | [fossheim__xxboBzO](https://codepen.io/fossheim/pen/xxboBzO) | 拍立得、凹面取景器 | input_draft | duet | 2026-11-24 | pending | input 已由 GT 写出并经云端渲染核对（改四处外观描述），等用户审核；/script.js 已核实不存在，T1 成立 |
| [case-235-T1](case-235-T1/) | T1 | [ricardoolivaalonso__NWJeBPE](https://codepen.io/ricardoolivaalonso/pen/NWJeBPE) | 立体办公室、家具分层 | input_draft | duet | 2026-11-24 | pending | input 已由 GT 写出，等用户审核；外观依据目标图与模型投影，待本地渲染核对；交互全删（T1）、屏幕黑底、竖屏裁切待用户确认 |
| [case-236-T1](case-236-T1/) | T1 | [ricardoolivaalonso__QWJxYXE](https://codepen.io/ricardoolivaalonso/pen/QWJxYXE) | Switch机身、按键凹凸 | ready_for_review | duet | 2026-12-08 | pending | 规则草稿 rules_drafts/manual_v1 待用户审核（9 条 Requirement、37 条条件，check_rules PASS；已按用户 2026-12-08 答复改屏幕窄边、删常识条件）；input 为用户 2026-12-08 改写版（1963a6f，blob cc2b7eb）；用户通过 GT 与 input：能不能按你“用我改过的input代替你生成的”这句话，把 236 设成 input_approved，再设成 ready_for_review，然后推到 main；你确认用的是我最新改的那份input.json即可 |
| [case-237-T3](case-237-T3/) | T3 | [dustindwayne__bGyYoar](https://codepen.io/dustindwayne/pen/bGyYoar) | 唱片机、正面浮雕 | input_draft | duet | 2026-12-08 | pending | input v2 用 input-creator 改写，原 input 归档 versions/v1，等用户审核 |
| [case-238-T1](case-238-T1/) | T1 | [MadeByArne__bGWwRoX](https://codepen.io/MadeByArne/pen/bGWwRoX) | 磁带窗口、带芯叠层 | input_draft | duet | 2026-12-08 | pending | input v2 用 input-creator 改写，原 input 归档 versions/v1，等用户审核 |
| [case-239-T2](case-239-T2/) | T2 | [RaduBratan__MWyKrRZ](https://codepen.io/RaduBratan/pen/MWyKrRZ) | 立体磁带、卷轴与投影 | input_draft | duet | 2026-12-08 | pending | input v2 用 input-creator 改写，原 input 归档 versions/v1，等用户审核 |
| [case-240-T1](case-240-T1/) | T1 | [shunyadezain__QWyVwep](https://codepen.io/shunyadezain/pen/QWyVwep) | 合成器面板、旋钮浮雕 | input_draft | duet | 2026-12-08 | pending | input v2 用 input-creator 改写，原 input 归档 versions/v1，等用户审核 |
| [case-241-T1](case-241-T1/) | T1 | [meylon__qByaYVp](https://codepen.io/meylon/pen/qByaYVp) | 圆环凹面、错落连线 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；已经 raw.githack 渲染核对；待定：992px 以下横排是否写入、像素尺寸（见 input_problem.md） |
| [case-242-T1](case-242-T1/) | T1 | [zenete__BaMbmqW](https://codepen.io/zenete/pen/BaMbmqW) | 房间吊顶、扇叶遮叠 | input_draft | duet | 2026-11-24 | pending | 等用户审核；云端渲染有大块白色缺口，待本地 GPU 复核（见 input_problem.md 第 1 节）；档位已由 T2 改为 T1 |
| [case-243-T1](case-243-T1/) | T1 | [alvaromontoro__zxvqodP](https://codepen.io/alvaromontoro/pen/zxvqodP) | 四工位办公室、隔板交错 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；已经 raw.githack 渲染核对，与来源默认画面一致；待定：删复选框改 T1、画面静止一句、小细节（见 input_problem.md） |
| [case-244-T1](case-244-T1/) | T1 | [kevinleclair1__XJgQrr](https://codepen.io/kevinleclair1/pen/XJgQrr) | 交织五环、前后交替 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；外观已按 raw.githack 截图核对；难度偏低，是否保留待定 |
| [case-245-T1](case-245-T1/) | T1 | [HunorMarton__BazeOpE](https://codepen.io/HunorMarton/pen/BazeOpE) | 埃舍尔方块、桥面穿插 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；外观已按截图核对；花样只能写到类别层，是否可评测待定；删 YouTube 徽标待确认 |
| [case-246-T1](case-246-T1/) | T1 | [ehckk__WNzGYKy](https://codepen.io/ehckk/pen/WNzGYKy) | 彩虹书架、书脊深度 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；外观已按截图核对；地板穿过最下层是来源瑕疵，GT 未改待定 |
| [case-247-T3](case-247-T3/) | T3 | [jh3y__XWdQBRx](https://codepen.io/jh3y/pen/XWdQBRx) | 立体工作室、室内遮挡 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；外观已按截图核对；删显示器内嵌外站网页、椅子旋转、音乐待确认 |
| [case-248-T1](case-248-T1/) | T1 | [lynnandtonic__PoZpjOr](https://codepen.io/lynnandtonic/pen/PoZpjOr) | 折痕海报、纸面光影 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；云端浏览器 1280/500 渲染核对通过，图片与重置样式表均加载；档位复核仍为 T1 |
| [case-249-T3](case-249-T3/) | T3 | [ricardoolivaalonso__RwBZMGB](https://codepen.io/ricardoolivaalonso/pen/RwBZMGB) | 开盖随身听、内腔层次 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；云端渲染核对通过（默认态、播放态）；音频播放未核实；播放态结束方式待用户定；档位复核仍为 T3 |
| [case-250-T1](case-250-T1/) | T1 | [thebabydino__NLWdwz](https://codepen.io/thebabydino/pen/NLWdwz) | 圆片信息图、编号叠盖 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；1280/600/500/450 渲染核对通过；来源中等宽度文字被切待用户定；档位复核仍为 T1 |
| [case-251-T1](case-251-T1/) | T1 | [thebabydino__eQvWLB](https://codepen.io/thebabydino/pen/eQvWLB) | 彩色折纸条、交替折角 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；1280/600/500 渲染核对通过，KoHo 与背景图均加载；档位复核仍为 T1 |
| [case-252-T1](case-252-T1/) | T1 | [thebabydino__pBmMaJ](https://codepen.io/thebabydino/pen/pBmMaJ) | 斜切编号条、圆标压层 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；云端浏览器 1280/500 渲染核对通过；档位复核仍为 T1；窄屏版式是否写入 input 待定 |
| [case-253-T2](case-253-T2/) | T2 | [ykadosh__bGKgxbe](https://codepen.io/ykadosh/pen/bGKgxbe) | 机械键盘、错排立体键帽 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；云端浏览器渲染核对通过（按住状态用预览页核对）；档位复核仍为 T2（键盘按键只改键帽自身），待用户确认；音效未写入 input |
| [case-254-T1](case-254-T1/) | T1 | [agathaco__JaGQPr](https://codepen.io/agathaco/pen/JaGQPr) | 夜景灯塔、光束与远山 | input_draft | duet | 2026-11-24 | pending | 等用户审核 GT 与 input；档位由 T2 改为 T1（GT 去掉全部动画，定格来源第 40 秒）；云端浏览器 1280/500 渲染核对通过；作品价值主要在动画，是否仍收录待用户定 |
