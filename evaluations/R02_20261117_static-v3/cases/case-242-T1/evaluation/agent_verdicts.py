"""Claude's per-condition verdicts for case-242 (manual_v2), agent-judged run 2026-12-22.

Every condition not listed for a subject is PASS. Each entry: (verdict, band, deduction, reason). Bands: light 0.25-0.75,
medium 0.75-1.25, severe 1.25-1.75. Evidence: evaluation/agent_judge_01/<subject>/ (screenshots at 1280x800 and 1000x700,
crops made from them, facts.json) and the output source. No Judge API call (user 2026-12-22).
Rendering: Chromium headless with ANGLE SwiftShader (launch_args in facts.json). Without these flags the cloud shell dropped
parts of the GT's 3D planes (white gaps); with them the GT renders completely, so all subjects were judged with them.
Depth on a wall or the ceiling is read from the perspective: with the back wall at half size, the middle of the room's depth
sits two thirds of the way from the viewport edge to the back-wall edge (GT fan canopy y≈135 of 0–198).
DEC-029: where a part is confirmed not present in the rendered page, upstream and downstream conditions are both FAIL,
each with its own band.
"""
GATES = {"GT": {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "FAIL", "G5": "PASS"},
         "kimi-k3": {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "PASS", "G5": "PASS"},
         "qwen3.8-max": {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "PASS", "G5": "PASS"},
         "deepseek-v4-pro-0813": {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "PASS", "G5": "PASS"}}
GATE_NOTES = {"GT": "G4 不过：GT 外链 codepen.io 的一个样式表和一个脚本（来源作品自带），违反单文件约定。外链脚本返回的不是 JS（控制台报 Unexpected identifier 'Not'），页面内嵌脚本照常运行，画面完整。",
              "kimi-k3": "无外部资源。",
              "qwen3.8-max": "无外部资源。页面自己的脚本报错（Assignment to constant variable，第 33 行把 const 变量重新赋值），之后的绘制没有执行，整页黑屏。这是模型代码错误，不是环境问题；HTML 本身能解析，G1 不判致命。",
              "deepseek-v4-pro-0813": "无外部资源。"}

ALL_ROOM = ["SR-01.C1", "SR-01.C2", "SR-01.C3", "SR-02.C1", "SR-02.C2", "SR-02.C3", "SR-02.C4", "SR-02.C5", "SR-02.C6",
            "SR-03.C1", "SR-03.C2", "SR-04.C1", "SR-04.C2", "SR-04.C3", "SR-04.C4", "SR-04.C5",
            "SR-05.C1", "SR-05.C2", "SR-05.C3", "SR-05.C4", "SR-05.C5", "SR-06.C1", "SR-06.C2", "SR-06.C3", "SR-06.C4"]
UPSTREAM = {"SR-01.C1", "SR-02.C1", "SR-04.C1", "SR-05.C1"}
QWEN = {e: ("FAIL", "severe" if e in UPSTREAM else "light", 1.5 if e in UPSTREAM else 0.5,
            "整页黑屏：页面脚本第 33 行报错（Assignment to constant variable），房间、窗、吊扇都没有画出来。" if e in UPSTREAM else
            "黑屏，相关部件不存在，上游失败阻断（DEC-029）。") for e in ALL_ROOM}

