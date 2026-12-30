"""Agent verdicts for the case-269 GT self-check, judged again on 2026-12-30 from GitHub Actions captures, no API.

This replaces the result of 2026-12-28, whose pictures came from a browser started in the cloud container's shell.

User 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可" and, for this case 2026-12-28, "冻结，做到 GT 自检停". The GT run
(paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent) gave the captures, the gates and 12 program verdicts;
the other 89 conditions are judged here one by one against the frozen check text, from the 1280x900 page capture, the
native 4x view of the picture that the Judge would get, and measurements: gt_measure.py reads the saved 4x view, and
gt_measurements_actions.json holds the 10x reading made on the Actions machine. This script opens no browser.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-01.C2": "页面上只有这一幅插画，插画外全是空白，没有标题、文字、按钮或别的图。",
 "SR-01.C4": "四个角都是同样的圆角，半径 30 像素，是边长的十分之一；底部两角的海水也沿圆角裁掉。",
 "SR-01.C5": "天空和海水都铺到画面边缘，没有空白边；海浪没有伸到画面外。",
 "SR-01.C12": "三层海浪和船的各个色块都是单一颜色：放大图上只有黑、白、鲜红和三种蓝，其余是天空渐变和边缘抗锯齿。",
 "SR-01.C13": "海浪和船都没有轮廓线，色块直接相接。",
 "SR-02.C5": "天空里什么都没画，只有渐变。",
 "SR-03.C1": "三层浪，三种蓝色分得很清楚。",
 "SR-03.C2": "深蓝的中层盖住偏紫的远层，藏青的近层盖住中层，都不透明。",
 "SR-03.C3": "中层和近层从左边一直铺到右边；远层在船头左侧和船尾右侧都铺到画面边缘，中间被船挡住。",
 "SR-03.C4": "远层浪峰在 173/300，约 0.58，接近五分之三，上面都是天空。",
 "SR-03.C5": "中层浪峰约在 185/300，比远层低约 12 像素，中间露出一条远层。",
 "SR-03.C6": "近层浪峰约在 217/300，约 0.72，接近十分之七。",
 "SR-03.C7": "远层为 rgb(80,80,223)，偏紫的亮蓝色。",
 "SR-03.C8": "中层为 rgb(41,41,168)，深蓝色，明显是蓝的。",
 "SR-03.C9": "近层为 rgb(17,17,78)，接近黑色的藏青色。",
 "SR-03.C10": "三层都是下凹的圆弧，浪谷圆润，相邻两段接成朝上的尖峰；远层尖峰顶端约 2 像素的小平头按条件不算。",
 "SR-03.C11": "同层圆弧等宽：中层都是 60 像素，近层都是 120 像素，远层露出的都是 30 像素。",
 "SR-03.C12": "每层的浪峰都在同一条水平线上。",
 "SR-04.C1": "远层圆弧宽约 30 像素，是画面的十分之一。",
 "SR-04.C2": "中层圆弧宽 60 像素，是画面的五分之一。",
 "SR-04.C3": "近层圆弧宽 120 像素，是画面的五分之二。",
 "SR-04.C4": "近层两个浪峰在左右 105 和 225 像素处，中间是一个完整的浪谷。",
 "SR-04.C5": "近层圆弧的深宽比约 0.22，远层约 0.33，中层约 0.37，近层明显更平缓。",
 "SR-04.C6": "近层浪谷以下是一整片藏青色，一直到画面底边。",
 "SR-05.C1": "一艘轮船，一眼能认出。",
 "SR-05.C2": "船的中心在画面左起 48% 处，两边都留有海面。",
 "SR-05.C3": "船长 210 像素，是画面宽度的 0.70。",
 "SR-05.C4": "从烟囱顶到露出的船底 90 像素，是画面高度的 0.30。",
 "SR-05.C5": "正侧面的平面图形，没有甲板顶面，也没有透视。",
 "SR-05.C6": "尖的船头在左边，朝左。",
 "SR-05.C7": "远层的浪被船身挡住，只在船头左侧和船尾右侧露出来。",
 "SR-05.C8": "中层的浪画在船身前面，盖住船底。",
 "SR-05.C9": "露出的船底最低在 207，近层浪峰在约 217，中间隔着中层，没有碰到船。",
 "SR-06.C1": "两根烟囱。",
 "SR-06.C2": "两根的底边都贴着白色船舱的顶边。",
 "SR-06.C3": "两根合起来的底部在 120 到 174 像素之间，舱顶在 95 到 185 之间，在中间稍偏船尾。",
 "SR-06.C4": "间距 6 像素，烟囱宽 24 像素，正好四分之一。",
 "SR-06.C5": "两根的高、宽、倾斜和配色完全相同。",
 "SR-06.C6": "高 35 像素，宽 24 像素，约 1.46 倍。",
 "SR-06.C7": "烟囱高 35 像素，船舱高 25 像素。",
 "SR-06.C8": "两根都是平行四边形，顶边水平，两侧平行。",
 "SR-06.C9": "两根的上端都偏向右边，也就是船尾一侧。",
 "SR-06.C10": "倾斜约 12 度，只是稍微倾斜。",
 "SR-06.C11": "两根的顶部都是 rgb(255,0,0) 鲜红色。",
 "SR-06.C12": "红色以下都是黑色。",
 "SR-06.C13": "红色高 15 像素，占 35 像素的 0.43，将近一半。",
 "SR-06.C14": "红黑分界线是水平的。",
 "SR-07.C1": "黑色船身上面有一层船舱，底边紧贴船身。",
 "SR-07.C2": "船舱为纯白色。",
 "SR-07.C3": "船舱长 130 像素（底边），是船长的 0.62。",
 "SR-07.C4": "船舱后面留出 44 像素的船身，是船长的 0.21。",
 "SR-07.C5": "上窄下宽的梯形；前下角被船头挡住，按条件不算。",
 "SR-07.C6": "前后两侧倾斜的程度相同（每高 25 像素向内收 20 像素）。",
 "SR-08.C1": "三个舷窗。",
 "SR-08.C2": "三个在 126 到 167 像素之间，处在船舱中段。",
 "SR-08.C3": "三个在同一条水平线上。",
 "SR-08.C4": "舷窗中心在 165，船舱在 152 到 177 之间，正好居中。",
 "SR-08.C5": "三个直径都是 8 像素。",
 "SR-08.C6": "直径 8 像素，舱高 25 像素，约三分之一。",
 "SR-08.C7": "两处间隔分别约 9 和 8 像素，看上去一样。",
 "SR-08.C8": "间隔约 8 到 9 像素，与直径 8 像素相当。",
 "SR-08.C9": "三个都是正圆。",
 "SR-08.C10": "三个都是实心黑色。",
 "SR-09.C1": "船舱靠船头一端有一个驾驶室窗。",
 "SR-09.C2": "窗在 158 到 164 之间，船舱在 152 到 177 之间，在上半部分。",
 "SR-09.C3": "窗的前端贴着船舱前侧斜边，左上角稍微伸出约 2 像素，按条件可以。",
 "SR-09.C4": "横向细长条，长 18 像素，高 6 像素，3 倍。",
 "SR-09.C5": "高 6 像素，舱高 25 像素，约四分之一。",
 "SR-09.C6": "两端都是斜的，上端偏向船尾，与船舱前侧斜边同向。",
 "SR-09.C7": "窗为黑色。",
 "SR-10.C1": "船舱下面的船身从船头连续到船尾。",
 "SR-10.C2": "除红色饰带外都是黑色。",
 "SR-10.C3": "最前端是上面的尖角，前缘向后下方斜着收进水里。",
 "SR-10.C4": "前缘每下降 55 像素后退 60 像素，约 43 度，接近 45 度。",
 "SR-10.C5": "船尾的边缘是竖直的。",
 "SR-10.C6": "船头一段的顶边在 168，后段在 176，高出 8 像素，看得清。",
 "SR-10.C7": "高出的一段长 60 像素，是船长的 0.29。",
 "SR-10.C8": "两段的顶边都是水平的。",
 "SR-10.C9": "后端用约 45 度的一小段斜线降到后段的高度。",
 "SR-10.C10": "船头高出的一段盖住了船舱的前下角。",
 "SR-11.C1": "一条红色饰带，从船头前缘到船尾。",
 "SR-11.C2": "前后两段的下边缘都在 197，是一条水平线。",
 "SR-11.C3": "饰带为 rgb(255,0,0)，与烟囱顶部相同。",
 "SR-11.C4": "船头一段粗 12 像素，后段 6 像素，正好 2 倍。",
 "SR-11.C5": "变细处的上边缘是一小段斜线，从左上斜到右下，与船头顶边后端的斜线同向。",
 "SR-11.C6": "饰带上面的黑色在船头约 17 像素、后段约 14 像素，都比饰带宽。",
 "SR-11.C7": "三个浪谷里都露出饰带下面弧形的黑色船底。",
 "SR-11.C8": "浪峰伸到饰带的上边缘附近，把饰带隔断，没有整条盖住。",
 "SR-11.C9": "饰带被三个浪峰隔成四段。",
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
from gt_measure import measure_view  # noqa: E402
measured = measure_view()     # asserts the ranges input.json states
actions = json.loads((HERE / "gt_measurements_actions.json").read_text(encoding="utf-8"))["measured"]
for a, b in [*zip(measured["arc_width"].values(), actions["arc_width"].values()), *zip(measured["window"], actions["window"]),
             (measured["ship_length_share"], actions["ship_length_share"]), (measured["stripe_height"]["bow"], actions["stripe_height"]["bow"])]:
    assert abs(a - b) < .5, (a, b)
machine = json.loads((HERE.parent / "preparation/evaluation_policy_cloud.json").read_text(encoding="utf-8"))
# The text really sent to the Judge: the case notes are in, every other condition is unchanged.
rules = json.loads((HERE.parents[1] / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
notes = {k: v for k, v in policy_notes(rules).items() if k in PASS}      # the others were decided by the program
requests, with_note, wrong = judge_notes.check_run(RUN, rules, notes)
assert (requests, with_note, wrong) == (len(PASS), len(notes), []), (requests, with_note, wrong)
verdicts = [{"evidence_id": r["evidence_id"], "verdict": "PASS" if r["evidence_id"] in PASS else r["verdict"],
             "decided_by": "claude_agent" if r["evidence_id"] in PASS else "program",
             "reason": PASS.get(r["evidence_id"], r["reason"])} for r in rows]
out = {"case_id": "case-269", "subject": "GT", "date": "2026-12-30", "replaces": "2026-12-28 (local browser captures)",
       "user_words": ["GT自检不需要调用接口，而是直接由你来评分即可", "冻结，做到 GT 自检停", "都是模型自己评"],
       "captures": {"by": "GitHub Actions, workflow case-shots", "run_id": machine["cloud_environment_record"]["actions_run"]["run_id"],
                    "browser": machine["environment"]["browser_version"]},
       "run": "paid_runs/GT (release_candidate_01), 0 API requests, 0 CNY",
       "judge_text_check": {"requests": requests, "with_note": with_note, "differ_from_rules": wrong},
       "measured_4x_view": measured, "measured_10x_actions": actions,
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"], out["judge_text_check"], measured["arc_width"])
