"""Agent verdicts for the case-263 GT self-check (2026-12-27), no API.

User 2026-12-27: "GT自检不需要调用接口，而是直接由你来评分即可" and, for this case, "冻结，做到 GT 自检停". The GT run (paid_runs/GT,
release_candidate_01, Judge cap 0, 0 requests sent) gave the captures, the gates and 148 program verdicts; the other 38 conditions are judged
here one by one against the frozen check text, from the page capture at 1280x900 and the three native views that the Judge would get
(building 2x, portico 4x, left_end 4x). measure() repeats the measurements that the verdicts on colours, borders and shadows rest on.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-02.C6": "马路整片是同一个深灰色（84,84,84），没有任何线条或斑马线。",
 "SR-03.C9": "两棵树的树冠都是上面一个圆、下面左右各一个圆，叠成“品”字形。",
 "SR-03.C11": "两棵树都是右下的圆完整可见，左下的圆右侧被它盖住一块。",
 "SR-03.C12": "两棵树上面的圆只露出上半部分，下半部分被下面两个圆盖住。",
 "SR-03.C18": "左边的树盖住第一、二根柱子的一部分和柱间墙面；右边的树盖住最右边的柱子和两侧的长窗；树干画在草地上面。",
 "SR-04.C1": "主楼屋顶是一整片梯形：上边水平，左右两端在塔楼旁露出向外斜下的边。",
 "SR-04.C4": "屋顶整片只有一个颜色（84,84,84），没有瓦片或条纹。",
 "SR-04.C7": "四个烟囱的底部窄条都落在屋顶上边沿，烟囱全部伸在天空里，没有悬空。",
 "SR-05.C8": "两个老虎窗下端在三层墙面上，上端伸到屋顶里，把白色檐口和下面的淡色条断开。",
 "SR-05.C10": "两个老虎窗的正面上端都是三角形尖顶。",
 "SR-06.C10": "所有长窗（包括老虎窗里的两扇）都是一竖一横两根窗棂，分成四格。",
 "SR-06.C16": "主楼三层六扇、塔楼屋顶两扇、小塔一扇，共九扇小窗都是十字窗棂、四格；竖棂偏左一两个像素是尺寸取整，规则写明不算。",
 "SR-07.C3": "左右塔楼都压在主楼前面，主楼屋顶的两个下角看不到，塔楼与主楼之间没有空隙。",
 "SR-07.C10": "两座塔楼顶上都是三角形尖顶。",
 "SR-07.C13": "两座塔楼的顶点各竖着一根细小尖刺，与塔楼屋顶同为（110,110,110）。",
 "SR-08.C6": "六扇大窗正中的十字粗（4 倍图上约 16 像素），四个大格里的十字细（竖 8、横约 4 像素），明显是两级。",
 "SR-08.C7": "六扇大窗的左右两侧外边都各有一列奶白色小圆点。",
 "SR-08.C9": "小圆点与窗框连在一起，中间没有露出墙面颜色。",
 "SR-08.C10": "六扇大窗的上下两边都是平直的窗框，没有小圆点。",
 "SR-09.C2": "小塔的下部被山墙的两条斜边挡住，两者直接相接，没有空隙。",
 "SR-09.C8": "小塔的白色横条下沿有一段较淡：中间透出塔身的浅黄色，两头伸出的部分透出天空的颜色。",
 "SR-09.C17": "旗子是平直的长方形，整面同一个红色，没有波浪边和图案。",
 "SR-10.C3": "山墙是左右对称的三角形，底边水平。",
 "SR-10.C9": "金黄色只在两条斜边内侧露出两道斜带；底边处浅黄色直接接白边，没有金黄色横条。",
 "SR-10.C14": "钟面上只有两根指针，没有数字和刻度。",
 "SR-10.C15": "钟面上有两根深灰色短粗指针，从中心附近伸出；粗细约为长度的四分之一。",
 "SR-11.C11": "四根柱身两种颜色之间是一条竖直线，两色直接相接，没有过渡。",
 "SR-11.C15": "四个柱头下面的两个角都是大圆角。",
 "SR-11.C16": "四个柱础上面的两个角都是大圆角；被树挡住的角看不到，不影响。",
 "SR-12.C4": "拱窗的顶部是半圆形，玻璃和窗框的上沿都是半圆。",
 "SR-12.C8": "门的顶部是圆拱形。",
 "SR-12.C15": "门的白边在拱顶一段完整露出，左右两侧往下大部分被中间两根柱子挡住，只剩一条细边。",
 "SR-13.C2": "第一片的两条边和第二片的左上边都是笔直、清晰的边，亮暗两色直接相接。",
 "SR-13.C4": "两片阴影里的楼层线和窗户都看得清，楼层线变成（208,138,24），窗框变成灰米色。",
 "SR-13.C12": "屋顶、老虎窗、塔楼、小塔、山墙、柱子、门板和树都没有变暗的部分；图上找不到这些颜色乘以 0.85 后的成片颜色。门的白边和檐口上有阴影，它们不在本条列出的部位里。",
 "SR-14.C1": "整幅画是正面平视的平面图形，没有侧面、屋顶顶面和近大远小。",
 "SR-14.C2": "整页 99.7% 的像素是四十多种纯色，其余是边缘过渡；没有大面积渐变、高光、纹理、模糊阴影或发光。",
 "SR-14.C3": "色块之间直接相接，没有另加的轮廓线；时钟的深色细边、窗框和白边是需求里的部件。",
}


def measure():
    """Read again from the building view the Judge would get (2x)."""
    import numpy as np
    from PIL import Image
    import judge_images
    judge_images.SUBJECT_HTML = str(RUN / "original.html")
    response, work = judge_images.render()
    a = np.asarray(Image.open(work / response["views"]["building"]["file"]).convert("RGB")).astype(int)
    count = lambda q: int((np.abs(a - np.array(q)).max(-1) <= 1).sum())
    parts = {"塔楼墙": (253, 193, 71), "小塔和里层山墙": (255, 208, 76), "外层山墙": (255, 195, 25), "柱身左": (253, 225, 183), "柱身右": (255, 240, 215),
             "门板": (255, 228, 153), "塔楼屋顶": (110, 110, 110), "左树上圆": (50, 153, 78), "左树右下圆": (38, 113, 59), "右树左下圆": (48, 105, 75), "右树右下圆": (90, 171, 97)}
    shaded = {name: [count(c), count([round(v * .85) for v in c])] for name, c in parts.items()}
    colours, n = np.unique(a.reshape(-1, 3), axis=0, return_counts=True)
    flat = float(np.sort(n)[::-1][:45].sum() / n.sum())
    x0, y0 = [2 * v for v in response["views"]["building"]["crop_box_css_px"][:2]]
    at = lambda x, y: a[y - y0, x - x0].tolist()
    # one row of the road, one of the main roof beside the dormer, across the border of a shaft and from the wall over the dots into a window
    road = a[1780 - y0]
    roof = a[1130 - y0:1240 - y0, 660 - x0:760 - x0].reshape(-1, 3)
    shaft = [at(x, 1300) for x in range(1354, 1362)]
    out = {"shaded_px": shaded, "share_of_45_flat_colours": round(flat, 4), "road_colours": np.unique(road, axis=0).tolist(), "roof_colours": np.unique(roof, axis=0).tolist(),
           "shaft_border": shaft, "dot_to_frame": [at(x, 1222) for x in range(478, 492)]}
    assert all(real > 1000 and dark <= 60 for real, dark in shaded.values()), shaded
    assert len(out["road_colours"]) == 1 and len(out["roof_colours"]) == 1 and flat > .99, out
    assert len({tuple(c) for c in shaft}) <= 3 and not any(c == [253, 193, 71] for c in out["dot_to_frame"]), out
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
out = {"case_id": "case-263", "subject": "GT", "date": "2026-12-27",
       "user_words": ["GT自检不需要调用接口，而是直接由你来评分即可", "冻结，做到 GT 自检停"],
       "run": "paid_runs/GT (release_candidate_01), 0 API requests, 0 CNY",
       "judge_text_check": {"requests": requests, "with_note": with_note, "differ_from_rules": wrong},
       "measured_on_building_view": measured,
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"], out["judge_text_check"], measured)
