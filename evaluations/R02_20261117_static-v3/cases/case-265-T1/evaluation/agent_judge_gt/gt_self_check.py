"""Agent verdicts for the case-265 GT self-check (2026-12-30), no API, no browser.

User 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可"; for this case 2026-12-28: "冻结，做到 GT 自检停"; on the captures 2026-12-30: "现在你让现有任务中
受限于截图方法而没有做的工作全部补做一下". The GT run (paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent) was made on a GitHub Actions
machine and gave the captures, the gates and 47 program verdicts; the other 44 conditions are judged here one by one against the frozen check
text, from the page captures and the three native views that the Judge would get (papercut 2x, sky 3x, deer 4x). measure() repeats the
measurements on the saved views that some verdicts rest on.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
VIEWS = HERE.parent / "preparation/light_plan/future_crops"
PASS = {
 "SR-01.C3": "页面上只有这一幅纸雕，四周是空白，没有标题、文字、按钮、房子或人物。",
 "SR-02.C1": "树、鹿、月亮和各层纸都是边缘清晰的色块，没有勾边线。",
 "SR-03.C2": "第一层是圆润的蛋形：左上宽、向右下倾斜，左右两端一高一低，没有尖角。",
 "SR-03.C4": "第二层上边有一段平边、左右不对称；第三层左上弧线很长、右上收得快；两层都不是规整的椭圆。",
 "SR-03.C5": "第二层顶部有一段约 140 像素宽的水平直边（整页 x 约 562 到 702）。",
 "SR-03.C6": "第三层左上是一段长而缓的弧线，最高的一段在整页 x 约 675 到 705，位于纸雕中线（640）偏右。",
 "SR-03.C15": "四层边缘内侧都是紧贴边缘最深，向里逐渐变淡到平色，沿一列像素量得单调变亮，没有硬边。",
 "SR-04.C6": "月亮内部只有（255,255,255）一种颜色；左侧的灰影是树枝投下的影子，规则写明不算。",
 "SR-04.C7": "左边深色树有四五根枝条伸到月亮左边缘上，盖住月亮。",
 "SR-05.C2": "雪点散在夜空的上、中、左、右各处，没有排成行列，也没有挤在一角。",
 "SR-05.C3": "雪点都是小圆点，最大的直径约 6 像素，月亮直径 100 像素。",
 "SR-05.C7": "雪点都在最里层的夜空里；靠近树和鹿的几个被枝条挡住一部分或从枝条缝隙里露出，没有一个盖在树、鹿、月亮或外面三层纸上。",
 "SR-06.C4": "把左边深色树平移到右边那棵的位置，没有被挡住的部分轮廓重合，错开超过 1 像素的不到 2%。",
 "SR-06.C8": "深色树（42,58,123）比夜空（22,38,80）亮一点，轮廓看得清，远不如白树和鹿显眼。",
 "SR-06.C9": "两棵深色树都在第三层的轮廓以内，底部沿第三层的下边缘被切掉。",
 "SR-07.C2": "两棵白树都盖在各层纸的分界线上面，没有被任何一层纸盖住。",
 "SR-07.C3": "四棵树都是上尖下宽的针叶树剪影。",
 "SR-07.C4": "四棵树两侧都是一层层长短不齐的枝条。",
 "SR-07.C5": "两棵白树没有被切掉的部分（树尖的几块碎片、左右枝条的走向、中间的小镂空）一一对应，只是大小不同。",
 "SR-07.C8": "右边的白树比左边略大：树尖同一段的高度约为左边的 1.09 倍。",
 "SR-07.C11": "右边白树中部 99.6% 的像素是同一个纯白，其余是枝条间的小镂空和边缘；左边也是整片纯白，没有明暗和纹理。",
 "SR-07.C12": "两棵白树都没有伸到纸雕外面，靠外的下角沿第一层的外沿弧线被切掉；贴着外沿的极细浅线规则写明不算。",
 "SR-07.C13": "左边的白树左下一大块被切掉，看不到底部；右边只切掉右下角，左下的枝条完整。",
 "SR-07.C14": "右边白树底部中间露出一小截树干，下端碰到纸雕外沿。",
 "SR-07.C15": "左边白树挡住左侧深色树的左下部分，右边白树挡住右侧深色树右边的一点枝条。",
 "SR-08.C1": "画面里只有一头鹿，一眼能认出。",
 "SR-08.C6": "鹿的身上是整片纯白，没有眼睛、斑纹和明暗；左角根部的小缺口露出背景，规则写明不算。",
 "SR-08.C7": "鹿侧身站立，臀部和尾巴在左，胸部和两条前腿在右。",
 "SR-08.C8": "鹿的脸和嘴鼻朝左。",
 "SR-08.C9": "脖子粗壮，从胸部向上竖起。",
 "SR-08.C10": "头的右侧有一只大耳朵，向右上方伸出。",
 "SR-08.C11": "头顶有一对角，向左右两边展开。",
 "SR-08.C12": "左右两支角各分出四个细长的尖。",
 "SR-08.C13": "两支角都是弧形，尖端向上弯。",
 "SR-08.C14": "鹿角高约为鹿总高的 26%，合起来的宽度约为臀部到胸部宽度的 61%，也就是一半多一点，既不小得看不见，也没有比身体大。",
 "SR-08.C15": "背部接近水平，臀部是圆弧。",
 "SR-08.C16": "臀部后面有一个很小的短尾巴。",
 "SR-08.C17": "四条腿都分得清：两条后腿在左，两条前腿在右。",
 "SR-08.C18": "右边两条前腿竖直并排，中间只有一条细缝。",
 "SR-08.C19": "两条后腿前后分开，靠左的一条向左后方斜着伸出。",
 "SR-08.C20": "靠右的后腿在关节处明显弯折。",
 "SR-08.C21": "靠右后腿的蹄子完整，离第二层的下边缘约 8 像素，没有碰到。",
 "SR-08.C22": "鹿盖在后排右边那棵深色树的前面，挡住它的中下部。",
 "SR-09.C1": "深色树的枝条下方在月亮和夜空上、白树的枝条下方在纸层上、鹿的腹部和蹄子下方在纸层上，都有一圈很窄的深色影子。",
}


def measure():
    """Read again from the saved views that the Judge would get."""
    import numpy as np
    from PIL import Image, ImageFilter
    def view(name):
        path, = VIEWS.glob(name + "-*.png")
        return np.asarray(Image.open(path).convert("RGB")).astype(int)
    near = lambda a, c, t: np.abs(a - np.array(c)).max(-1) <= t
    grow = lambda m, k: np.asarray(Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.MaxFilter(k))) > 0
    paper, sky, deer = view("papercut"), view("sky"), view("deer")
    left, top, s = 278, 188, 2                                  # the 2x view starts at (278, 188) of the page
    dx, dy = 270 * s, 16 * s                                    # from the left dark tree to the right one
    h, w = paper.shape[:2]
    a, b = paper[:h - dy, :w - dx], paper[dy:, dx:]
    ta, tb = near(a, (42, 58, 123), 2), near(b, (42, 58, 123), 2)
    zone = np.zeros(ta.shape, bool)
    zone[(300 - top) * s:(560 - top) * s, (425 - left) * s:(552 - left) * s] = True
    zone &= ~grow((a.min(-1) >= 200) | (b.min(-1) >= 200), 9)   # moon, white trees, deer and snow in front or around
    off = ((ta & ~grow(tb, 3)) | (tb & ~grow(ta, 3))) & zone
    trees = [int((ta & zone).sum()), int(off.sum())]
    yy, xx = np.mgrid[200:485, 430:600]
    moon = np.unique(sky[200:485, 430:600][np.hypot(xx - 468, yy - 342) < 140], axis=0).tolist()
    white = deer.min(-1) >= 250
    hoof = int(np.flatnonzero(white[:1075, 340:415].any(1)).max())
    below = deer[hoof + 1:, 375]
    border = int(np.flatnonzero(near(below, (64, 110, 226), 40) & (below[:, 2] > 180))[0])
    antlers, body = np.flatnonzero(white[40:300, :860].any(0)), np.flatnonzero(white[520:700, :820].any(0))
    head, foot = int(np.flatnonzero(white[40:300, :860].any(1))[0]) + 40, int(np.flatnonzero(white[900:1085, 600:740].any(1)).max()) + 900
    column = paper[:, (650 - left) * s].sum(-1)
    first = column[26:74:4].tolist()                            # first layer: from its border inwards
    core = np.unique(paper[700:900, 1130:1290].reshape(-1, 3), axis=0, return_counts=True)
    out = {"dark_tree_px_compared_and_off_by_more_than_1px": trees, "moon_colours": moon, "hoof_to_border_css_px": (border + 1) / 4,
           "antlers_to_body_width": round(float((antlers[-1] - antlers[0]) / (body[-1] - body[0])), 3), "antlers_to_deer_height": round((316 - head) / (foot - head), 3),
           "first_layer_sum_rgb_inwards": first, "white_tree_core_share": round(float(core[1].max() / core[1].sum()), 4), "white_tree_core_colour": core[0][core[1].argmax()].tolist()}
    assert trees[0] > 15000 and trees[1] < .02 * trees[0] and moon == [[255, 255, 255]], out
    assert 5 <= out["hoof_to_border_css_px"] <= 12 and .4 <= out["antlers_to_body_width"] <= .7 and .2 <= out["antlers_to_deer_height"] <= .32, out
    assert all(q >= p - 3 for p, q in zip(first, first[1:])) and out["white_tree_core_share"] > .99 and out["white_tree_core_colour"] == [255] * 3, out
    return out


rows = json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
gates = json.loads((RUN / "gate_results.json").read_text(encoding="utf-8"))
budget = json.loads((RUN / "api_budget.json").read_text(encoding="utf-8"))
open_ids = {r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"}
assert len(rows) == 91 and open_ids == set(PASS), open_ids ^ set(PASS)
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
out = {"case_id": "case-265", "subject": "GT", "date": "2026-12-30",
       "user_words": ["GT自检不需要调用接口，而是直接由你来评分即可", "冻结，做到 GT 自检停", "现在你让现有任务中受限于截图方法而没有做的工作全部补做一下", "都按建议做"],
       "run": "paid_runs/GT (release_candidate_01), GitHub Actions captures, 0 API requests, 0 CNY",
       "judge_text_check": {"requests": requests, "with_note": with_note, "differ_from_rules": wrong},
       "measured_on_saved_views": measured,
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "gate_failures": {g["gate_id"]: g["facts"] for g in gates if g["verdict"] != "PASS"},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"], out["judge_text_check"], measured)
