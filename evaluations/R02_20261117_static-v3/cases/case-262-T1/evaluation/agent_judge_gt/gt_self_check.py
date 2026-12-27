"""Agent verdicts for the case-262 GT self-check (2026-12-27), no API.

User 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可" and, for this case, "冻结，做到自检停". The GT run
(paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent) gave the captures, the gates and 68 program verdicts; the
other 26 conditions are judged here one by one against the frozen check text, from the page captures at 1280x800 and 500x800 and
the native 3x view of the letters that the Judge would get. The numbers in the reasons are measured on that view (1788x1473 px)
unless they name the page; measure() repeats the ones that carry a verdict.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-01.C9": "把 1280×800 的海报缩到 500×704 与 500×800 的截图比：只有 0.3% 的像素差别明显，都是字和字母边缘的抗锯齿，没有成块的差别；八行小字换行相同。",
 "SR-01.C15": "页面上只有三个大字母、四组小字和黑色背景，没有别的内容。",
 "SR-02.C1": "左边是带方点和左弯钩的小写 j，右边是小写 m，都认得出；m 的右侧被海报边缘切掉，不算缺。",
 "SR-02.C2": "两个字母笔画末端都是平切的，没有衬线，是粗无衬线体。",
 "SR-02.C7": "放大图上字母与红底直接相接，边缘清晰，没有描边或轮廓线。",
 "SR-02.C8": "没有投影、内阴影或发光：放大图上 99.3% 的像素是红、灰白、黑三种颜色和页面黑，其余是边缘抗锯齿。",
 "SR-03.C8": "j 竖笔顶端从左到右都在同一行像素上，是水平切平的。",
 "SR-03.C10": "j 的竖笔下端向左弯成圆弧形的钩，越过竖笔的左边缘。",
 "SR-04.C1": "m 的左竖笔、中竖笔和两个向右的拱都看得到。",
 "SR-04.C8": "两个拱的外沿和内沿都是连续变化的圆弧，没有尖顶、平顶或方角。",
 "SR-04.C9": "两个拱外沿的最高点同在第 42 行、内沿的最高点在第 244 和 243 行，看得到的部分弧度一致。",
 "SR-04.C11": "左竖笔与第一个拱之间、两个拱之间的上沿各有一个向下的尖形红色缺口，分别比拱顶低约 180 和 190 像素（页面上约 60 像素）。",
 "SR-05.C1": "从 j 和 m 里露出的弯钩、斜带和圆肚能认出一个巨大的小写 a。",
 "SR-05.C4": "a 与灰白色直接相接，边缘清晰，没有描边。",
 "SR-05.C5": "a 没有投影、内阴影或发光，周围只有纯色。",
 "SR-05.C6": "a 的弯钩末端平切，没有衬线，是粗无衬线体。",
 "SR-05.C7": "看得见的黑色笔画：上弯约 195 像素、斜带约 180 像素、下弯约 170 像素，竖笔约 243 像素；按弧线估计圆肚左侧更粗，约为竖笔的 1.2 倍。整体差不多粗。",
 "SR-05.C8": "上方有弯钩，下方有圆肚，中间由斜带连着，是双层写法。",
 "SR-05.C9": "a 的上弯在 m 的拱里到顶附近，下弯到 m 底端下面一点（j 里黑色最低到第 1109 行，m 底端第 1093 行），高度与 m 接近。",
 "SR-05.C10": "a 的顶端与 m 的顶端、a 的底端与 m 的底端都只差一点，没有整体偏高或偏低。",
 "SR-06.C2": "j 右边缘处黑色为 105–384 和 534–1109 行，m 左边缘处为 69–287、507–688 和 916–1093 行；弯钩和圆肚的弧线隔着红色空隙顺着延伸，对得上。",
 "SR-06.C4": "两块黑色的左侧都是向左鼓的弧：上面一块从上到下由 408 弯到 235，下面一块由 345 弯到 185 再回到 341。",
 "SR-06.C5": "上面一块黑色的下端整段都在第 384 行，水平切平。",
 "SR-06.C8": "中间那段黑色的上沿从左端 507 行升到右端 449 行，下沿从 688 行升到 621 行，左低右高。",
 "SR-06.C11": "第一个拱里黑白的分界每往下 20 像素向右移 37、30、23、19……8 像素，是越往下越陡的弧线，弯向右下方。",
 "SR-08.C6": "八行小字都没有衬线，是普通的无衬线字体。",
}


def measure():
    """The positions that the verdicts on arches, cuts and arcs rest on, read again from the view the Judge would get."""
    import numpy as np
    from PIL import Image
    import judge_images
    judge_images.SUBJECT_HTML = str(RUN / "original.html")
    response, work = judge_images.render()
    v = np.asarray(Image.open(work / response["view"]["file"]).convert("RGB")).astype(int)
    red, dark = (v[..., 0] > 200) & (v[..., 1] < 60), v.max(-1) < 40
    outer = lambda a, b: min(int(np.flatnonzero(~red[:, x])[0]) for x in range(a, b))
    inner = lambda a, b: min(int(np.flatnonzero(red[200:, x])[0]) + 200 for x in range(a, b))

    def black(x):
        edges = np.flatnonzero(np.diff(np.concatenate([[0], dark[:1200, x].astype(int), [0]])))
        return [[int(a), int(b)] for a, b in zip(edges[::2], edges[1::2]) if b - a > 4]
    left = lambda y: int(np.flatnonzero(dark[y, 178:420])[0]) + 178
    border = [int(np.flatnonzero(dark[y, 850:1200])[-1]) + 850 for y in range(90, 280, 20)]
    out = {"view": [v.shape[1], v.shape[0]], "arch_outer_top": [outer(850, 1300), outer(1430, 1740)],
           "arch_inner_top": [inner(900, 1120), inner(1500, 1740)], "black_at_j_right": black(418), "black_at_m_left": black(560),
           "band_at_m_right": black(798)[1], "upper_piece_left": [left(y) for y in (110, 200, 320, 380)],
           "lower_piece_left": [left(y) for y in (560, 750, 820, 1000, 1080)], "arch_border_x": border,
           "upper_piece_bottom": sorted({black(x)[0][1] for x in range(245, 418, 10)})}
    steps = np.diff(border)
    assert out["arch_outer_top"][0] == out["arch_outer_top"][1] and abs(out["arch_inner_top"][0] - out["arch_inner_top"][1]) <= 1, out
    assert len(out["upper_piece_bottom"]) == 1 and out["upper_piece_left"] == sorted(out["upper_piece_left"], reverse=True), out
    assert min(out["lower_piece_left"]) == left(820) and (steps > 0).all() and (np.diff(steps) <= 0).all(), out
    assert out["band_at_m_right"][0] < out["black_at_m_left"][1][0] and out["band_at_m_right"][1] < out["black_at_m_left"][1][1], out
    return out


rows = json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
gates = json.loads((RUN / "gate_results.json").read_text(encoding="utf-8"))
budget = json.loads((RUN / "api_budget.json").read_text(encoding="utf-8"))
open_ids = {r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"}
assert open_ids == set(PASS), open_ids ^ set(PASS)
assert all(r["verdict"] == "PASS" for r in rows if r["evidence_id"] not in open_ids) and not budget["attempts"]
ROOT = HERE.parents[5]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common"), str(HERE.parent / "preparation")]
import judge_notes  # noqa: E402
from build_light_plan import policy_notes  # noqa: E402
# The text really sent to the Judge: the case notes are in, every other condition is unchanged.
rules = json.loads((HERE.parents[1] / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
notes = policy_notes(rules)
requests, with_note, wrong = judge_notes.check_run(RUN, rules, notes)
assert requests == len(PASS) and with_note == len(set(notes) & set(PASS)) and not wrong, (requests, with_note, wrong)
measured = measure()
verdicts = [{"evidence_id": r["evidence_id"], "verdict": "PASS" if r["evidence_id"] in PASS else r["verdict"],
             "decided_by": "claude_agent" if r["evidence_id"] in PASS else "program",
             "reason": PASS.get(r["evidence_id"], r["reason"])} for r in rows]
out = {"case_id": "case-262", "subject": "GT", "date": "2026-12-27",
       "user_words": ["GT自检不需要调用接口，而是直接由你来评分即可", "冻结，做到自检停"],
       "run": "paid_runs/GT (release_candidate_01), 0 API requests, 0 CNY",
       "judge_text_check": {"requests": requests, "with_note": with_note, "differ_from_rules": wrong},
       "measured_on_letters_view": measured,
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"], out["judge_text_check"], measured)
