"""Agent verdicts for the case-267 GT self-check, no API.

User 2026-12-27 (case-255 thread): "GT自检不需要调用接口，而是直接由你来评分即可"; for this case, 2026-12-28: "冻结，做到 GT 自检停".
The GT run (paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent) gives the captures, the gates and the
program verdicts; the conditions it leaves open are judged here one by one against the frozen check text.
Pictures: the GT run that GitHub Actions made on 2026-12-30 (collection-01, and the enlarged views in
preparation/light_plan/future_crops). After a new GT run look at its pictures again and set LOOKED_AT_RUN.
  python agent_judge_gt/gt_self_check.py   -> agent_judge_gt/gt_self_check.json
"""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN, CASE, ROOT = HERE.parent / "paid_runs/GT", HERE.parents[1], HERE.parents[5]
LOOKED_AT_RUN = "2026-12-30"
PASS = {
 "SR-02.C8": "小尖角在气泡右下边缘，朝着三明治那一侧。",
 "SR-03.C1": "放大图上写着“hover!”，全小写，带叹号，只有一行。",
 "SR-03.C3": "笔画粗细不匀、字形随意，是手写风格。",
 "SR-06.C2": "上层面包朝上的一整面都看得到，是从斜上方看。",
 "SR-06.C3": "两片面包都有一个角朝下，左前、右前两个侧面同时看得到。",
 "SR-06.C5": "从上到下是上层面包、黄色奶酪、红色番茄、绿色生菜、下层面包。",
 "SR-06.C6": "奶酪、番茄、生菜只在上层面包下面露出边缘，看不到任何一层的大半个面。",
 "SR-07.C1": "两片面包都宽约 295 像素、厚约 30 像素，轮廓相同，只差约 5 度的转角。",
 "SR-07.C2": "两片面包朝上的一面都是一个圆角方形斜看的样子，不是圆形、三角形或长条形。",
 "SR-07.C3": "几个角都是圆角。",
 "SR-07.C6": "朝上的一面外缘有完整一圈更深的面包边，两片都有。",
 "SR-07.C7": "面包边在 4 倍放大图上只有几到十几像素宽，朝上的一面几乎都是面包心。",
 "SR-07.C10": "上层面包的边取色约 rgb(232,191,156)，浅褐色。",
 "SR-07.C13": "前角处左前侧面和右前侧面之间是一小段渐变，没有硬线。",
 "SR-07.C15": "下层面包的左前侧面只被生菜、番茄的下缘压住上沿，右前侧面只在右端被奶酪遮住一点，大部分都看得见。",
 "SR-07.C16": "前角上方有一窄条面包心，右后角奶酪右边也露出一小块，放大图上都清楚。",
 "SR-08.C1": "番茄左侧和右侧都露出绿色的生菜。",
 "SR-08.C3": "散开后看得到生菜外缘有大小不一的起伏，合拢时露出的下缘也是几段弧。",
 "SR-08.C4": "生菜靠前的下缘有一条略深的绿色窄边，两种状态都看得到。",
 "SR-09.C1": "番茄露出的是向下弯的弧，中间最宽，两端变窄。",
 "SR-10.C1": "奶酪没有侧面，看不出厚度。",
 "SR-10.C3": "奶酪左前角是圆头，往下垂出前缘一点，两种状态都是。",
 "SR-10.C4": "奶酪前缘除中间一段外是水平的直线。",
 "SR-10.C5": "前缘中间有一段向下鼓的弧。",
 "SR-10.C6": "上层面包右下方露出奶酪的一个圆角。",
 "SR-10.C9": "奶酪露出的部分只有一个孔。",
 "SR-10.C10": "孔在奶酪左起约四分之一处。",
 "SR-10.C11": "孔约 25×6 像素，很小的横向扁椭圆。",
 "DR-03.C3": "散开后顺序不变，每一层都压在下一层前面。",
 "DR-03.C4": "奶酪、番茄只被遮住 3% 左右，生菜约 26%，朝上的面都看得到大半。",
 "DR-03.C5": "下层面包靠前和靠右露出一大块面包心，约占朝上一面的一半以上。",
 "DR-05.C1": "奶酪大致四边形，边缘有起伏，左前角下垂。",
 "DR-05.C3": "右端收成尖角，角尖略圆。",
 "DR-05.C4": "数得五个孔：左侧三个、中间一大一小。",
 "DR-05.C5": "五个孔都是横向扁椭圆。",
 "DR-05.C7": "左侧三个孔从后到前排开，左右略有错开。",
 "DR-05.C10": "最大的孔上方有一个细长小孔，宽度不到它的一半。",
 "DR-06.C1": "番茄是横向的椭圆。",
 "DR-06.C4": "外圈里面是一大块略深的红色椭圆，约占八成宽。",
 "DR-06.C5": "正中有一个心形。",
 "DR-06.C7": "心形的缺口朝后，在上方。",
 "DR-06.C8": "左侧三粒，右侧三粒。",
 "DR-06.C9": "籽取色约 rgb(229,98,98)，比四周的 rgb(229,66,66) 浅，是粉红色。",
 "DR-06.C10": "籽是小的横向椭圆。",
 "DR-06.C11": "每侧三粒前后排成一列，中间一粒最靠外。",
 "DR-07.C3": "叶脉比叶片浅。",
 "DR-07.C4": "主脉从前缘偏左处斜向右后方。",
 "DR-07.C5": "左侧两条侧脉，右侧两条，右后那条一部分被番茄挡住。",
 "DR-07.C6": "侧脉明显比主脉细。",
}


def main():
    if LOOKED_AT_RUN is None:
        sys.exit("Look at the pictures of the GT run first, then set LOOKED_AT_RUN (see the note at the top).")
    rows, gates, budget = (json.loads((RUN / n).read_text(encoding="utf-8")) for n in ("evidence_verdicts.json", "gate_results.json", "api_budget.json"))
    open_ids = {r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"}
    assert open_ids == set(PASS), open_ids ^ set(PASS)
    assert not budget["attempts"]
    # The text prepared for the Judge must be the rule text word for word; only the conditions that carry a note of
    # build_light_plan.ARTIFACT_NOTES may differ from it.
    sent = subprocess.run([sys.executable, str(ROOT / "scripts/case_tools/evaluation_common/judge_notes.py"), str(RUN), str(CASE / "rules_drafts/manual_v1/eval_rules.json")],
                          cwd=ROOT, capture_output=True, text=True, check=False)
    text = json.loads(sent.stdout)
    assert set(text["differ_from_rules"]) <= {"SR-07.C3", "SR-07.C13", "SR-04.C3"}, text
    verdicts = [{"evidence_id": r["evidence_id"], "verdict": "PASS" if r["evidence_id"] in PASS else r["verdict"],
                 "decided_by": "claude_agent" if r["evidence_id"] in PASS else "program", "reason": PASS.get(r["evidence_id"], r["reason"])} for r in rows]
    out = {"case_id": "case-267", "subject": "GT", "date": LOOKED_AT_RUN, "user_words": "冻结，做到 GT 自检停",
           "run": "paid_runs/GT (release_candidate_01), 0 API requests, 0 CNY", "gates": {g["gate_id"]: g["verdict"] for g in gates},
           "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
           "verdicts": verdicts}
    (HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out["counts"], out["gates"]); print(text)


if __name__ == "__main__":
    main()
