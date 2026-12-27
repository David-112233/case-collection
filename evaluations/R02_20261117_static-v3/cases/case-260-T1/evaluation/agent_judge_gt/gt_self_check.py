"""Agent verdicts for the case-260 GT self-check (2026-12-27), no API.

User 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可" and, for this case, "冻结并做到 GT 自检". The GT run
(paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent) gave the captures, the gates and 9 program verdicts; the
other 50 conditions are judged here one by one against the frozen check text, from the 1280x900 page capture, the native 3x view
of the frame that the Judge would get, colour counts on that view and gt_geometry_model.py (an independent drawing of
what input.json describes: no difference from the capture beyond edge antialiasing).
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-01.C3": "页面上只有立方体框架和纯色背景，没有标题、文字、按钮、图案或地面。",
 "SR-02.C1": "由粗方杆搭成的镂空立体框架，一眼认得出是立方体。",
 "SR-02.C2": "朝上、朝左、朝右三种面都看得到，面积各占放大图的约 18%；看不到底面，是从斜上方看一个角。",
 "SR-02.C5": "同一方向的棱互相平行，各处杆子粗细相同；按无透视画出的几何模型与截图只差边缘抗锯齿。",
 "SR-02.C6": "六边形的六条边上各有一条方杆，中间断开不算缺。",
 "SR-02.C7": "从中心到六个角各有一条方杆；正上方那条的上端被“∧”形的两根挡住一段，不算缺。",
 "SR-02.C8": "外圈和中心之间有六块空当，都是背景色；放大图上六块面积在 25398–25546 像素之间，几乎一样大。",
 "SR-03.C1": "杆子相邻两个面一样宽，截面是正方形；几何模型按正方形截面画，与截图一致。",
 "SR-03.C2": "所有杆子粗细相同，竖杆在各处都是约 57 像素宽。",
 "SR-03.C3": "竖杆宽约 57 像素，框架总宽 362 像素，约 0.157，接近六分之一。",
 "SR-03.C4": "棱和角都是尖的，没有圆角。",
 "SR-03.C5": "没有描边。放大图上个别棱线有一像素的浅色细线，是渲染接缝，条件写明不扣分。",
 "SR-03.C6": "没有投影和阴影：放大图上 98.5% 的像素是背景和三种面的纯色，其余是边缘抗锯齿。",
 "SR-04.C1": "朝右的面为 rgb(255,99,71)，明亮的番茄红。",
 "SR-04.C2": "朝上的面为 rgb(204,79,57)，砖红色。",
 "SR-04.C3": "朝左的面为 rgb(153,59,43)，深红褐色。",
 "SR-04.C4": "七个零件里同向的面颜色完全相同，整个框架只有三种颜色。",
 "SR-04.C5": "三种面各是一种均匀的颜色，没有渐变或高光。",
 "SR-05.C1": "十二条方杆每条都断成两段。",
 "SR-05.C2": "十二处断口都在整条方杆的正中，与按正中断开画的几何模型一致。",
 "SR-05.C3": "断口两边的两段都对齐在同一条直线上。",
 "SR-05.C4": "竖杆断口处两段的棱端相距 13 像素，杆粗在竖直方向上为 32.7 像素，约五分之二；没有贯通的缝，只在两侧露出小三角形背景。",
 "SR-05.C5": "四处竖杆断口都是约 13 像素，其余八处与按同样宽度画的模型一致。",
 "SR-05.C6": "看得见的杆端都是平整的菱形投影（方形断面），与杆子垂直。",
 "SR-05.C7": "四处竖杆断口都能看到下段朝上的砖红色端面。",
 "SR-05.C8": "左上边、右下边、通向右上角和左下角的四处，都能看到右上段朝左的深红褐色端面。",
 "SR-05.C9": "右上边、左下边、通向左上角和右下角的四处，都能看到左上段朝右的番茄红端面。",
 "SR-05.C10": "四处竖杆断口都是上段的尖端压在下段端面上，盖住它的后半部分。",
 "SR-05.C11": "四处左下到右上方向的断口，都是左下段压住右上段的端面。",
 "SR-05.C12": "四处左上到右下方向的断口，都是右下段压住左上段的端面。",
 "SR-06.C1": "六个角上的零件各由三根短杆接成一体，没有错位。左上转角件的左侧面在 3 倍放大图上有一条约一像素的浅色竖线，1 倍截图上看不到，是渲染接缝。",
 "SR-06.C2": "正上方左右两根朝上的面连成一个“∧”形。",
 "SR-06.C3": "“∧”形下面左边露出番茄红、右边露出深红褐色的内侧面，在正中相接。",
 "SR-06.C4": "向下的短杆从两根下面露出来，上端被它们挡住。",
 "SR-06.C5": "向下的短杆能看到左侧深红褐色、右侧番茄红两个面。",
 "SR-06.C6": "正下方向上的短杆在最前面，左右两根靠近它的一端被它挡住。",
 "SR-06.C7": "竖杆左侧面与左边短杆的侧面连成一片深红褐色，右侧面与右边短杆的侧面连成一片番茄红，在正中竖棱相接。",
 "SR-06.C8": "左右两根短杆都露出砖红色的朝上的面，分在竖杆两边。",
 "SR-06.C9": "左上的两根朝上的面连成“<”形，右上的连成“>”形，尖角都朝外。",
 "SR-06.C10": "左上是一片深红褐色，右上是一片番茄红，伸向中心和向下的两根侧面连在一起；左上放大后的一像素细线不算接缝。",
 "SR-06.C11": "左上的上边短杆和竖杆在内侧露出番茄红侧面，右上的露出深红褐色侧面。",
 "SR-06.C12": "左下是一片“L”形的深红褐色，右下是一片左右相反的“L”形番茄红。",
 "SR-06.C13": "左下和右下的“L”形内侧，都能看到竖杆朝内的侧面和下边短杆朝上的面。",
 "SR-06.C14": "左下和右下伸向中心的短杆都在另外两根后面，靠近转角的一端被挡住。",
 "SR-07.C1": "正中只有一个零件，六根短杆在中心接成一体，没有分成前后两个角。",
 "SR-07.C2": "三根短杆的棱在框架正中 (640,470) 处汇到一点。",
 "SR-07.C3": "左上、右上、正下三根靠近中心的一端都被前面三根挡住。",
 "SR-07.C4": "向上和向下的两根都能看到左侧深红褐色、右侧番茄红两个面。",
 "SR-07.C5": "左下和右上的两根都能看到砖红色的朝上的面和番茄红的朝右的面。",
 "SR-07.C6": "右下和左上的两根都能看到砖红色的朝上的面和深红褐色的朝左的面。",
}

rows = json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
gates = json.loads((RUN / "gate_results.json").read_text(encoding="utf-8"))
budget = json.loads((RUN / "api_budget.json").read_text(encoding="utf-8"))
open_ids = [r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"]
assert set(open_ids) == set(PASS) and len(PASS) == len(open_ids), set(open_ids) ^ set(PASS)
assert not budget["attempts"]
ROOT = HERE.parents[5]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common"), str(HERE), str(HERE.parent / "preparation")]
import judge_notes  # noqa: E402
from build_light_plan import policy_notes  # noqa: E402
from gt_geometry_model import compare  # noqa: E402
geometry = compare()
assert geometry["beyond_edge_antialiasing_px"] == 0, geometry
# The text really sent to the Judge: the case notes are in, every other condition is unchanged.
rules = json.loads((HERE.parents[1] / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
notes = policy_notes(rules)
requests, with_note, wrong = judge_notes.check_run(RUN, rules, notes)
assert (requests, with_note, wrong) == (len(PASS), len(notes), []), (requests, with_note, wrong)
verdicts = [{"evidence_id": r["evidence_id"], "verdict": "PASS" if r["evidence_id"] in PASS else r["verdict"],
             "decided_by": "claude_agent" if r["evidence_id"] in PASS else "program",
             "reason": PASS.get(r["evidence_id"], r["reason"])} for r in rows]
out = {"case_id": "case-260", "subject": "GT", "date": "2026-12-27",
       "user_words": ["GT自检不需要调用接口，而是直接由你来评分即可", "冻结并做到 GT 自检"],
       "run": "paid_runs/GT (release_candidate_01), 0 API requests, 0 CNY",
       "judge_text_check": {"requests": requests, "with_note": with_note, "differ_from_rules": wrong},
       "geometry_model": geometry,
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"], out["judge_text_check"], geometry)
