"""Agent verdicts for the case-264 GT self-check (2026-12-30), no API.

User 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可"; 2026-12-30: "都是模型自己评". The GT run (paid_runs/GT, release_candidate_01,
Judge cap 0, 0 requests sent) gave the captures, the gates and the program verdicts; the other conditions are judged here one by one against
the frozen check text, from the page pictures and the two enlarged views that the Judge would get (agent_judge_gt/shots/). measure() repeats
the measurements that the verdicts on hole shapes, outlines and shadows rest on.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RUN, SHOTS, ROOT = HERE.parent / "paid_runs/GT", HERE / "shots", HERE.parents[5]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common"), str(HERE.parent / "preparation")]
PASS = {
 "SR-01.C3": "页面上只有八层纸、中间的绿色底面和一组品牌文字（图标、名字、标语），没有导航、按钮、其他文字或图案。",
 "SR-03.C3": "八个洞都是宽大的椭圆形轮廓，没有方形、多边形、星形或波浪形。",
 "SR-03.C4": "洞边左右、上下都不对称：左侧弧线较直，左下和右上各处弯曲程度不同，不是标准椭圆，像手剪的。",
 "SR-03.C5": "页面图和 3 倍放大图上，洞边都是连续平滑的曲线，没有尖角、折线或锯齿。",
 "SR-03.C6": "各圈的最高点、最左点位置和环宽都在变，把里圈放大后和外圈对不上，不是同一个形状逐层放大。",
 "SR-04.C6": "3 倍放大图上，洞边一侧是纸色，另一侧直接是阴影，中间没有亮线或描边。",
 "SR-05.C2": "阴影都落在洞的里侧，也就是里面一层纸上；外圈的纸压在内圈上面，越往中间越深。",
 "SR-05.C4": "阴影从洞边往里由深到浅连续变淡，淡出的一段有几十像素，没有硬边。",
 "SR-06.C6": "图标、品牌名和标语完整露出，跨过里面几圈洞边的地方也没有被纸盖住。",
 "SR-06.C9": "品牌名是粗的无衬线字体，标语是窄的无衬线字体，笔画末端都没有衬线。",
 "SR-06.C10": "品牌名周围和下方的绿色底面被柔和地压暗，往下逐渐恢复，没有硬边，也没有别的颜色。",
 "SR-07.C1": "图标是一块拼图片，主体是正方形。",
 "SR-07.C2": "主体的上、左、下三边各有一个向外凸出的圆头。",
 "SR-07.C3": "主体的右边有一个向里凹的圆形缺口。",
 "SR-07.C5": "图标是实心的柠檬黄，边缘没有另加的描边。",
 "SR-09.C2": "标语每个字母都明显高而窄，是窄体无衬线字体。",
}


def measure():
    """Read again from the pictures in shots/."""
    import numpy as np
    from PIL import Image
    import paper_picture as pp
    facts = json.loads((SHOTS / "facts.json").read_text(encoding="utf-8"))
    a = np.asarray(Image.open(SHOTS / "wide_1280x900.png").convert("RGB"))
    green = a[..., 1].astype(int)
    kept = {}
    join = pp._join

    def keep(*args):
        kept["radius"], off = join(*args)
        return kept["radius"], off
    pp._join = keep
    papers = pp.read_papers(a, 1, None)
    pp._join = join
    angle = np.arange(pp.RAYS) * 2 * np.pi / pp.RAYS
    # holes 1 to 5 lie inside the page: distance of the edge from the best true ellipse, and from hole 1 enlarged (own centre, width and height)
    curves = []
    for k in range(5):
        seen = np.isfinite(kept["radius"][k])
        x, y = kept["radius"][k][seen] * np.cos(angle[seen]), kept["radius"][k][seen] * np.sin(angle[seen])
        q = np.linalg.lstsq(np.stack([x * x, x * y, y * y, x, y], 1), np.ones(len(x)), rcond=None)[0]        # conic through the points
        t, r = np.radians(np.arange(0, 360, 2)), None
        c, s = np.cos(t), np.sin(t)
        A, B = q[0] * c * c + q[1] * c * s + q[2] * s * s, q[3] * c + q[4] * s
        r = (-B + np.sqrt(B * B + 4 * A)) / (2 * A)
        away = kept["radius"][k][seen] - r[seen]
        curves.append((x, y, float(np.abs(away).max())))

    def unit(x, y):
        """edge radius by direction after moving and stretching the hole to a unit box"""
        x, y = (x - (x.max() + x.min()) / 2) / (np.ptp(x) / 2), (y - (y.max() + y.min()) / 2) / (np.ptp(y) / 2)
        t = np.degrees(np.arctan2(y, x)) % 360
        o = np.argsort(t)
        want = np.arange(0, 360, 5)
        near = np.abs((want[:, None] - t[None] + 180) % 360 - 180).min(1) <= 3        # parts under the text are not compared
        return np.where(near, np.interp(want, t[o], np.hypot(x, y)[o], period=360), np.nan)

    shapes = [unit(x, y) for x, y, _ in curves]
    other = [round(float(np.nanmax(np.abs(shapes[k] - shapes[4])) * np.ptp(curves[4][0]) / 2), 1) for k in (2, 3)]
    # outline: along rows of the enlarged edge view, no pixel at a hole edge is lighter than the paper on its outer side
    e = np.asarray(Image.open(SHOTS / "edges.png").convert("RGB")).astype(int).max(-1)
    peak, crossed = 0, 0
    for row in e[30::60]:
        for x in np.flatnonzero((row[:-4] - row[4:]) >= 18):
            if x >= 30 and row[x - 1] - row[x + 3] < 18 or x < 30:
                continue
            outer = np.median(row[x - 24:x - 6])
            peak, crossed = max(peak, float(row[x - 6:x + 6].max() - outer)), crossed + 1
    # shadow under the upper edge of hole 5 at the middle of the page, and the floor under the name
    top = round(facts["facts"]["viewports"]["wide"]["picture"]["papers"]["holes"][4]["extent"][1])
    fade = [int(v) for v in green[top + 3:top + 60, 640]]
    under = {x: [int(v) for v in green[462:490:4, x]] for x in (560, 640, 700)}
    icon = facts["facts"]["viewports"]["wide"]["picture"]["brand"]["icon"]
    out = {"holes": papers["count"], "px_from_true_ellipse_hole_1_to_5": [round(c[2], 1) for c in curves],
           "px_from_hole_5_when_holes_3_and_4_are_enlarged": other, "outline_px_values_above_paper": peak, "edges_crossed_in_view": crossed,
           "shadow_below_upper_edge_of_hole_5": fade[::6], "largest_step_in_shadow": max(abs(x - y) for x, y in zip(fade, fade[1:])),
           "floor_below_name": under, "icon_colour_spread": icon["spread"]}
    assert papers["count"] == 8 and max(out["px_from_true_ellipse_hole_1_to_5"]) >= 4 and min(other) >= 4, out
    assert crossed >= 15 and peak <= 3, out
    assert fade[-1] >= 2 * fade[0] and out["largest_step_in_shadow"] <= 3 and all(v[-1] - v[0] >= 6 for v in under.values()), out
    return out


if __name__ == "__main__":
    rows = json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
    gates = json.loads((RUN / "gate_results.json").read_text(encoding="utf-8"))
    budget = json.loads((RUN / "api_budget.json").read_text(encoding="utf-8"))
    open_ids = {r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"}
    assert open_ids == set(PASS), open_ids ^ set(PASS)
    assert len(rows) == 67 and all(r["verdict"] == "PASS" for r in rows if r["evidence_id"] not in open_ids) and not budget["attempts"]
    import judge_notes
    from build_light_plan import policy_notes
    # The text really sent to the Judge: the case notes are in, every other condition is unchanged.
    rules = json.loads((HERE.parents[1] / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
    notes = policy_notes(rules)
    requests, with_note, wrong = judge_notes.check_run(RUN, rules, notes)
    assert requests == len(PASS) and with_note == len(set(notes) & set(PASS)) and not wrong, (requests, with_note, wrong)
    measured = measure()
    verdicts = [{"evidence_id": r["evidence_id"], "verdict": "PASS" if r["evidence_id"] in PASS else r["verdict"],
                 "decided_by": "claude_agent" if r["evidence_id"] in PASS else "program",
                 "reason": PASS.get(r["evidence_id"], r["reason"])} for r in rows]
    out = {"case_id": "case-264", "subject": "GT", "date": "2026-12-30",
           "user_words": ["GT自检不需要调用接口，而是直接由你来评分即可", "都是模型自己评"],
           "run": "paid_runs/GT (release_candidate_01), 0 API requests, 0 CNY; captured by GitHub Actions (workflow case-shots)",
           "judge_text_check": {"requests": requests, "with_note": with_note, "differ_from_rules": wrong},
           "measured": measured,
           "gates": {g["gate_id"]: g["verdict"] for g in gates},
           "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
           "verdicts": verdicts}
    (HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out["counts"], out["gates"], out["judge_text_check"], json.dumps(measured, ensure_ascii=False))
