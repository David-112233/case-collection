"""Claude's per-condition verdicts for case-241 (manual_v2), agent-judged run 2026-12-22.

Every condition not listed for a subject is PASS. Each entry: (verdict, band, deduction, reason). Bands: light 0.25-0.75,
medium 0.75-1.25, severe 1.25-1.75. Evidence: evaluation/agent_judge_01/<subject>/ (full-page screenshot at 1280x800,
crops and pixel columns made from it, facts.json) and the output source. No Judge API call (user 2026-12-22).
Centring rule applied the same way to all subjects: the circles' bounding box may sit up to 3% of the viewport width
(38px) off centre.
"""
GATES = {s: {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "PASS", "G5": "PASS"} for s in ("GT", "kimi-k3", "qwen3.8-max", "deepseek-v4-pro-0813")}
GATE_NOTES = {s: "无外部资源。" for s in ("GT", "kimi-k3", "qwen3.8-max", "deepseek-v4-pro-0813")}

VERDICTS = {
  "GT": {},
  "kimi-k3": {
    "SR-03.C3": ("FAIL", "light", 0.75, "四个圆环的白色圆面是平的：沿圆心竖线取色，色环内侧直接是 252–255 的白，看不出内阴影（GT 同位置从 202 渐变到 255）。CSS 写了 inset 阴影，但被白色圆面盖住，画面上没有凹下去的效果。"),
    "SR-04.C4": ("FAIL", "light", 0.5, "1、2、5 的文字块在下方、3、4、6 在上方，方向对；但 3、4、6 的正文压在各自圆圈的上半部分上（例如 3 的正文到 y≈160，圆环顶在 y≈120），5 的标签也压在色环下沿，文字块没有让开圆圈。"),
    "SR-05.C1": ("FAIL", "medium", 1.0, "六个标签都是带边框的方框加一个三角尖，但尖角的位置全部反了：1、2、5 的尖角在右端朝右，3、4、6 在左端朝左。"),
    "SR-05.C2": ("FAIL", "light", 0.75, "每个标签旁只有一小段 L 形短线，既没有从尖角拐出，也没有竖着连到圆圈旁边（例如圆圈 1 下方的短线只有约 20px）。六条都不成立。"),
  },
  "qwen3.8-max": {
    "SR-01.C2": ("FAIL", "light", 0.25, "六个圆圈的包围盒 x≈140–1040，左边留白 140、右边 240，整体偏左约 50px，超过 3% 的容差。"),
    "SR-04.C5": ("FAIL", "light", 0.5, "1、2、5 的文字块左对齐是对的；3、4、6 的文字块也是左对齐（各行左端对齐），应为右对齐。三块错。"),
    "SR-05.C1": ("FAIL", "medium", 1.0, "标签是带一端尖角的箭头框，但尖角位置全部反了：1、2、5 的尖角在右端，3、4、6 在左端。折线因此接在标签的另一端，按同一事实不在 SR-05.C2 重复扣。"),
  },
  "deepseek-v4-pro-0813": {
    "SR-03.C3": ("FAIL", "light", 0.5, "圆环内侧的内阴影非常淡（色环内侧最暗只到 244，GT 为 202），几乎看不出凹下去的圆盘效果。"),
    "SR-03.C4": ("FAIL", "light", 0.5, "1 是灰蓝，6 是鲜亮的青色，但 2–5 是越来越浅的淡蓝（5 最淡、发白），不是逐渐变得更鲜亮、更青。"),
    "SR-04.C4": ("FAIL", "medium", 1.0, "文字块的上下位置对，但多处压在圆圈上：6 的正文整段叠在圆环上，编号 6 被文字盖住；5 的标题“5 Location”压在编号 5 上；3、4 的正文压在圆圈上沿。读起来受影响。编号被遮是同一事实，不在 SR-03.C1 重复扣。"),
    "SR-05.C1": ("FAIL", "medium", 1.0, "标题上下有两条与圆圈同色的细线，但两端都是平的，没有收成尖角，不是箭头形标签。六个都没有。"),
    "SR-05.C2": ("FAIL", "light", 0.5, "只有标签旁几段很短的竖线（约 20px），没有从尖角拐出的横线，也看不出连到对应圆圈。"),
  },
}

SUMMARY = {
  "GT": "24 条全部通过（页面比视口高，按整页图判）。",
  "kimi-k3": "排列、大小、颜色渐变、小圆点都对。圆环没有内阴影；3、4、6 的文字压在圆圈上；标签尖角全部放反；连线只有短短一截。",
  "qwen3.8-max": "排列、内阴影、颜色、小圆点都对。整体偏左约 50px；3、4、6 的文字没有右对齐；标签尖角全部放反。",
  "deepseek-v4-pro-0813": "排列与大小对，但文字块大面积压在圆圈上（6、5 的编号被盖住）；标签没有尖角；2–5 的颜色发淡而不是越来越青；连线很短。",
}
