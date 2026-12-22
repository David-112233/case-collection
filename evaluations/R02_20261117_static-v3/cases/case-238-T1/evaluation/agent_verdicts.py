"""Claude's per-condition verdicts for case-238 (manual_v2), agent-judged run 2026-12-22.

Every condition not listed for a subject is PASS. Each entry: (verdict, band, deduction, reason). Bands follow DEC-038/049:
light 0.25-0.75, medium 0.75-1.25, severe 1.25-1.75. Evidence read: evaluation/agent_judge_01/<subject>/ (screenshots,
2x/4x crops made from them, facts.json) and the output source. No Judge API call was made (user 2026-12-22).
"""
GATES = {s: {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "PASS", "G5": "PASS"} for s in ("GT", "kimi-k3", "qwen3.8-max", "deepseek-v4-pro-0813")}
GATE_NOTES = {"kimi-k3": "外链 Google Fonts 样式表（Caveat），属允许的字体样式表；内嵌 SVG 一个（forbidden 为空，允许）。",
              "qwen3.8-max": "外链 Google Fonts 样式表（Caveat），属允许的字体样式表；内嵌 SVG 两个。",
              "deepseek-v4-pro-0813": "无外部资源。"}

VERDICTS = {
  "GT": {},
  "kimi-k3": {
    "SR-06.C1": ("FAIL", "light", 0.5, "梯形磁头区上窄下宽、居中、明显窄于外壳，但底边与外壳下沿齐平（y≈336），没有伸出外壳下沿。只错一项。"),
    "SR-07.C1": ("FAIL", "light", 0.25, "表头右侧写成“Side B”在前、黑底方块“B”在后（右对齐），与左侧“方块 A + Side A”的顺序相反；input 写的是“方块“B”和“Side B””。B 组在右半边、粗横线都对。"),
  },
  "qwen3.8-max": {
    "SR-07.C3": ("FAIL", "light", 0.75, "右栏一行写完“Any text — Not just song names”，超出卡片右缘（卡片 x≈981），末尾被截成“nar”，“names”看不全。"),
    "SR-07.C5": ("FAIL", "light", 0.5, "左右两栏文字紧贴表头下的第一行开始写（“Demo —”“Any text …”都在第一行），没有空出第一行；文字落在横线上是对的。"),
  },
  "deepseek-v4-pro-0813": {
    "SR-05.C2": ("FAIL", "light", 0.5, "长条整条落在深灰色区内（深灰从 y≈125 开始，长条 y≈140–180），没有压在白色与深灰色的交界处；水平居中是对的。条纹因此只在长条上方、不在两侧，按同一事实不在 SR-05.C3 重复扣。"),
    "SR-05.C4": ("FAIL", "light", 0.5, "两个卷轴孔是同心圆环（白—灰—深灰点），看不出孔里的一圈小齿；两孔等大、对称是对的。两孔同错，取轻档中段。"),
    "SR-05.C6": ("FAIL", "light", 0.75, "窗里是一条深灰色胶囊形，左端有一小块浅色高光，看不出左边一大卷、右边一薄卷的磁带。"),
    "SR-06.C1": ("FAIL", "medium", 0.9, "磁头区画成外壳下沿下面的一块圆角小凸台（上方一条横线），两侧向下内收，是上宽下窄，不是上窄下宽的梯形；居中、伸出下沿是对的。形状与方向两项错。"),
    "SR-07.C4": ("FAIL", "light", 0.5, "圆点列在中线附近、每行一个，但一直排出卡片底边之外（卡片底 y≈279，圆点到 y≈300，横线到 y≈313），卡片内容溢出。横线溢出是同一事实，不在 SR-08.C1 重复扣。"),
    "SR-09.C5": ("UNRESOLVED", None, 0, "字体栈是 'Caveat'、'Segoe Print'、'Bradley Hand'、cursive 等手写体，但没有引入任何网络字体；云端容器没有这些系统字体，回退成衬线体显示。在装有 Segoe Print 的 Windows 上会显示手写体。属环境差异，按口径记未决，待本地复核。"),
  },
}

SUMMARY = {
  "GT": "32 条全部通过（云端渲染，Gochi Hand 字体已加载）。",
  "kimi-k3": "整体最接近：磁带和歌单卡等大并排、条纹以逐渐变暗的细线过渡。磁头区没有伸出下沿；表头右侧把方块 B 放在了“Side B”后面。",
  "qwen3.8-max": "磁带部分全对。歌单卡右栏一行写不下，末尾被卡片截掉；文字从第一行就开始写。",
  "deepseek-v4-pro-0813": "长条放进了深灰区、窗里看不出两卷磁带、卷轴孔没有小齿、磁头区形状反了，歌单卡内容溢出卡片底边。没有引入网络字体，云端显示为衬线体（未决）。",
}
