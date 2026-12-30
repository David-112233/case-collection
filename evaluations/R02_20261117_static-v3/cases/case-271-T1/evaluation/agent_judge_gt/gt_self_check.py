"""Agent verdicts for the case-271 GT self-check (2026-12-30), no API.

User 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可"; for this case, 2026-12-28: "冻结，做到 GT 自检停". The GT run
(paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent; GitHub Actions run 52716787849, captures taken there) gave the captures, the gates and 19 program verdicts; the other 30
conditions are judged here one by one against the frozen check text, from the 1280x900 page capture and the 3x view of the box that
the Judge would get. measure() reads the colours, the thin lines and the visible background again from that view; the asserts under it
are the facts the reasons quote.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
CASE = HERE.parents[1]
PASS = {
 "SR-01.C3": "页面上只有一个纸箱和玫红色背景，没有标题、文字、按钮或别的物体。",
 "SR-02.C1": "一个立体的方形箱体，能看到两个外侧面和里面。",
 "SR-02.C2": "上口敞开，能看到箱内的两面内壁。",
 "SR-02.C9": "一条竖棱正对观看者，左右两个外侧面都斜着露出来，右面与左面的宽度约为 0.82 比 1，没有哪一面只剩窄边。",
 "SR-02.C12": "箱体和箱盖上只有颜色渐变，没有胶带、文字和标签。",
 "SR-02.C13": "箱子下面和周围都是背景原色，没有投影。",
 "SR-03.C3": "正中竖棱、两条外侧竖边和两条底边都没有描边，只是颜色直接相接；灰色细线只出现在箱盖四周。",
 "SR-03.C4": "两个外侧面只有柠檬黄和橙黄以及两者之间的过渡色。",
 "SR-03.C5": "两个外侧面都是左边橙黄、右边柠檬黄，中间平滑过渡。",
 "SR-04.C2": "箱口前面的角落在竖棱顶端，两片前箱盖的根部也在这一点相接，没有错开或缝隙。",
 "SR-04.C3": "从箱口后角向下有一条竖直分界，左右是两面颜色走向不同的内壁。",
 "SR-04.C4": "两面内壁之间是一条近黑色的细线，3 倍图上宽约 2 像素，也就是原图不到 1 像素。",
 "SR-04.C5": "左后内壁左上端是金黄色，往右下经过棕色变成很深的褐色。",
 "SR-04.C6": "左后内壁上有一条从后角斜向左下的分界，过了分界右下方更深，放大图上看得出来。",
 "SR-04.C7": "右后内壁靠竖线一侧是深棕色，往右逐渐变浅，到最右端是橙黄色。",
 "SR-04.C8": "箱内只有两面内壁，内壁下端都被前面两片箱盖和箱口前沿挡住，看不到箱底。",
 "SR-05.C1": "箱口四条边上各有一片向外翻开的箱盖，左前、右前、左后、右后共四片，没有一片盖在箱口上。",
 "SR-05.C2": "四片箱盖的根部都与箱口的边重合，没有错位。后面两片的根部在放大图上有一像素偏红的混色，是边缘抗锯齿，不是露出背景的缝。",
 "SR-05.C3": "四片箱盖都是直边的四边形，没有弯曲。",
 "SR-05.C4": "每片箱盖的根部都从箱口的一个角到相邻的另一个角，与箱口边等长。",
 "SR-05.C5": "四片箱盖四周都有约 1 像素宽的灰色细线，放大图上清楚。",
 "SR-05.C6": "左后与右后、左前与左后、右前与右后之间都是尖端对着箱口角的 V 形空隙，里面是玫红色背景。",
 "SR-05.C7": "四片箱盖都只有柠檬黄和橙黄以及两者之间的过渡色。",
 "SR-05.C8": "右后和左前两片都是左边柠檬黄、右边橙黄。",
 "SR-05.C9": "左后箱盖的根部是柠檬黄，往上变成顶端的橙黄色。",
 "SR-05.C10": "右前箱盖的根部是橙黄色，往外变成外沿的柠檬黄。",
 "SR-06.C1": "后面两片从箱口后沿斜着向上、向外张开，立在箱口后面。",
 "SR-06.C4": "左后、右后两片的侧边在画面上约为箱口后面两条边的 0.47–0.61 倍，没有过短或过长。",
 "SR-07.C1": "前面两片向外翻开，外沿低于根部，盖在两个外侧面的上部。",
 "SR-07.C3": "两片前箱盖从竖棱顶端向两侧分开，竖棱从上到下完整露出。",
}
ROOT = HERE.parents[5]
PREP = HERE.parent / "preparation"
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common"), str(PREP)]


def measure():
    import numpy as np
    from PIL import Image
    # The 3x view that the GT run itself saved for the Judge, so no browser is needed here.
    request = json.loads((RUN / "judge/SR-05.C8/request.json").read_text(encoding="utf-8"))
    view = next(x for x in request["assets"] if x["kind"] == "box_view")
    path = PREP / "light_plan/future_crops" / Path(view["path"]).name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == view["sha256"] and view["device_scale_factor"] == 3, view
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    at = lambda x, y: [int(v) for v in a[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(0)]
    green = lambda x, y: at(x, y)[1]                # yellow 231, orange 182: the green channel tells them apart
    light = lambda x, y: sum(at(x, y)) / 3
    background = at(5, 5)
    line = [i for i in range(545, 570) if a[300, i].max() < 60]
    diagonal = [int(a[250, i].sum() - a[250, i + 3].sum()) for i in range(495, 530)]
    m = {"background": background,
         "walls_green_left_to_right": {"left": [green(275, 560), green(430, 580), green(600, 600)], "right": [green(620, 600), green(750, 580), green(890, 560)]},
         "flaps_green": {"back_left_root_to_top": [green(330, 240), green(300, 165), green(270, 92)], "back_right_left_to_right": [green(640, 100), green(790, 150), green(960, 170)],
                         "front_left_left_to_right": [green(80, 363), green(300, 370), green(500, 400)], "front_right_root_to_outer": [green(760, 325), green(850, 370), green(960, 398)]},
         "inside_left_light": [light(260, 273), light(400, 270), light(545, 345)], "inside_right_light": [light(565, 300), light(700, 280), light(890, 262)],
         "inside_left_end_colour": at(260, 273), "inside_left_dark_colour": at(545, 345),
         "dark_line_px_at_3x": len(line), "diagonal_step": max(diagonal),
         "gaps": [at(550, 120), at(150, 270), at(1010, 230)], "below_box": [at(610, 790), at(200, 700), at(1000, 700)],
         "flap_line_colours": [at(300, 402), at(840, 76), at(265, 88), at(1020, 380)]}
    w, f = m["walls_green_left_to_right"], m["flaps_green"]
    assert all(v[0] < v[1] < v[2] for v in (w["left"], w["right"], f["front_right_root_to_outer"])), m
    assert all(v[0] > v[1] > v[2] for v in (f["back_left_root_to_top"], f["back_right_left_to_right"], f["front_left_left_to_right"])), m
    assert m["inside_left_light"][0] > m["inside_left_light"][1] > m["inside_left_light"][2] and m["inside_right_light"][0] < m["inside_right_light"][1] < m["inside_right_light"][2], m
    assert 1 <= m["dark_line_px_at_3x"] <= 4 and m["diagonal_step"] >= 20, m
    assert all(g == background for g in m["gaps"] + m["below_box"]), m
    return m


if __name__ == "__main__":
    measured = measure()
    if sys.argv[1:] == ["measure"]:
        print(json.dumps(measured, ensure_ascii=False))
        sys.exit()
    import judge_notes
    from build_light_plan import policy_notes
    read = lambda name: json.loads((RUN / name).read_text(encoding="utf-8"))
    rows, gates, budget = read("evidence_verdicts.json"), read("gate_results.json"), read("api_budget.json")
    open_ids = {r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"}
    assert open_ids == set(PASS), open_ids ^ set(PASS)
    assert not budget["attempts"]
    # The text really sent to the Judge: the case notes are in, every other condition is unchanged.
    rules = json.loads((CASE / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
    notes = policy_notes(rules)
    requests, with_note, wrong = judge_notes.check_run(RUN, rules, notes)
    assert (requests, with_note, wrong) == (len(PASS), len(notes), []), (requests, with_note, wrong)
    verdicts = [{"evidence_id": r["evidence_id"], "verdict": "PASS" if r["evidence_id"] in PASS else r["verdict"],
                 "decided_by": "claude_agent" if r["evidence_id"] in PASS else "program", "reason": PASS.get(r["evidence_id"], r["reason"])} for r in rows]
    out = {"case_id": "case-271", "subject": "GT", "date": "2026-12-30", "captures": "GitHub Actions run 52716787849 (workflow case-shots), Chromium 151.0.7922.34; replaces the 2026-12-28 self-check",
           "user_words": ["GT自检不需要调用接口，而是直接由你来评分即可", "冻结，做到 GT 自检停", "现在你让现有任务中受限于截图方法而没有做的工作全部补做一下"],
           "run": "paid_runs/GT (release_candidate_01), 0 API requests, 0 CNY",
           "judge_text_check": {"requests": requests, "with_note": with_note, "differ_from_rules": wrong},
           "measured_on_3x_view": measured, "gates": {g["gate_id"]: g["verdict"] for g in gates},
           "counts": {f"{who} {v}": n for (who, v), n in Counter((x["decided_by"], x["verdict"]) for x in verdicts).items()}, "verdicts": verdicts}
    (HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out["counts"], out["gates"], out["judge_text_check"])
