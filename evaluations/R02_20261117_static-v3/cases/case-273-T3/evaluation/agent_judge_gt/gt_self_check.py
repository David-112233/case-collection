"""Agent verdicts for the case-273 GT self-check (2026-12-30), no API. Structure from case-261.

User: "冻结，做到 GT 自检停" (2026-12-28) and "让现有任务中受限于截图方法而没有做的工作全部补做一下" (2026-12-30).
The GT run (paid_runs/GT, release_candidate_01, taken on a GitHub Actions machine, Judge cap 0, 0 requests sent) gave
the captures, the gates and the program verdicts; the other conditions are judged here one by one against the frozen
check text, from the 1280x900 captures (paid_runs/GT/collection-01), the enlarged images (preparation/light_plan/
future_crops/detail-*.png) and the GT's own dimensions for true sizes.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-01.C2": "页面上只有方格地面和九个宝箱，四周全黑，没有文字、按钮或别的物体。",
 "SR-02.C1": "宝箱的箱盖顶面、正面和端面同时看得到，地面是铺开的四边形，是从斜上方俯视。",
 "SR-04.C1": "宝箱下方有一块用亮绿线条画出的平放地面。",
 "SR-04.C2": "沿两条近边各数出三段，格线分成三行三列；被挡住的格线两头都露出，能连成直线。",
 "SR-04.C3": "每格都是 200×200 的正方形，画面上的大小差别只来自远近。",
 "SR-05.C1": "数出九个宝箱，左、中、右三列各三个。",
 "SR-05.C2": "每格一个，没有空格，也没有压在分隔线上。",
 "SR-05.C3": "箱体在格子里沿长边两头各空 20、前后各空 60（格子边长 200），正好居中。",
 "SR-05.C4": "九个宝箱形状、颜色一样，实际尺寸相同，近大远小是透视造成的。",
 "SR-05.C5": "九个宝箱的长边都沿左下往右上，与同一组格线平行。",
 "SR-05.C6": "同列前后两个宝箱相隔 40，宝箱长 160，正好四分之一。",
 "SR-05.C7": "三列里都是近处宝箱的箱盖挡住后一个宝箱端面的左侧部分。",
 "SR-06.C1": "箱盖下面是长方体箱体，正面和端面都看得到。",
 "SR-06.C2": "箱体上方是向上拱起的箱盖。",
 "SR-06.C3": "箱盖两端、前后边都与箱体上沿对齐，放大图上没有空隙。",
 "SR-06.C4": "箱体长 160、厚 80，2 倍。",
 "SR-06.C5": "箱体高 80、厚 80，端面是正方形。",
 "SR-06.C6": "箱盖拱起 40，是箱体高度的一半，端面轮廓接近半圆。",
 "SR-06.C7": "放大图上只有边框和由边框并成的粗条，没有锁扣、把手、箱脚或别的花纹。",
 "SR-06.C9": "宝箱挡住了身后的格线和后一个宝箱，看不到自己背面的棱线。",
 "SR-06.C10": "放大图上每条线都是单一颜色，边缘清晰，没有发光、模糊或渐变；并线之间的极细暗缝按规则不影响。",
 "SR-06.C11": "地面和相邻宝箱上都没有阴影。",
 "SR-07.C1": "看得到的正面和端面四边都有边框，没有缺边。",
 "SR-07.C3": "边框宽 4，箱体高 80，正好二十分之一；放大图上近处端面的边框约 15 像素，箱体高约 260 像素。",
 "SR-07.C4": "正面与端面相接的竖棱在放大图上约 25 像素，端面左边的竖边约 15 像素，明显更粗。",
 "SR-08.C1": "箱盖端面的轮廓由直线段折成，能看出折角。",
 "SR-08.C2": "放大图上从前往后数出五块长条，最靠后的一块只露出一条窄边。",
 "SR-08.C3": "每块长条都是 160×20.7，与宝箱等长；宽窄差别来自倾斜。",
 "SR-08.C4": "沿宝箱长度方向亮蓝粗条和黑色长条相间，粗条约为单条边框的两倍宽。",
 "SR-08.C6": "左下一端有黑色端面，底边平直、上缘贴着拱面，正好接在箱体端面的顶边上。",
 "SR-08.C7": "端面的边是 rgb(0,34,255)，蓝色。",
 "SR-08.C8": "端面的边在放大图上约 8 像素，同一端箱体边框约 15 像素，更细。",
 "DR-02.C1": "打开后箱盖立在箱体的左上方一侧，盖口朝右下方的宝箱正面。",
 "DR-02.C2": "箱盖的底边仍贴着箱体后侧的上边缘，两处宝箱都没有脱开。",
 "DR-02.C3": "箱盖转过 80 度，接近竖直地立着。",
 "DR-03.C1": "从盖口看得到向里凹的内壁，不是平板，也没有被封住。",
 "DR-03.C2": "内壁上亮蓝粗条和黑色长条相间，沿宝箱长度方向，与盖着时的颜色和粗细一致。",
 "DR-03.C3": "左下一端看到端面外侧，右侧一端看到端面内侧，都随箱盖立起，边仍是同样的蓝色。",
 "DR-03.C4": "九个全开时，立起的箱盖挡住后方的格线和宝箱，没有透出来，也没有被后面的宝箱盖住。",
 "DR-04.C1": "打开后箱体顶部是敞开的长方形开口，能看到里面。",
 "DR-04.C2": "开口四条边都有蓝紫色边框，与箱体外侧同色；后边那条紧贴箱盖底边，也看得到。",
 "DR-04.C3": "能看到后侧和右侧两面内壁，都是黑色，边框是同样的蓝紫色。",
 "DR-04.C4": "最近的宝箱里露出一块带蓝紫色边框的箱底，比开口低，有明显深度。",
 "DR-04.C5": "箱内除了内壁和箱底没有别的东西。",
}
rows = json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
gates = json.loads((RUN / "gate_results.json").read_text(encoding="utf-8"))
budget = json.loads((RUN / "api_budget.json").read_text(encoding="utf-8"))
open_ids = [r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"]
assert set(open_ids) == set(PASS) and len(PASS) == len(open_ids), set(open_ids) ^ set(PASS)
assert not budget["attempts"]
verdicts = [{"evidence_id": r["evidence_id"], "verdict": "PASS" if r["evidence_id"] in PASS else r["verdict"],
             "decided_by": "claude_agent" if r["evidence_id"] in PASS else "program",
             "reason": PASS.get(r["evidence_id"], r["reason"])} for r in rows]
out = {"case_id": "case-273", "subject": "GT", "date": "2026-12-30",
       "user_words": "冻结，做到 GT 自检停",
       "run": "paid_runs/GT (release_candidate_01), GitHub Actions captures, 0 API requests, 0 CNY",
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"])
