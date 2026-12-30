"""The reviewer's verdicts for the case-272 GT self-check, no API.

User: "GT自检不需要调用接口，而是直接由你来评分即可" (2026-12-27) and, for this case, "冻结，做到 GT 自检停" (2026-12-28).
The program decides the measurable conditions; the other 100 were judged by looking at GT, one by one, against the check text in eval_rules.json.

    python agent_judge_gt/gt_self_check.py --preliminary    from preliminary/page_facts.json -> preliminary/gt_preliminary.json
    python agent_judge_gt/gt_self_check.py                  after capture_all.py: from paid_runs/GT -> gt_self_check.json

The reasons were first written from earlier GT screenshots (2026-12-28). On 2026-12-30 every one was judged again on the pictures in views/, taken by
the shared GitHub Actions workflow together with paid_runs/GT.
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE, RUN, PREPARATION, ROOT = HERE.parents[1], HERE.parent / "paid_runs/GT", HERE.parent / "preparation", HERE.parents[5]
SEEN = {
 "SR-01.C9": "三处云的边缘都是几十像素宽的渐隐，没有轮廓线。",
 "SR-01.C14": "页面上除墓碑的 RIP 外没有文字，也没有标题、说明或按钮。",
 "SR-02.C6": "月亮左上部有一个浅灰（239）圆斑，左半边比周围亮、右半边比周围暗，能看出是圆的。",
 "SR-02.C7": "圆斑直径约 165/720（4 倍图），是月亮直径的 0.23。",
 "SR-03.C4": "左段围栏和右段围栏脚下的地面都比山丘的大弧线高出一点，各形成一个平缓的小鼓包。",
 "SR-04.C3": "碑顶是圆弧。",
 "SR-04.C4": "碑身两侧向右倾，碑顶向右下斜，明显不端正。",
 "SR-04.C5": "碑面右后方有一条黑色窄边，上端随碑顶弯过来。",
 "SR-04.C6": "窄边和碑面之间有一条连续的细缝，透出紫色夜空。",
 "SR-04.C8": "R、I、P 的笔画末端都有衬线。",
 "SR-04.C9": "竖笔粗，与衬线、连接处的细笔对比明显，是粗体。",
 "SR-05.C4": "杆顶是一条从左上到右下的直斜边。",
 "SR-05.C12": "高塔左墙外贴着一个黑色小方盒，几根线的右端都到它的左侧。",
 "SR-05.C15": "左侧电线从横担处约 65 像素宽，到页面底部主要的几根收在 5 像素以内，最右一根离得稍远，整体越往下越靠拢。",
 "SR-05.C17": "右侧电线上有三个倒挂的蝙蝠剪影，细脚在上抓着线，带耳朵的头在下。",
 "SR-05.C20": "三只的翅膀都收在身体两侧，翅尖在头的两旁，没有张开。",
 "SR-05.C21": "三只的头下端左右各有一个小尖角。",
 "SR-06.C9": "左段四块和右段露出顶端的三块都是单向斜切，相邻的方向不同。",
 "SR-06.C11": "右段第一、第三块向左上歪，第二、第四块几乎竖直，倾斜程度不一。",
 "SR-06.C12": "两段围栏的板与板之间都透出蓝紫色夜空。",
 "SR-07.C4": "南瓜横宽竖矮，上下边缘有五个鼓起的弧，看得出瓜瓣。",
 "SR-07.C5": "顶上一根短瓜蒂，向右弯成小钩。",
 "SR-07.C6": "两只眼睛都是三角形。",
 "SR-07.C7": "两眼之间偏下有一个小三角形。",
 "SR-07.C8": "嘴很宽，两端向上翘。",
 "SR-07.C9": "嘴的上下沿有几个方形缺口，是方牙。",
 "SR-08.C1": "左段围栏后面有头骨、脊柱、肋骨、手和腿骨。",
 "SR-08.C2": "头骨、脊柱和肋骨都在左起第一、第二块竖板之间。",
 "SR-08.C3": "头骨顶约在 675 像素处，高过最高的板顶（约 690）。",
 "SR-08.C4": "上下两道横板盖住脖子、腰部，第二块竖板盖住头骨和肋骨的右边。",
 "SR-08.C5": "头骨上部是圆形，下部略收窄。",
 "SR-08.C6": "两个大圆眼眶透出紫色夜空，右边一个被第二块竖板挡住一小半。",
 "SR-08.C7": "眼眶下方有四颗圆头的牙连成一排。",
 "SR-08.C8": "两道横板之间能看到一根竖直的脊柱和五对左右的肋骨。",
 "SR-08.C9": "肋骨左侧有上臂和前臂的骨头，下方有分节的手指骨。",
 "SR-08.C10": "第二块竖板右边的下部露出一只手的几节指骨。",
 "SR-09.C1": "全部是正面平视的平面剪影，没有侧面和近大远小。",
 "SR-09.C2": "三面墙的顶边和侧边角度都不同，屋顶、窗框、窗棂略斜，没有一处是规整的横平竖直。",
 "SR-09.C4": "前屋屋顶完整，高塔的下部被它的两条斜边切掉。",
 "SR-09.C16": "三个屋顶和三面墙的左边都有一条向右渐隐的灰色微光。",
 "SR-09.C17": "右边缘没有看得见的微光；整栋房屋的放大图上，右边缘直接从黑色过渡到夜空；高塔右墙边最亮只有 13，几乎就是黑色。",
 "SR-10.C6": "圆窗被一竖一横两根黑条分成四格。",
 "SR-10.C9": "圆窗里两只幽灵左右相邻，中间约三分之一重叠。",
 "SR-10.C10": "两只都是很淡的灰白色，透得出玻璃的青蓝色，重叠处更亮一些。",
 "SR-10.C11": "两只都是圆头，身体从头往下像罩着一块布，没有四肢。",
 "SR-10.C12": "两只的下摆都是起伏的波浪形。",
 "SR-10.C13": "每只两个深色圆点；右边一只的左眼在重叠处，仍看得出来。",
 "SR-11.C3": "大门上部是半圆形的拱。",
 "SR-11.C4": "下部两侧都比拱宽出一些，并且向下张开。",
 "SR-11.C6": "一根黑色横条横贯大门，上面是拱，下面是门。",
 "SR-11.C7": "拱里有四根黑条，从底边中点散开，分成五格。",
 "SR-11.C8": "下部有三根黑色竖条，分成四格。",
 "SR-11.C9": "门的中间有一个怪人剪影，跨在中间两格。",
 "SR-11.C10": "后背拱起，头低着向前伸。",
 "SR-11.C11": "脸和下巴的轮廓在头的右侧，面朝右。",
 "SR-11.C12": "一只手臂在胸前向右抬起，手过了右边的竖条。",
 "SR-11.C13": "另一只手臂垂在身后左侧，手在左边竖条附近。",
 "SR-11.C14": "两只手的指尖都是细长的尖形。",
 "SR-11.C15": "大门左侧有一扇木板门，盖在前屋左墙脚前面。",
 "SR-11.C16": "门扇左端约 50 像素伸到左墙外，衬着蓝紫色夜空看得清楚。",
 "SR-11.C17": "伸出的一截有三块板，顶端高低不齐，板间有细缝。",
 "SR-12.C3": "三扇亮窗里的框格都是连续的纯黑，压在人影上。幽灵与窗棂重叠处窗棂由 0 变成 16–31 的暗灰，窗棂仍然完整，规则写明不因此判不满足。",
 "SR-12.C5": "两座塔的窗顶都是圆拱。",
 "SR-12.C6": "两座塔的窗都是下边比上边宽。",
 "SR-12.C7": "两座塔的窗都是一根竖窗棂、两根横窗棂，六格。",
 "SR-12.C8": "烟囱口上方和弯管口外各有一个小尖帽。",
 "SR-12.C9": "两个尖帽与管口之间都有一条细缝，透出夜空。",
 "SR-13.C7": "右塔窗里的怪人在竖窗棂右侧，占中间偏右。",
 "SR-13.C9": "额头、鼻子和下巴的轮廓都在头的左侧，面朝左。",
 "SR-13.C10": "头顶是一条略斜的平边。",
 "SR-13.C11": "头顶右侧和脑后有几个尖角，头发参差。",
 "SR-13.C12": "肩宽约占窗宽的一半，躯干一直宽到窗底。",
 "SR-13.C13": "手臂从肩向左平伸到窗的左边。",
 "SR-13.C14": "手腕处折下，手指朝左下方垂着。",
 "SR-14.C4": "烟囱从屋顶斜面先向右弯，再向上伸直。",
 "SR-14.C5": "烟囱尖帽的右上方有一小团烟，只有一团。",
 "SR-14.C6": "烟是灰白色，边缘渐隐，透得出后面的云。",
 "SR-14.C9": "高塔窗的中间有一个女巫剪影。",
 "SR-14.C10": "鼻子和下巴的轮廓在头的右侧，面朝右。",
 "SR-14.C11": "头上是帽檐很宽、斜戴着的尖帽，帽尖和右帽檐碰到窗的圆拱边。",
 "SR-14.C12": "鼻子是伸向右下的尖角。",
 "SR-14.C13": "腰以下是向左后方展开的长裙。",
 "SR-14.C14": "右手向右平伸到窗边，手里有一根横着的细线状的棍，左端从身后露出来。",
 "SR-14.C15": "裙下有两条细腿，脚都是尖头。",
 "SR-15.C3": "阳台上下各一道横条，中间由竖条连接。",
 "SR-15.C8": "竖条之间透出紫色夜空。",
 "SR-15.C11": "两眼、两耳左右对称，正面朝前。",
 "SR-15.C12": "两只尖耳朵向上竖起，略向外张。",
 "SR-15.C14": "身体左侧有一条细尾巴，向上弯起。",
 "SR-15.C15": "左耳、头、身体和尾巴的左边有很细的深灰色光，右边没有。",
 "SR-16.C2": "粗管从屋顶斜边向左伸出，再向左上弯起，像钩子。",
 "SR-16.C3": "尖帽朝左上方歪倒。",
 "SR-16.C6": "身体是一个胖椭圆，头和身体连成一体，没有脖子。",
 "SR-16.C7": "头顶左右各有一只尖耳朵。",
 "SR-16.C8": "两耳之间是向下凹的弧线。",
 "SR-16.C9": "身体两侧各鼓出一条贴着身体的窄边，是收拢的翅膀。",
 "SR-16.C10": "两只小脚各有几个圆头的爪，搭在弯管上。",
 "SR-16.C13": "两只眼睛里都有黑色瞳孔。",
 "SR-16.C14": "两个瞳孔的上方都有白色高光。",
 "SR-16.C17": "嘴的上沿有两颗白色尖牙。",
}


def conditions(rules):
    return {r["id"] + "." + c["id"]: c for r in rules["static_requirements"] + rules["dynamic_requirements"] for c in r["mandatory_evidence"]}


def summary(rows):
    return {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in rows).items()}


def main():
    sys.path[:0] = [str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common"), str(PREPARATION)]
    rules = json.loads((CASE / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
    known = conditions(rules)
    head = {"case_id": "case-272", "subject": "GT", "user_words": ["GT自检不需要调用接口，而是直接由你来评分即可", "冻结，做到 GT 自检停"], "api_requests": 0, "cost_cny": 0}
    if "--preliminary" in sys.argv[1:]:
        import case_program_proofs as proofs
        facts = json.loads((HERE / "preliminary/page_facts.json").read_text(encoding="utf-8"))
        decided = {e: proofs.decide_row(e, facts) for e in known if e in proofs.PROGRAM_IDS}
        decided = {e: v for e, v in decided.items() if v}
        assert set(decided) | set(SEEN) == set(known) and not set(decided) & set(SEEN), (set(known) - set(decided) - set(SEEN), set(decided) & set(SEEN))
        rows = [{"evidence_id": e, "verdict": decided[e][0] if e in decided else "PASS", "decided_by": "program" if e in decided else "claude_agent", "reason": decided[e][1] if e in decided else SEEN[e]} for e in known]
        out = {**head, "status": "PRELIMINARY: not the GT run; gates and captures are still missing", "counts": summary(rows), "verdicts": rows}
        path = HERE / "preliminary/gt_preliminary.json"
    else:
        import judge_notes
        from build_light_plan import policy_notes
        load = lambda name: json.loads((RUN / name).read_text(encoding="utf-8"))
        run_rows, gates, budget = load("evidence_verdicts.json"), load("gate_results.json"), load("api_budget.json")
        left = {r["evidence_id"] for r in run_rows if r["verdict"] == "UNRESOLVED"}
        assert left == set(SEEN), ("open in the run and without a reason here, or the other way round", left ^ set(SEEN))
        assert not budget["attempts"], "the GT run must not have sent anything"
        requests, noted, wrong = judge_notes.check_run(RUN, rules, policy_notes(rules))
        assert requests == len(SEEN) and not wrong, (requests, wrong)
        rows = [{"evidence_id": r["evidence_id"], "verdict": "PASS" if r["evidence_id"] in SEEN else r["verdict"], "decided_by": "claude_agent" if r["evidence_id"] in SEEN else "program",
                 "reason": SEEN.get(r["evidence_id"], r["reason"])} for r in run_rows]
        out = {**head, "run": "paid_runs/GT, release_candidate_01", "judge_text_check": {"requests": requests, "with_note": noted, "differ_from_rules": wrong},
               "gates": {g["gate_id"]: g["verdict"] for g in gates}, "counts": summary(rows), "verdicts": rows}
        path = HERE / "gt_self_check.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(path.name, out["counts"], out.get("gates", ""), out.get("judge_text_check", ""))


if __name__ == "__main__":
    main()
