"""Agent verdicts for the case-259 GT self-check (2026-12-27), no API.

User 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可" and, for this case, "冻结并做到 GT 自检". The GT run
(paid_runs/GT, Judge cap 0, 0 requests sent) gave the captures, the gates and 25 program verdicts; the other 49
conditions are judged here one by one against the frozen check text, from the page captures, the enlarged views that the
Judge would get and gt_weave_check.py (which strand is on top, cut or not, at each of the 1260 crossings of the page).
First run found SR-06.C6 and input.json paragraph 9 inverted; corrected on the user's “改正并复查”, and this is the rerun.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-01.C3": "页面上只有编织面和里面的人像，没有标题、文字、按钮或别的图案。",
 "SR-02.C1": "横竖两组带子都有明显宽度：横 30 根、竖 42 根。",
 "SR-02.C7": "放大图上带子两边都是弯的，左右摆动。",
 "SR-02.C8": "摆动约为带宽的五分之一，看上去仍是直带子。",
 "SR-02.C9": "起伏周期 60 像素，正好两个交叉点（间距 30）。",
 "SR-02.C10": "同方向的带子同步起伏，相邻两根始终平行，间距不变。",
 "SR-02.C11": "带子为带粉调的浅色，中间值约 rgb(232,214,220)。",
 "SR-02.C12": "沿长度方向由近白渐变到浅粉紫，没有硬边。",
 "SR-02.C13": "正常交叉点正中都不低于 rgb(252,247,250)，是整根带子最亮的地方。",
 "SR-02.C14": "紧贴上面带子两侧的一段最深，约 rgb(213,185,200)，浅粉紫色。",
 "SR-02.C15": "每根带子两边都有黑边。",
 "SR-02.C16": "黑边约 1 像素，带宽的十分之一，1 倍截图上也看得清。",
 "SR-03.C1": "断口以外的 1190 个交叉点全部一上一下交替。",
 "SR-03.C2": "断口以外的 1190 个交叉点全部符合棋盘格交错。",
 "SR-03.C3": "1190 个交叉点上，上面带子的两条黑边都连续穿过。",
 "SR-03.C4": "上面的带子不透明，看不到下面的颜色和线条。",
 "SR-03.C5": "下面的带子贴着上面带子的两侧露出，两头在一条线上。",
 "SR-03.C6": "带子之间没有投影，格孔里紧挨带子的地方也没有变暗。",
 "SR-04.C1": "断口连成头、脖子和肩的侧面剪影，深色区域的边缘与它一致。",
 "SR-04.C2": "右侧有两处小尖凸和下巴，左侧是圆的后脑，脸朝右。",
 "SR-04.C3": "没有另画的轮廓线，轮廓上的带子与别处同色。",
 "SR-04.C6": "下巴在 y≈645，约为页面高度的 0.72。",
 "SR-04.C12": "500×800 下，最下面一处断口以下就是正常编织，没有横排断口封口。",
 "SR-04.C13": "断口都落在格子上，相邻断口只有横、竖和 45 度三种走向。",
 "SR-05.C1": "头顶从 x=565 到 685 是一段平的，两边按 45 度往下。",
 "SR-05.C2": "后脑最左在 y=315–345（x=415），约为头高的 0.45。",
 "SR-05.C3": "往下收到 x=475，从 y=405 到 525 竖直向下。",
 "SR-05.C4": "后颈在 y≈555–585 由 x=475 凹到 535。",
 "SR-05.C5": "右侧 y=285 有一处单格尖凸（x=925），约在头高的 0.37。",
 "SR-05.C6": "右侧 y=435 有一处单格尖凸（x=895），约在头高的 0.63。",
 "SR-05.C7": "y=435 以下由 895、865、835 收到 805，到下巴。",
 "SR-05.C8": "下巴下面由 x=805 凹到 715。",
 "SR-05.C9": "最窄处从 x=475 到 715，宽 240；头宽 510，约 0.47。",
 "SR-05.C10": "左肩从 x=475 斜到 265，比后脑（415）更靠左 150 像素。",
 "SR-05.C11": "胸前从 x=715 斜到 865–895，在脸（最右 925）的正下方。",
 "SR-05.C12": "y=795 以下两侧各只移一格，接近竖直。",
 "SR-06.C1": "1280×900 内有 70 处断口，横带断 34 处、竖带断 36 处。",
 "SR-06.C2": "70 处断口都以交叉点为中心。",
 "SR-06.C3": "70 处断口首尾相连成一条，从左下肩部绕过头顶到右下胸前，没有缺口。",
 "SR-06.C4": "轮廓以外和以内没有散落的断口。",
 "SR-06.C5": "每处断口都只断一根，另一根连续通过。",
 "SR-06.C6": "70 处断口断开的都是按织法本来压在上面的那根，连续通过的是本来在下面的那根。把 GT 的断口去掉、画成完整编织再比，结果相同。",
 "SR-06.C7": "断头都是圆头。",
 "SR-06.C8": "黑边沿圆头连续包住，与两侧黑边相连。",
 "SR-06.C9": "断头与中间带子之间露出背景色。",
 "SR-06.C10": "空隙都是 5.25 像素，约半个带宽（10）。",
 "SR-06.C11": "有几段两头都是圆头的小短条，如头顶并排两段，四周都是背景。",
 "SR-06.C12": "断口处连续带子的正中不超过 rgb(239,229,229)，比正常交叉点（252,247,250）平淡，仍是浅粉白。",
 "SR-07.C2": "深色区域的边缘沿断口走，形状与人像一致。",
}
JUDGED = {k: ("PASS", v) for k, v in PASS.items()}

rows = json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
gates = json.loads((RUN / "gate_results.json").read_text(encoding="utf-8"))
budget = json.loads((RUN / "api_budget.json").read_text(encoding="utf-8"))
open_ids = {r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"}
assert open_ids == set(JUDGED), open_ids ^ set(JUDGED)
assert not budget["attempts"]
ROOT = HERE.parents[5]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common"), str(HERE), str(HERE.parent / "preparation")]
import judge_notes  # noqa: E402
from build_light_plan import policy_notes  # noqa: E402
from gt_weave_check import measure  # noqa: E402
weave = measure()
swapped = weave.pop("unclear_or_not_chessboard")
assert len(swapped) == weave["cuts"] == weave["cuts_in_one_chain"], weave       # the only crossings out of the pattern are the cuts
weave["cuts_where_the_upper_strand_is_cut"] = len(swapped)
# The text really sent to the Judge: every condition with its own note and the case notes, nothing else changed.
rules = json.loads((HERE.parents[1] / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
requests, with_note, wrong = judge_notes.check_run(RUN, rules, policy_notes(rules))
assert requests == len(JUDGED) and wrong == [], (requests, with_note, wrong)
verdicts = [{"evidence_id": r["evidence_id"], "verdict": JUDGED.get(r["evidence_id"], (r["verdict"],))[0],
             "decided_by": "claude_agent" if r["evidence_id"] in JUDGED else "program",
             "reason": JUDGED[r["evidence_id"]][1] if r["evidence_id"] in JUDGED else r["reason"]} for r in rows]
out = {"case_id": "case-259", "subject": "GT", "date": "2026-12-27",
       "user_words": ["GT自检不需要调用接口，而是直接由你来评分即可", "冻结并做到 GT 自检", "改正并复查"],
       "run": "paid_runs/GT, 0 API requests, 0 CNY",
       "judge_text_check": {"requests": requests, "with_note": with_note, "differ_from_rules": wrong},
       "weave_check": weave,
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"], out["judge_text_check"], weave)