VERDICTS = {
  "GT": {},
  "kimi-k3": {
    "SR-04.C3": ("FAIL", "light", 0.75, "窗是贴在左墙上的一个平面框（上下两条深蓝细边），窗洞上沿和窗台都看不到墙厚形成的浅色侧面，不像凹进墙里。窗框因此也谈不上装在洞口外侧，按同一事实不在 SR-04.C4 重复扣。"),
    "SR-05.C3": ("FAIL", "light", 0.75, "三片扇叶在电机周围大致 120° 分布、细长、连在电机上，但画在正对观者的竖直平面里：一片朝左上伸到吸顶圆盘上方（y≈0–90），看起来像竖着转的风车，不在水平面内。"),
    "SR-05.C4": ("FAIL", "light", 0.5, "吊扇左右居中（x≈640）对；但吸顶圆盘在天花板 y≈20 处（天花板从 y=0 到后墙顶 y≈200），按透视在房间最前端，不在纵深中部（中部约在 y≈133）。两个视口相同。"),
  },
  "qwen3.8-max": QWEN,
  "deepseek-v4-pro-0813": {
    "SR-01.C1": ("FAIL", "severe", 1.5, "房间只是画面中央一个约 480×470px 的盒子，四周是大片深色背景，两个视口都远没有占满视口（尺寸用 vmin，固定在中间）。"),
    "SR-01.C2": ("FAIL", "medium", 1.0, "看不出站在房间里往里看：天花板像盖子一样向两侧伸出墙外，左右墙上端翘出天花板之上，下方没有地板，整体更像从外面看一个拆开的纸盒，不是连贯的单点透视室内。"),
    "SR-01.C3": ("FAIL", "light", 0.75, "后墙中心大致在画面中间（x≈640，y≈430），但只有约 245×240px，宽约为视口的 19%、高约 30%，两个视口都明显小于一半。"),
    "SR-02.C1": ("FAIL", "medium", 1.0, "地板没有画出来（墙脚下面是空的深色背景）；天花板伸出两侧墙外，没有在墙角处与墙接上。两个面出错。"),
    "SR-02.C5": ("FAIL", "light", 0.5, "没有地板，地板颜色无从成立（DEC-029，由 SR-02.C1 的缺失阻断）。"),
    "SR-02.C6": ("FAIL", "light", 0.5, "没有地板，看不到木条（DEC-029，由 SR-02.C1 的缺失阻断）。"),
    "SR-03.C1": ("FAIL", "light", 0.75, "三条踢脚线是房间下方约 90px 处悬空的浅色细条（y≈640–760），没有贴着墙脚。三面墙都不成立。"),
    "SR-04.C3": ("FAIL", "light", 0.75, "窗洞上下的墙厚用深灰蓝细条表示（比墙面还暗），没有迎光的浅色侧面；窗框和窗洞在同一平面，看不出凹进墙里。窗框位置是同一事实，不在 SR-04.C4 重复扣。"),
    "SR-05.C1": ("FAIL", "medium", 1.0, "吸顶圆盘和吊杆画在天花板板面的上方、房间外面的黑色背景里，没有贴在天花板内表面；电机和两片扇叶被天花板挡住看不见，只露出一片扇叶的末端。吊扇实际没有挂进房间。"),
    "SR-05.C2": ("FAIL", "light", 0.5, "电机在画面里看不到（被模型自己的天花板挡住、挂在房间外），分层无法成立（DEC-029，由 SR-05.C1 阻断）。"),
    "SR-05.C3": ("FAIL", "light", 0.75, "画面里只看得到一片扇叶的末端，看不出三片、也看不出均匀分布（DEC-029，由 SR-05.C1 阻断）。"),
    "SR-05.C4": ("FAIL", "light", 0.5, "左右居中（x≈640），但吊扇挂在天花板板面外侧、房间之外，不在天花板纵深中部。"),
    "SR-06.C3": ("FAIL", "light", 0.5, "只露出一片扇叶，看不到扇叶的倾斜和彼此遮挡（DEC-029，由 SR-05.C1 阻断）。"),
    "SR-06.C4": ("FAIL", "light", 0.5, "可见的天花板上没有吊扇的影子（代码里有影子层，但和吊扇一起落在天花板外侧）。"),
  },
}

SUMMARY = {
  "GT": "26 条全部通过（用 SwiftShader 渲染后画面完整）；门禁 G4 因外链 codepen 样式表和脚本不过（来源作品自带）。",
  "kimi-k3": "房间、墙面明暗、木地板、踢脚线、窗框和白光都对。窗是贴在墙上的平框，没有墙厚；扇叶画在竖直平面里像风车；吊扇挂在天花板最前端而不是纵深中部。",
  "qwen3.8-max": "页面脚本报错，整页黑屏，所有房间条件不成立，计 0 分。",
  "deepseek-v4-pro-0813": "房间只是画面中间一个小盒子，没有地板，天花板伸出墙外，踢脚线悬空；吊扇挂在天花板外面，只露出一片扇叶。墙面颜色和明暗、窗框和白光是对的。",
}
