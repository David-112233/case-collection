# 案例总览

由 `data_intake/tools/registry.py render-index` 生成，**不要手写**。状态来源是 [registry.csv](registry.csv)。

阶段分布：gt_ready 116，input_draft 2，consistency_review 2，reported 19

| 案例 | 档位 | 来源 | 特色 | 阶段 | 处理者 | 更新 | 用户审核 | 备注 |
|---|---|---|---|---|---|---|---|---|
| [case-236-T1](case-236-T1/) | T1 | [ricardoolivaalonso__QWJxYXE](https://codepen.io/ricardoolivaalonso/pen/QWJxYXE) | Switch机身、按键凹凸 | reported | duet | 2026-12-27 | pending | 用户 2026-12-22 原话：定下并推 main。得分 deepseek 7.5、kimi 5.45、qwen 2.9（qwen 12-22 重新生成）；GT 左肩键用户改判通过；release_ready_01 按现状不写（用户 2026-12-27 原话：按现状记录。发布工具无人工裁定入口） |
| [case-237-T3](case-237-T3/) | T3 | [dustindwayne__bGyYoar](https://codepen.io/dustindwayne/pen/bGyYoar) | 唱片机、正面浮雕 | reported | duet | 2026-12-08 | pending | 2026-12-08 GT 自测 39 条全过（release_candidate_02）；10 处复核改判用户 14:44 UTC 确认，得分 kimi 5.75、qwen 7.75、deepseek 6.0；评测报告已写 |
| [case-238-T1](case-238-T1/) | T1 | [MadeByArne__bGWwRoX](https://codepen.io/MadeByArne/pen/bGWwRoX) | 磁带窗口、带芯叠层 | reported | duet | 2026-12-22 | pending | 2026-12-22 用户确认 Claude 判的分（“我确认你判的分。”）；评测记录齐全 |
| [case-239-T2](case-239-T2/) | T2 | [RaduBratan__MWyKrRZ](https://codepen.io/RaduBratan/pen/MWyKrRZ) | 立体磁带、卷轴与投影 | reported | duet | 2026-12-22 | pending | 2026-12-22 用户确认 Claude 判的分（“我确认你判的分。”）；评测记录齐全 |
| [case-240-T1](case-240-T1/) | T1 | [shunyadezain__QWyVwep](https://codepen.io/shunyadezain/pen/QWyVwep) | 合成器面板、旋钮浮雕 | reported | duet | 2026-12-22 | pending | 2026-12-22 用户确认 Claude 判的分（“我确认你判的分。”）；评测记录齐全 |
| [case-241-T1](case-241-T1/) | T1 | [meylon__qByaYVp](https://codepen.io/meylon/pen/qByaYVp) | 圆环凹面、错落连线 | reported | duet | 2026-12-22 | pending | 2026-12-22 用户确认 Claude 判的分（“我确认你判的分。”）；评测记录齐全 |
| [case-242-T1](case-242-T1/) | T1 | [zenete__BaMbmqW](https://codepen.io/zenete/pen/BaMbmqW) | 房间吊顶、扇叶遮叠 | reported | duet | 2026-12-22 | pending | 2026-12-22 用户确认 Claude 判的分（“我确认你判的分。”）；评测记录齐全 |
| [case-243-T1](case-243-T1/) | T1 | [alvaromontoro__zxvqodP](https://codepen.io/alvaromontoro/pen/zxvqodP) | 四工位办公室、隔板交错 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 09:33Z 回复“定下”：第二遍复核定稿（看不见不扣、确认缺失才连带、同一事实扣一次），kimi 0、qwen 0、deepseek 0.5；报告 evaluations/R02_20261117_static-v3/cases/case-243-T1/评测报告.md |
| [case-244-T1](case-244-T1/) | T1 | [kevinleclair1__XJgQrr](https://codepen.io/kevinleclair1/pen/XJgQrr) | 交织五环、前后交替 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 原话：确认；09:22Z 要求复核判松判紧，09:30Z 原话：按方案改。得分 qwen 7.4、kimi 5.1、deepseek 2.3；GT 门禁 G4 照现状记录（用户原话：照现状记录： 和 case-237 一样，不写 release_ready_01。），release_ready_01 未写 |
| [case-245-T1](case-245-T1/) | T1 | [HunorMarton__BazeOpE](https://codepen.io/HunorMarton/pen/BazeOpE) | 埃舍尔方块、桥面穿插 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 原话：确认。第二遍复核后得分 kimi 0.8、deepseek 0、qwen 0（qwen 页面全空） |
| [case-246-T1](case-246-T1/) | T1 | [ehckk__WNzGYKy](https://codepen.io/ehckk/pen/WNzGYKy) | 彩虹书架、书脊深度 | reported | duet | 2026-12-22 | pending | 用户 09:29Z：用建议分（13 处改判确认）；最终 kimi 5.75、qwen 0.75、deepseek 1.0 |
| [case-247-T3](case-247-T3/) | T3 | [jh3y__XWdQBRx](https://codepen.io/jh3y/pen/XWdQBRx) | 立体工作室、室内遮挡 | reported | duet | 2026-12-22 | pending | 用户 11:08Z：确认（第四遍复核）；最终 kimi 0.75、qwen 0.25、deepseek 0.5 |
| [case-248-T1](case-248-T1/) | T1 | [lynnandtonic__PoZpjOr](https://codepen.io/lynnandtonic/pen/PoZpjOr) | 折痕海报、纸面光影 | reported | duet | 2026-12-22 | pending | 用户 09:40Z 确认二次复核：最终 kimi 8.95、qwen 6.9、deepseek 3.8（kimi 替代文字直引号按规则保留 FAIL） |
| [case-249-T3](case-249-T3/) | T3 | [ricardoolivaalonso__RwBZMGB](https://codepen.io/ricardoolivaalonso/pen/RwBZMGB) | 开盖随身听、内腔层次 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 10:11Z“确认”第二遍复核得分：kimi 1.95、qwen 0.5、deepseek 0；生成 1.138 元，Judge GT 0.49、kimi 2.108、qwen 2.093、deepseek 1.684 元 |
| [case-250-T1](case-250-T1/) | T1 | [thebabydino__NLWdwz](https://codepen.io/thebabydino/pen/NLWdwz) | 圆片信息图、编号叠盖 | reported | duet | 2026-12-22 | pending | 第二遍复核定分 kimi 6.95、qwen 7.2、deepseek 3.15 |
| [case-251-T1](case-251-T1/) | T1 | [thebabydino__eQvWLB](https://codepen.io/thebabydino/pen/eQvWLB) | 彩色折纸条、交替折角 | reported | duet | 2026-12-22 | pending | 用户 09:56Z 原话：确认（第二遍复核定分 kimi 7.2、qwen 6.55、deepseek 5.5） |
| [case-252-T1](case-252-T1/) | T1 | [thebabydino__pBmMaJ](https://codepen.io/thebabydino/pen/pBmMaJ) | 斜切编号条、圆标压层 | reported | duet | 2026-12-22 | pending | 用户 2026-12-22 09:50Z 原话：确认。二次复核后得分 kimi 8.75、qwen 2.8、deepseek 0.8（GT 10.0）；GT 自测 Judge 在 1 元内判 23 条、其余由 Claude 判，release_ready_01 未写 |
| [case-253-T2](case-253-T2/) | T2 | [ykadosh__bGKgxbe](https://codepen.io/ykadosh/pen/bGKgxbe) | 机械键盘、错排立体键帽 | reported | duet | 2026-12-22 | pending | 最终 kimi 4.0、qwen 3.25、deepseek 0（51 处复核改判由用户 09:50Z 确认） |
| [case-254-T1](case-254-T1/) | T1 | [agathaco__JaGQPr](https://codepen.io/agathaco/pen/JaGQPr) | 夜景灯塔、光束与远山 | reported | duet | 2026-12-22 | pending | 用户 11:13Z“确认分数”：kimi 1.25、qwen 6.0、deepseek 0（流水线 10.0/5.2/1.9） |
| [case-255-T2](case-255-T2/) | T2 | [jhsu__DjPdNG](https://codepen.io/jhsu/pen/DjPdNG) | 折叠信息流、连续纸褶 | consistency_review | duet | 2026-12-27 | pending | 已删 7 条（202 条）；第四步问题清单与改法 10 处已列，待用户确认后修改 / 用户通过 input_draft：通过，删掉 7 条，开始第四步 |
| [case-256-T1](case-256-T1/) | T1 | [Bathansneard__RwPjjKL](https://codepen.io/Bathansneard/pen/RwPjjKL) | OKAY厚字、字形盖压 | consistency_review | duet | 2026-12-27 | pending | 第四步检查已写，11 条规则建议放宽，待用户确认后修改 / 用户通过 input_draft：通过，开始第四步 |
| [case-257-T1](case-257-T1/) | T1 | [DanSmaR__jOrNeWK](https://codepen.io/DanSmaR/pen/jOrNeWK) | 木屋前廊、屋檐与围栏 | input_draft | duet | 2026-12-27 | pending | 第三步 input.json 完成，待用户审核 / 用户通过 rules_draft：按建议上限，开始第三步 |
| [case-258-T1](case-258-T1/) | T1 | [amit_sheen__WNEOPQa](https://codepen.io/amit_sheen/pen/WNEOPQa) | 套盒传送带、盖壁遮挡 | input_draft | duet | 2026-12-27 | pending | 第三步 input.json 已写，待用户审核；模块上限用户已定（页面整体1、地面和阴影3、所有盒子6） / 用户通过 rules_draft：通过，开始第三步 |
| [case-259-T1](case-259-T1/) | T1 | [ccprog__RNwMPoo](https://codepen.io/ccprog/pen/RNwMPoo) | 经纬织纹、交替遮挡 | gt_ready | duet | 2026-12-27 | pending | 用户 2026-12-27 原话：一轮一轮收集，每轮10个，筛选出来就直接处理后入库。GT 已做好，待用户查看 |
| [case-260-T1](case-260-T1/) | T1 | [jermin__beXaOx](https://codepen.io/jermin/pen/beXaOx) | 断接立方、折梁错视 | gt_ready | duet | 2026-12-27 | pending | 用户 2026-12-27 原话：一轮一轮收集，每轮10个，筛选出来就直接处理后入库。GT 已做好，待用户查看 |
| [case-261-T3](case-261-T3/) | T3 | [jkantner__vXBPLV](https://codepen.io/jkantner/pen/vXBPLV) | 闭环楼梯、红球与缺口 | gt_ready | duet | 2026-12-27 | pending | 用户 2026-12-27 原话：一轮一轮收集，每轮10个，筛选出来就直接处理后入库。GT 已做好，待用户查看 |
| [case-262-T1](case-262-T1/) | T1 | [petebarr__BaymYWg](https://codepen.io/petebarr/pen/BaymYWg) | JAM海报、叠字裁切 | gt_ready | duet | 2026-12-27 | pending | 用户 2026-12-27 原话：一轮一轮收集，每轮10个，筛选出来就直接处理后入库。GT 已做好，待用户查看 |
| [case-263-T1](case-263-T1/) | T1 | [walickialbert__OJxOOGX](https://codepen.io/walickialbert/pen/OJxOOGX) | 学校入口、树冠盖柱 | gt_ready | duet | 2026-12-27 | pending | 用户 2026-12-27 原话：一轮一轮收集，每轮10个，筛选出来就直接处理后入库。GT 已做好，待用户查看 |
| [case-264-T1](case-264-T1/) | T1 | [Enrichr-Dev__yyMGqWe](https://codepen.io/Enrichr-Dev/pen/yyMGqWe) | 品牌页、镂空纸层 | gt_ready | duet | 2026-12-27 | pending | 用户 2026-12-27 原话：一轮一轮收集，每轮10个，筛选出来就直接处理后入库。GT 已做好，待用户查看 |
| [case-265-T1](case-265-T1/) | T1 | [LiaTsernant__RwJrzBg](https://codepen.io/LiaTsernant/pen/RwJrzBg) | 冬夜纸雕、树枝遮月 | gt_ready | duet | 2026-12-27 | pending | 用户 2026-12-27 原话：一轮一轮收集，每轮10个，筛选出来就直接处理后入库。GT 已做好，待用户查看 |
| [case-266-T3](case-266-T3/) | T3 | [hernandack__qEEMoxm](https://codepen.io/hernandack/pen/qEEMoxm) | 分层汉堡、切换配料 | gt_ready | duet | 2026-12-27 | pending | 用户 2026-12-27 原话：一轮一轮收集，每轮10个，筛选出来就直接处理后入库。GT 已做好，待用户查看 |
| [case-267-T2](case-267-T2/) | T2 | [rafaelavlucas__WBWxwv](https://codepen.io/rafaelavlucas/pen/WBWxwv) | 三明治拆层、镂空奶酪 | gt_ready | duet | 2026-12-27 | pending | 第二轮 C066–C075，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-268-T3](case-268-T3/) | T3 | [rc1140__eYmPNbr](https://codepen.io/rc1140/pen/eYmPNbr) | 丝带信封、纸边叠压 | gt_ready | duet | 2026-12-27 | pending | 第二轮 C066–C075，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-269-T1](case-269-T1/) | T1 | [red-tyger-the-looper__KKNgMyK](https://codepen.io/red-tyger-the-looper/pen/KKNgMyK) | 海浪夹船、近浪遮船底 | gt_ready | duet | 2026-12-27 | pending | 第二轮 C066–C075，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-270-T3](case-270-T3/) | T3 | [vinnywoo__pQLxRJ](https://codepen.io/vinnywoo/pen/pQLxRJ) | 体素心形、色块层叠 | gt_ready | duet | 2026-12-27 | pending | 第二轮 C066–C075，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-271-T1](case-271-T1/) | T1 | [eminqasimov__QoJOKY](https://codepen.io/eminqasimov/pen/QoJOKY) | 闭合纸箱、顶盖接缝 | gt_ready | duet | 2026-12-27 | pending | 第二轮 C066–C075，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-272-T1](case-272-T1/) | T1 | [ghostwrk__NWQKYyb](https://codepen.io/ghostwrk/pen/NWQKYyb) | 鬼屋、窗框内外遮挡 | gt_ready | duet | 2026-12-27 | pending | 第三轮 C076–C085，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-273-T3](case-273-T3/) | T3 | [rukh__jbMrmo](https://codepen.io/rukh/pen/jbMrmo) | 霓虹宝箱、三排互挡 | gt_ready | duet | 2026-12-27 | pending | 第三轮 C076–C085，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-274-T1](case-274-T1/) | T1 | [thebabydino__XWJaXRp](https://codepen.io/thebabydino/pen/XWJaXRp) | 镂空圆徽章、斜向边饰 | gt_ready | duet | 2026-12-27 | pending | 第三轮 C076–C085，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-275-T1](case-275-T1/) | T1 | [towc__WbQLva](https://codepen.io/towc/pen/WbQLva) | 彩珠双环、内外互遮 | gt_ready | duet | 2026-12-27 | pending | 第三轮 C076–C085，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-276-T3](case-276-T3/) | T3 | [MandySVG__KKWdaeg](https://codepen.io/MandySVG/pen/KKWdaeg) | 深海拉绳灯、显露鱼身 | gt_ready | duet | 2026-12-27 | pending | 第三轮 C076–C085，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-277-T1](case-277-T1/) | T1 | [SE-Sam__mddBOYz](https://codepen.io/SE-Sam/pen/mddBOYz) | 双岛建筑桥、跨空连接 | gt_ready | duet | 2026-12-27 | pending | 第三轮 C076–C085，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-278-T2](case-278-T2/) | T2 | [creme__bXNoQv](https://codepen.io/creme/pen/bXNoQv) | 透明游戏罐、液面与手柄 | gt_ready | duet | 2026-12-27 | pending | 第三轮 C076–C085，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-279-T1](case-279-T1/) | T1 | [jannypie__XWmPXP](https://codepen.io/jannypie/pen/XWmPXP) | 泰姬陵立面、圆顶互遮 | gt_ready | duet | 2026-12-27 | pending | 第三轮 C076–C085，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-280-T1](case-280-T1/) | T1 | [keirafoxy__eYGdvXX](https://codepen.io/keirafoxy/pen/eYGdvXX) | 雪罩小屋、弧窗裁切 | gt_ready | duet | 2026-12-27 | pending | 第三轮 C076–C085，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-281-T1](case-281-T1/) | T1 | [mark854__yLMYoKj](https://codepen.io/mark854/pen/yLMYoKj) | 半透明方体水母、深浅叠面 | gt_ready | duet | 2026-12-27 | pending | 第四轮 C086–C095，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-282-T1](case-282-T1/) | T1 | [miocene__NWRWQpX](https://codepen.io/miocene/pen/NWRWQpX) | 纪念碑谷桥塔、悬梁阶梯 | gt_ready | duet | 2026-12-27 | pending | 第四轮 C086–C095，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-283-T1](case-283-T1/) | T1 | [tipadev__mGmPxY](https://codepen.io/tipadev/pen/mGmPxY) | 紫色双塔、凹口与互遮 | gt_ready | duet | 2026-12-27 | pending | 第四轮 C086–C095，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-284-T1](case-284-T1/) | T1 | [aybukeceylan__WNNwpqK](https://codepen.io/aybukeceylan/pen/WNNwpqK) | 群山落日／坡面遮挡／水面亮带 | gt_ready | duet | 2026-12-27 | pending | 第四轮 C086–C095，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-285-T1](case-285-T1/) | T1 | [creativeocean__OJGEpwy](https://codepen.io/creativeocean/pen/OJGEpwy) | 嵌套轨道／滚珠遮挡 | gt_ready | duet | 2026-12-27 | pending | 第四轮 C086–C095，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-286-T2](case-286-T2/) | T2 | [regme__rNeQEm](https://codepen.io/regme/pen/rNeQEm) | 字符户型／墙线阴影 | gt_ready | duet | 2026-12-27 | pending | 第五轮 C096–C105，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-287-T2](case-287-T2/) | T2 | [Derzone__EdOmWm](https://codepen.io/Derzone/pen/EdOmWm) | 等轴楼层／抽片分离 | gt_ready | duet | 2026-12-27 | pending | 第五轮 C096–C105，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-288-T2](case-288-T2/) | T2 | [Webmassa__dOvxqN](https://codepen.io/Webmassa/pen/dOvxqN) | 彩色住宅规划／倾斜俯视 | gt_ready | duet | 2026-12-27 | pending | 第五轮 C096–C105，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-289-T3](case-289-T3/) | T3 | [davidkpiano__xLKBpM](https://codepen.io/davidkpiano/pen/xLKBpM) | 可变房间／立面重排 | gt_ready | duet | 2026-12-27 | pending | 第五轮 C096–C105，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-290-T1](case-290-T1/) | T1 | [gwenduling__bGNKwLe](https://codepen.io/gwenduling/pen/bGNKwLe) | 双层户型／家具墙体 | gt_ready | duet | 2026-12-27 | pending | 第六轮 C106–C115，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-291-T1](case-291-T1/) | T1 | [adevandry__dyjQopP](https://codepen.io/adevandry/pen/dyjQopP) | 沙漠远近层／岩峰遮日 | gt_ready | duet | 2026-12-27 | pending | 第六轮 C106–C115，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-292-T1](case-292-T1/) | T1 | [bteare__GbRJwo](https://codepen.io/bteare/pen/GbRJwo) | 三盆多肉／盆缘遮挡 | gt_ready | duet | 2026-12-27 | pending | 第六轮 C106–C115，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-293-T1](case-293-T1/) | T1 | [danielwarren__ejObVq](https://codepen.io/danielwarren/pen/ejObVq) | 地铁车厢／栏杆遮挡／门窗套框 | gt_ready | duet | 2026-12-27 | pending | 第六轮 C106–C115，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-294-T1](case-294-T1/) | T1 | [jonyablonski__GorZxO](https://codepen.io/jonyablonski/pen/GorZxO) | 黑白折带／直角海报 | gt_ready | duet | 2026-12-27 | pending | 第六轮 C106–C115，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-295-T3](case-295-T3/) | T3 | [alexa-barcena__raVbpLV](https://codepen.io/alexa-barcena/pen/raVbpLV) | 数据卡爆炸图／部件拆层 | gt_ready | duet | 2026-12-27 | pending | 第七轮 C116–C125，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-296-T1](case-296-T1/) | T1 | [ivorjetski__poQpveN](https://codepen.io/ivorjetski/pen/poQpveN) | 第一视角迷宫／墙体纵深 | gt_ready | duet | 2026-12-27 | pending | 第七轮 C116–C125，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-297-T1](case-297-T1/) | T1 | [jerzygorski__brmgpK](https://codepen.io/jerzygorski/pen/brmgpK) | 团队插画／前后叠层 | gt_ready | duet | 2026-12-27 | pending | 第七轮 C116–C125，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-298-T1](case-298-T1/) | T1 | [99tharun__nXzqVm](https://codepen.io/99tharun/pen/nXzqVm) | 镜头光圈／同心环／玻璃高光 | gt_ready | duet | 2026-12-27 | pending | 第八轮 C126–C135，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-299-T1](case-299-T1/) | T1 | [YusukeNakaya__ppoeWB](https://codepen.io/YusukeNakaya/pen/ppoeWB) | 环轨电车／挡墙遮蔽 | gt_ready | duet | 2026-12-27 | pending | 第八轮 C126–C135，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-300-T3](case-300-T3/) | T3 | [christadejesus__XWPmjed](https://codepen.io/christadejesus/pen/XWPmjed) | 信封翻盖／抽出信纸 | gt_ready | duet | 2026-12-27 | pending | 第八轮 C126–C135，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-301-T3](case-301-T3/) | T3 | [jh3y__mLaXRe](https://codepen.io/jh3y/pen/mLaXRe) | 等轴抽屉／平移露出侧壁 | gt_ready | duet | 2026-12-27 | pending | 第八轮 C126–C135，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-302-T3](case-302-T3/) | T3 | [josetxu__OJmZxzX](https://codepen.io/josetxu/pen/OJmZxzX) | 厚金属五环／交错／材质切换 | gt_ready | duet | 2026-12-27 | pending | 第八轮 C126–C135，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-303-T1](case-303-T1/) | T1 | [thebabydino__bGxGOod](https://codepen.io/thebabydino/pen/bGxGOod) | 透明斜切面／立方体穿插 | gt_ready | duet | 2026-12-27 | pending | 第八轮 C126–C135，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-304-T3](case-304-T3/) | T3 | [tonkec__eREBqr](https://codepen.io/tonkec/pen/eREBqr) | 冰箱翻门／多层货架 | gt_ready | duet | 2026-12-27 | pending | 第八轮 C126–C135，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-305-T1](case-305-T1/) | T1 | [vuild__GXLXjQ](https://codepen.io/vuild/pen/GXLXjQ) | 挂钟叠盘／窗框／壁灯 | gt_ready | duet | 2026-12-27 | pending | 第九轮 C136–C145，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-306-T1](case-306-T1/) | T1 | [UMi101618__BarNVNY](https://codepen.io/UMi101618/pen/BarNVNY) | 剪纸鱼池／内凹色阶 | gt_ready | duet | 2026-12-27 | pending | 第九轮 C136–C145，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-307-T2](case-307-T2/) | T2 | [codekote__XOexgV](https://codepen.io/codekote/pen/XOexgV) | 落日卡片／山脊遮日 | gt_ready | duet | 2026-12-27 | pending | 第九轮 C136–C145，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-308-T1](case-308-T1/) | T1 | [josetxu__PoaQMgO](https://codepen.io/josetxu/pen/PoaQMgO) | 不可能瀑布／交错水槽 | gt_ready | duet | 2026-12-27 | pending | 第九轮 C136–C145，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-309-T3](case-309-T3/) | T3 | [MackFitz__bGZxQjw](https://codepen.io/MackFitz/pen/bGZxQjw) | 扭转曲面／三角拼片 | gt_ready | duet | 2026-12-27 | pending | 第十轮 C146–C155，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-310-T1](case-310-T1/) | T1 | [YusukeNakaya__NyrqmZ](https://codepen.io/YusukeNakaya/pen/NyrqmZ) | 半透明链节／双圈螺旋 | gt_ready | duet | 2026-12-27 | pending | 第十轮 C146–C155，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-311-T1](case-311-T1/) | T1 | [grantjenkins__PoQvPNR](https://codepen.io/grantjenkins/pen/PoQvPNR) | 风车叶轮／遮挡塔身 | gt_ready | duet | 2026-12-27 | pending | 第十轮 C146–C155，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-312-T3](case-312-T3/) | T3 | [itsnorbat__GpqqZG](https://codepen.io/itsnorbat/pen/GpqqZG) | 三向厚带编织／三角镂空 | gt_ready | duet | 2026-12-27 | pending | 第十轮 C146–C155，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-313-T1](case-313-T1/) | T1 | [iwebstudent18__LKmJmL](https://codepen.io/iwebstudent18/pen/LKmJmL) | 双柱门廊／发光祭台 | gt_ready | duet | 2026-12-27 | pending | 第十轮 C146–C155，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-314-T1](case-314-T1/) | T1 | [josetxu__MWRgLjM](https://codepen.io/josetxu/pen/MWRgLjM) | 唱盘／拾音臂叠压 | gt_ready | duet | 2026-12-27 | pending | 第十轮 C146–C155，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-315-T1](case-315-T1/) | T1 | [josetxu__OJQpKRK](https://codepen.io/josetxu/pen/OJQpKRK) | 木条穿插／榫口厚度 | gt_ready | duet | 2026-12-27 | pending | 第十轮 C146–C155，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-316-T1](case-316-T1/) | T1 | [konstantindenerz__xxyZJpO](https://codepen.io/konstantindenerz/pen/xxyZJpO) | 等轴厚片／球形切口 | gt_ready | duet | 2026-12-27 | pending | 第十轮 C146–C155，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-317-T1](case-317-T1/) | T1 | [tuckermassad__oVzgPa](https://codepen.io/tuckermassad/pen/oVzgPa) | 潜艇舷窗／玻璃与猫 | gt_ready | duet | 2026-12-27 | pending | 第十一轮 C156–C165，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-318-T3](case-318-T3/) | T3 | [Avoloch__jENJZGy](https://codepen.io/Avoloch/pen/jENJZGy) | 互补斜边滑门／内文揭露 | gt_ready | duet | 2026-12-27 | pending | 第十一轮 C156–C165，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-319-T1](case-319-T1/) | T1 | [ameru__rNNxNEQ](https://codepen.io/ameru/pen/rNNxNEQ) | 飞纸分段折弯／共面投影 | gt_ready | duet | 2026-12-27 | pending | 第十一轮 C156–C165，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-320-T1](case-320-T1/) | T1 | [designerniraj__EJaVPa](https://codepen.io/designerniraj/pen/EJaVPa) | 等轴平台／半透明光柱 | gt_ready | duet | 2026-12-27 | pending | 第十一轮 C156–C165，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-321-T2](case-321-T2/) | T2 | [jh3y__JjEegBK](https://codepen.io/jh3y/pen/JjEegBK) | 打印机机壳／嵌槽与托盘 | gt_ready | duet | 2026-12-27 | pending | 第十一轮 C156–C165，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-322-T1](case-322-T1/) | T1 | [mbechara__RwXXoZr](https://codepen.io/mbechara/pen/RwXXoZr) | 机器人前臂／遮挡胸板 | gt_ready | duet | 2026-12-27 | pending | 第十一轮 C156–C165，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-323-T1](case-323-T1/) | T1 | [ryanindustries8__oEpEaZ](https://codepen.io/ryanindustries8/pen/oEpEaZ) | 剧院壁灯／叠层透光 | gt_ready | duet | 2026-12-27 | pending | 第十二轮 C166–C175，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-324-T3](case-324-T3/) | T3 | [GeorgePark__MqVoYP](https://codepen.io/GeorgePark/pen/MqVoYP) | 纸片小镇／滑块转向 | gt_ready | duet | 2026-12-27 | pending | 第十二轮 C166–C175，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-325-T2](case-325-T2/) | T2 | [alexanderisora__QEZBaE](https://codepen.io/alexanderisora/pen/QEZBaE) | 输送带／机壳遮挡 | gt_ready | duet | 2026-12-27 | pending | 第十二轮 C166–C175，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-326-T1](case-326-T1/) | T1 | [thelittleblacksmith__jVLdEz](https://codepen.io/thelittleblacksmith/pen/jVLdEz) | 夜间列车／拱桥压边 | gt_ready | duet | 2026-12-27 | pending | 第十二轮 C166–C175，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-327-T1](case-327-T1/) | T1 | [viktorkovalenko__OJxVRLB](https://codepen.io/viktorkovalenko/pen/OJxVRLB) | 笔记本铰链／拖转视角 | gt_ready | duet | 2026-12-27 | pending | 第十二轮 C166–C175，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-328-T1](case-328-T1/) | T1 | [SitePoint__NWpoKLd](https://codepen.io/SitePoint/pen/NWpoKLd) | 半透明长方体／切面穿插 | gt_ready | duet | 2026-12-27 | pending | 第十三轮 C176–C185，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-329-T1](case-329-T1/) | T1 | [TurkAysenur__oNbNmxY](https://codepen.io/TurkAysenur/pen/oNbNmxY) | 灯罩光域／斜切夜车 | gt_ready | duet | 2026-12-27 | pending | 第十三轮 C176–C185，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-330-T1](case-330-T1/) | T1 | [accudio__eYBYEWz](https://codepen.io/accudio/pen/eYBYEWz) | 山湖远景／前景林线 | gt_ready | duet | 2026-12-27 | pending | 第十三轮 C176–C185，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-331-T1](case-331-T1/) | T1 | [pmk__KwvQXz](https://codepen.io/pmk/pen/KwvQXz) | 折扇开合／共用转轴 | gt_ready | duet | 2026-12-27 | pending | 第十三轮 C176–C185，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-332-T2](case-332-T2/) | T2 | [PortalPacific__ZEZJKyv](https://codepen.io/PortalPacific/pen/ZEZJKyv) | 彩色块体／错层遮挡 | gt_ready | duet | 2026-12-27 | pending | 第十三轮 C176–C185，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-333-T1](case-333-T1/) | T1 | [T0ASTY__KevbBj](https://codepen.io/T0ASTY/pen/KevbBj) | 房屋构件／滑入贴合 | gt_ready | duet | 2026-12-27 | pending | 第十三轮 C176–C185，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-334-T1](case-334-T1/) | T1 | [jh3y__JoYmpKp](https://codepen.io/jh3y/pen/JoYmpKp) | 立方柱阵／升起露网格 | gt_ready | duet | 2026-12-27 | pending | 第十四轮 C186–C195，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-335-T3](case-335-T3/) | T3 | [jh3y__PoGQgjE](https://codepen.io/jh3y/pen/PoGQgjE) | 年份棱柱／转面光影 | gt_ready | duet | 2026-12-27 | pending | 第十四轮 C186–C195，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-336-T1](case-336-T1/) | T1 | [Alex-Camman__YzbPKPe](https://codepen.io/Alex-Camman/pen/YzbPKPe) | 斜船跨水线／上下双色 | gt_ready | duet | 2026-12-27 | pending | 第十四轮 C186–C195，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-337-T3](case-337-T3/) | T3 | [ckhammas__LYGRNKM](https://codepen.io/ckhammas/pen/LYGRNKM) | 细胞器嵌套／核仁强调 | gt_ready | duet | 2026-12-27 | pending | 第十四轮 C186–C195，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-338-T3](case-338-T3/) | T3 | [honmanyau__vpzqpr](https://codepen.io/honmanyau/pen/vpzqpr) | 透明水岛／弧形楼梯换向 | gt_ready | duet | 2026-12-27 | pending | 第十四轮 C186–C195，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-339-T1](case-339-T1/) | T1 | [josetxu__KKEvyYy](https://codepen.io/josetxu/pen/KKEvyYy) | 街机凹屏／前置摇杆 | gt_ready | duet | 2026-12-27 | pending | 第十四轮 C186–C195，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-340-T1](case-340-T1/) | T1 | [srikant-code__OJMdqKW](https://codepen.io/srikant-code/pen/OJMdqKW) | 输送带环回／滚轮试管 | gt_ready | duet | 2026-12-27 | pending | 第十四轮 C186–C195，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-341-T3](case-341-T3/) | T3 | [YusukeNakaya__VVQYdQ](https://codepen.io/YusukeNakaya/pen/VVQYdQ) | 白桥／透明体素水／线框 | gt_ready | duet | 2026-12-27 | pending | 第十五轮 C196–C205，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-342-T1](case-342-T1/) | T1 | [amit_sheen__NWBwmmr](https://codepen.io/amit_sheen/pen/NWBwmmr) | 长短摆球／透视遮挡 | gt_ready | duet | 2026-12-27 | pending | 第十五轮 C196–C205，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-343-T1](case-343-T1/) | T1 | [cobra_winfrey__GRGNbvb](https://codepen.io/cobra_winfrey/pen/GRGNbvb) | 随机积木簇／多面错叠 | gt_ready | duet | 2026-12-27 | pending | 第十五轮 C196–C205，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-344-T3](case-344-T3/) | T3 | [josetxu__RwdGmqp](https://codepen.io/josetxu/pen/RwdGmqp) | 灯塔昼夜／水面倒影 | gt_ready | duet | 2026-12-27 | pending | 第十五轮 C196–C205，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-345-T3](case-345-T3/) | T3 | [YusukeNakaya__ZadZxL](https://codepen.io/YusukeNakaya/pen/ZadZxL) | 车门前盖／打开露舱 | gt_ready | duet | 2026-12-27 | pending | 第十六轮 C206–C215，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-346-T2](case-346-T2/) | T2 | [josetxu__zYzOwMw](https://codepen.io/josetxu/pen/zYzOwMw) | 悬空框架／不可能阶梯 | gt_ready | duet | 2026-12-27 | pending | 第十六轮 C206–C215，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-347-T2](case-347-T2/) | T2 | [nishigaba__PJaQNg](https://codepen.io/nishigaba/pen/PJaQNg) | 等轴积木／悬停单块升起 | gt_ready | duet | 2026-12-27 | pending | 第十六轮 C206–C215，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-348-T3](case-348-T3/) | T3 | [JapperCat__ZEMVbMJ](https://codepen.io/JapperCat/pen/ZEMVbMJ) | 纸箱翻盖／角度滑杆／内壁显露 | gt_ready | duet | 2026-12-27 | pending | 第十六轮 C206–C215，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-349-T1](case-349-T1/) | T1 | [alvaromontoro__vEKXxEX](https://codepen.io/alvaromontoro/pen/vEKXxEX) | 方块彭罗斯三角／端点叠遮／等轴错觉 | gt_ready | duet | 2026-12-27 | pending | 第十六轮 C206–C215，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-350-T1](case-350-T1/) | T1 | [nwoye-ezekiel__ZEdBwvV](https://codepen.io/nwoye-ezekiel/pen/ZEdBwvV) | 浮岛城塔／屋顶遮挡／台阶门洞 | gt_ready | duet | 2026-12-27 | pending | 第十七轮 C216–C225，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-351-T3](case-351-T3/) | T3 | [pehaa__ExjzwKy](https://codepen.io/pehaa/pen/ExjzwKy) | 森林解构／灌木遮熊／部件散开 | gt_ready | duet | 2026-12-27 | pending | 第十七轮 C216–C225，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-352-T1](case-352-T1/) | T1 | [camsel__OJjjOOe](https://codepen.io/camsel/pen/OJjjOOe) | 等轴铁路河道／树草遮挡／移动浮木 | gt_ready | duet | 2026-12-27 | pending | 第十七轮 C216–C225，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-353-T1](case-353-T1/) | T1 | [celiarozalenm__GmVWbv](https://codepen.io/celiarozalenm/pen/GmVWbv) | 二维星空／行星与前后环带 | gt_ready | duet | 2026-12-27 | pending | 第十七轮 C216–C225，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-354-T1](case-354-T1/) | T1 | [josetxu__VwXVGog](https://codepen.io/josetxu/pen/VwXVGog) | 平面编织／红米色条／交替遮挡 | gt_ready | duet | 2026-12-27 | pending | 第十七轮 C216–C225，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-355-T1](case-355-T1/) | T1 | [noahblon__mRvOzq](https://codepen.io/noahblon/pen/mRvOzq) | 分层霸王龙头／截面深腔／指针转向 | gt_ready | duet | 2026-12-27 | pending | 第十七轮 C216–C225，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-356-T1](case-356-T1/) | T1 | [Chaipiphat-Pongprapachuen__OJrgVdW](https://codepen.io/Chaipiphat-Pongprapachuen/pen/OJrgVdW) | 等轴街角／门洞内壁／屋顶叠遮 | gt_ready | duet | 2026-12-27 | pending | 第十八轮 C226–C235，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-357-T1](case-357-T1/) | T1 | [bodiche__EPdRBR](https://codepen.io/bodiche/pen/EPdRBR) | 半透明线框飞机／近远翼／透视网格 | gt_ready | duet | 2026-12-27 | pending | 第十八轮 C226–C235，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-358-T1](case-358-T1/) | T1 | [hexagoncircle__zYrmVqb](https://codepen.io/hexagoncircle/pen/zYrmVqb) | 雨窗纱帘／透明纹理／窗台前景 | gt_ready | duet | 2026-12-27 | pending | 第十八轮 C226–C235，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-359-T1](case-359-T1/) | T1 | [pyxofy__abMVewa](https://codepen.io/pyxofy/pen/abMVewa) | 航天飞机／储箱遮挡／双层烟幕 | gt_ready | duet | 2026-12-27 | pending | 第十八轮 C226–C235，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-360-T1](case-360-T1/) | T1 | [Arthega__vYvggxj](https://codepen.io/Arthega/pen/vYvggxj) | 旋转金属戒环／内壁高光／独立环孔 | gt_ready | duet | 2026-12-27 | pending | 第十八轮 C226–C235，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-361-T3](case-361-T3/) | T3 | [josetxu__xxmyPJo](https://codepen.io/josetxu/pen/xxmyPJo) | 科幻舱门／交错门缝／走廊纵深 | gt_ready | duet | 2026-12-27 | pending | 第十八轮 C226–C235，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-362-T1](case-362-T1/) | T1 | [peterwestendorp__DbwoyV](https://codepen.io/peterwestendorp/pen/DbwoyV) | 发光隧道／离散环段／径向纵深 | gt_ready | duet | 2026-12-27 | pending | 第十九轮 C236–C245，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-363-T1](case-363-T1/) | T1 | [DanGasson__ZMWmNJ](https://codepen.io/DanGasson/pen/ZMWmNJ) | 复古双镜头／同轴镜桶／侧边齿轮 | gt_ready | duet | 2026-12-27 | pending | 第十九轮 C236–C245，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-364-T1](case-364-T1/) | T1 | [Jordan__nQgYjv](https://codepen.io/Jordan/pen/nQgYjv) | 等轴断墙／墙体开口／内外间距 | gt_ready | duet | 2026-12-27 | pending | 第十九轮 C236–C245，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-365-T3](case-365-T3/) | T3 | [MackFitz__MWdjWrd](https://codepen.io/MackFitz/pen/MWdjWrd) | 棋盘格／圆锥立方体／形态切换 | gt_ready | duet | 2026-12-27 | pending | 第十九轮 C236–C245，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-366-T3](case-366-T3/) | T3 | [MackFitz__eYjGXjz](https://codepen.io/MackFitz/pen/eYjGXjz) | 线框立方体／透视等轴平行投影 | gt_ready | duet | 2026-12-27 | pending | 第十九轮 C236–C245，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-367-T1](case-367-T1/) | T1 | [konstantindenerz__PoygNJB](https://codepen.io/konstantindenerz/pen/PoygNJB) | 彩色球笼／透明分段环／内外重叠 | gt_ready | duet | 2026-12-27 | pending | 第二十轮 C246–C255，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-368-T1](case-368-T1/) | T1 | [agathaco__eWMgmP](https://codepen.io/agathaco/pen/eWMgmP) | 雪山岸线／波峰遮船／远近景层 | gt_ready | duet | 2026-12-27 | pending | 第二十轮 C246–C255，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-369-T1](case-369-T1/) | T1 | [akhil_001__gQwJPJ](https://codepen.io/akhil_001/pen/gQwJPJ) | CSS潜艇／套叠舷窗／探照光锥 | gt_ready | duet | 2026-12-27 | pending | 第二十轮 C246–C255，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-370-T1](case-370-T1/) | T1 | [amit_sheen__bGQgGOx](https://codepen.io/amit_sheen/pen/bGQgGOx) | 立体摩天轮／支架遮吊舱／反向补偿 | gt_ready | duet | 2026-12-27 | pending | 第二十轮 C246–C255，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-371-T1](case-371-T1/) | T1 | [amit_sheen__oNaNgJz](https://codepen.io/amit_sheen/pen/oNaNgJz) | 三立方体／逐段翻滚／相邻错位 | gt_ready | duet | 2026-12-27 | pending | 第二十轮 C246–C255，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-372-T1](case-372-T1/) | T1 | [kevinnewcombe__MYKdjKX](https://codepen.io/kevinnewcombe/pen/MYKdjKX) | 透明花瓣／交叉旋叠／柔光混色 | gt_ready | duet | 2026-12-27 | pending | 第二十轮 C246–C255，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-373-T1](case-373-T1/) | T1 | [Amir-Amar__QwLmoYB](https://codepen.io/Amir-Amar/pen/QwLmoYB) | 夜间列车／桁架遮挡／山脊藏月 | gt_ready | duet | 2026-12-27 | pending | 第二十轮 C246–C255，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
| [case-374-T1](case-374-T1/) | T1 | [jmsessink__RwgRZNg](https://codepen.io/jmsessink/pen/RwgRZNg) | SVG机器人／半透明纸页／前臂遮挡 | gt_ready | duet | 2026-12-27 | pending | 第二十轮 C246–C255，duet 按用户授权筛选入库；GT 已做好，待用户查看 |
