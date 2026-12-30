"""Agent verdicts for the case-266 GT self-check (2026-12-30), no API.

User 2026-12-28: "冻结，做到 GT 自检停"; user 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可". The GT run
(paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent) was made on GitHub Actions, as the user agreed on
2026-12-30. It gave the captures, the gates and the program verdicts; the other conditions are judged here one by one
against the frozen check text, from the 1280x900 captures (paid_runs/GT/collection-01), the enlarged images of the
switches and of the card (preparation/light_plan/future_crops) and pixel measurements in them.
Lengths are CSS pixels at 1280x900. Running: python agent_judge_gt/gt_self_check.py -> agent_judge_gt/gt_self_check.json
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-01.C2": "整页只有左边八行开关和右边一张汉堡卡片，没有标题、说明、按钮或别的图形。",
 "SR-03.C5": "放大图上配料名的笔画有粗细变化，字脚清楚，是衬线字体。",
 "SR-04.C2": "放大图上底槽两端都是完整的半圆，48×24 像素。",
 "SR-04.C4": "滑块 24×16 像素，宽大于高，四角是大圆角。",
 "SR-05.C1": "汉堡后面是一张 284×251 像素的圆角长方形卡片，汉堡四边离边框都有约 40 像素。",
 "SR-05.C2": "放大图上四个角的圆弧大小一样，半径约 16 到 18 像素。",
 "SR-05.C4": "卡片空白处取样都是 rgb(27,27,27)，没有渐变和纹理；紧贴汉堡处略暗 2 到 3 级，是配料自己的投影，看不出来。",
 "SR-05.C7": "卡片外的背景由 45 渐变到 33 左右再回到 45，边缘柔和，是黑色投影。",
 "SR-05.C8": "离卡片同样距离处，右边和下边的灰度是 33，左边和上边是 41，右下明显更重。",
 "SR-07.C1": "卡片里是一个由上下面包和中间多层横条叠成的汉堡，各层分得清。",
 "SR-07.C2": "各层都是正面平视的横条，没有斜面、顶面或透视。",
 "SR-07.C3": "芝士、两层肉饼、番茄、下层面包的左右端都和上层面包对齐，宽 200 像素。",
 "SR-07.C5": "放大图上数得出两层肉饼、两层生菜。",
 "SR-07.C6": "上下面包、芝士、番茄、酸黄瓜各一层，没有缺少或多出。",
 "SR-07.C7": "从上到下是面包、芝士、肉饼、生菜、肉饼、生菜、番茄、酸黄瓜、面包，与要求一致。",
 "SR-07.C8": "两层肉饼和番茄的左右两端都是圆头。",
 "SR-08.C1": "上层面包向上拱起，两个上角的圆弧从顶部一直弯到接近底边，中间有一段平顶，规则写明长短不限。",
 "SR-08.C2": "下层面包的两个下角是大圆弧，几乎占满它的高度，圆弧朝下。",
 "SR-08.C3": "两层面包朝配料的边都是平直的，角上只有很小的圆角；上层的下沿在关掉芝士的截图里看得完整。",
 "SR-08.C4": "上层面包高 60 像素，汉堡高 167 像素，占 36%；露出部分占 33%。",
 "SR-08.C5": "下层面包 30 像素，上层 60 像素，正好一半。",
 "SR-08.C6": "两层面包中部约 rgb(221,161,86)，是金棕色。",
 "SR-08.C7": "两层面包的上沿约 rgb(189,133,61)，中部约 rgb(221,161,86)，上沿略暗。",
 "SR-08.C8": "面包上有奶白色的小圆点；靠上沿的几粒因面包上沿的阴影略暗，仍是奶白色。",
 "SR-08.C9": "放大图上逐粒计数，上层 17 粒，下层 18 粒。",
 "SR-08.C10": "芝麻直径都约 3 像素，看不出大小差别。",
 "SR-08.C11": "芝麻从左到右、从上到下散开，没有两粒相连；上层左下和下层两个下角较空，但不是只集中在一小块。",
 "SR-09.C1": "肉饼 24 像素，是上层面包的五分之二，比其他配料都厚。",
 "SR-09.C2": "肉饼中间约 rgb(125,78,45)，是深棕色；两端更暗，规则写明属于正常。",
 "SR-09.C3": "两层肉饼都从中间的 rgb(125,78,45) 渐渐变到两端的 rgb(65,41,22) 左右。",
 "SR-09.C4": "两层肉饼上都有等宽等距、互相平行的深色斜纹。",
 "SR-09.C5": "斜纹从左下斜向右上，约 45 度。",
 "SR-10.C1": "生菜露出约 2 到 7 像素，肉饼 24 像素，明显更薄。",
 "SR-10.C2": "生菜两端比肉饼各缩进约 2 像素。",
 "SR-10.C3": "上边缘有四个尖起，尖起之间凹下，是锯齿形。",
 "SR-10.C4": "两层生菜的下边缘都是直线，只有两端顺着圆角收起。",
 "SR-10.C5": "尖起处画在肉饼的斜纹上面，盖住肉饼下沿；凹下处有一点暗缝，规则写明属于正常。",
 "SR-10.C6": "生菜约 rgb(43,188,104) 到 rgb(38,172,95)，是鲜绿色。",
 "SR-11.C1": "芝士上面盖住上层面包的下沿和两个小圆角，下面盖住肉饼的上沿。",
 "SR-11.C2": "芝士露出约 8 到 10 像素，肉饼 24 像素，约四成。",
 "SR-11.C3": "芝士的上边缘是一条水平直线，只有两端是圆角。",
 "SR-11.C4": "芝士的下边缘有约 2 像素的起伏，没有盖住大块肉饼。",
 "SR-11.C5": "芝士中部约 rgb(241,195,15)，是明亮的黄色。",
 "SR-11.C6": "芝士上沿约 rgb(223,143,17)，偏橙，往下变成黄色。",
 "SR-12.C1": "番茄 12 像素，肉饼 24 像素，正好一半。",
 "SR-12.C2": "番茄约 rgb(231,95,81)，是偏粉的红色，不是橙色或深红。",
 "SR-12.C3": "番茄正中约 rgb(237,116,102)，两边约 rgb(231,95,81)，中间一段更浅更亮。",
 "SR-13.C1": "酸黄瓜画在番茄前面，盖住番茄中间的下沿。",
 "SR-13.C2": "酸黄瓜的下部到下层面包的上沿为止，被面包挡住，中间没有缝。",
 "SR-13.C3": "酸黄瓜宽 180 像素，番茄 200 像素，两端各缩进 10 像素。",
 "SR-13.C4": "酸黄瓜的上边缘有几处浅浅的起伏。",
 "SR-13.C5": "两端先竖直很短一段，再向内斜着收窄，左右对称。",
 "SR-13.C6": "酸黄瓜两端以外，番茄和下层面包之间各露出一小段近黑色的卡片底色。",
 "SR-13.C7": "酸黄瓜约 rgb(54,124,86) 到 rgb(48,111,77)，是深绿色。",
 "DR-03.C1": "点 Patty 两层肉饼都消失，点 Lettuce 两层生菜都消失，点 Ketchup 两层番茄酱一起出现。",
 "DR-03.C2": "点 Onion、Mustard 后各出现对应的一层，点 Cheese、Tomato、Pickles 后各少了对应的一层。",
 "DR-03.C3": "八张单击截图里，其余配料都没有增减。关掉肉饼后两层生菜错开约 4 像素、几乎叠成一层，按补充说明属于正常。",
 "DR-03.C4": "全部关闭时只剩上下两层面包，都在。",
 "DR-03.C5": "默认状态看不到灰白色、鲜红色细条或带橙纹的黄色细条，洋葱、番茄酱、芥末酱都没有。",
 "DR-04.C1": "全部打开时，洋葱、两层番茄酱、芥末酱的左右端都和面包对齐。",
 "DR-04.C2": "番茄酱和芥末酱两端是圆头；洋葱和上面一层番茄酱被盖住的部分不计，露出的角是圆的。",
 "DR-04.C3": "番茄酱和芥末酱都是 8 像素，肉饼 24 像素，正好三分之一。",
 "DR-05.C1": "洋葱紧接在上层面包下面，在芝士上面。",
 "DR-05.C2": "芝士画在洋葱前面，盖住洋葱的下沿。",
 "DR-05.C3": "洋葱露出约 7 像素，肉饼 24 像素，明显更薄，也不是一条线。",
 "DR-05.C4": "洋葱取样都是没有色彩的灰，从 99 到 214，是银灰色。",
 "DR-05.C5": "洋葱由一排深浅相间的灰色斜纹组成。",
 "DR-05.C6": "洋葱的斜纹从左上斜向右下，约 45 度，与肉饼的方向相反。",
 "DR-06.C1": "上面一层番茄酱在上层肉饼和它下面的生菜之间。",
 "DR-06.C2": "下面一层番茄酱紧贴在番茄上面。",
 "DR-06.C3": "生菜的尖起处盖住上面一层番茄酱的下沿。",
 "DR-06.C4": "番茄酱下部约 rgb(212,50,50)，是鲜红色，上沿有一点浅色高光。",
 "DR-07.C1": "芥末酱只有一层，在下面一层生菜和下面那层番茄酱之间。",
 "DR-07.C2": "芥末酱约 rgb(242,196,36)，是黄色。",
 "DR-07.C3": "芥末酱上有偏橙的斜纹，约 rgb(243,167,38)，与黄色之间柔和过渡，没有锐利的边。",
 "DR-08.C1": "几种组合里各层的先后顺序都不变；芝士关掉再打开后，回到洋葱下面、肉饼上面。",
 "DR-08.C2": "关掉的配料原处没有留空位；全部关闭时两层面包直接贴在一起。",
 "DR-08.C3": "打开洋葱、芥末酱、番茄酱后，上下的层让开，汉堡变高；芝士只盖住相邻层的边沿，是要求里写的。",
}


def main():
    rules = json.loads((HERE.parents[1] / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
    order = [r["id"] + "." + c["id"] for r in rules["static_requirements"] + rules["dynamic_requirements"] for c in r["mandatory_evidence"]]
    rows = {r["evidence_id"]: r for r in json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))}
    budget = json.loads((RUN / "api_budget.json").read_text(encoding="utf-8"))
    gates = {g["gate_id"]: g["verdict"] for g in json.loads((RUN / "gate_results.json").read_text(encoding="utf-8"))}
    assert set(rows) == set(order) and len(order) == 132
    assert not budget["attempts"], "the GT run must not reach the API"
    opened = [e for e in order if rows[e]["verdict"] == "UNRESOLVED"]
    missing, extra = sorted(set(opened) - set(PASS)), sorted(set(PASS) - set(opened))
    assert not missing and not extra, (missing, extra)
    out = []
    for e in order:
        by_agent = e in PASS
        out.append({"evidence_id": e, "verdict": "PASS" if by_agent else rows[e]["verdict"], "decided_by": "agent" if by_agent else "program",
                    "reason": PASS[e] if by_agent else rows[e]["reason"]})
    result = {"case_id": "case-266", "subject": "GT", "run": "evaluation/paid_runs/GT", "release": "evaluation/runtime/release_candidate_01.json",
              "api_requests": 0, "cost_cny": 0, "gates": gates, "counts": dict(Counter(r["verdict"] for r in out)),
              "decided_by": dict(Counter(r["decided_by"] for r in out)), "verdicts": out}
    (HERE / "gt_self_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(result["counts"], result["decided_by"], gates)


if __name__ == "__main__":
    main()
