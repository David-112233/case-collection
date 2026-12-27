"""Agent verdicts for the case-256 GT self-check (2026-12-27), no API.

User 2026-12-27 (case-255 thread): "GT自检不需要调用接口，而是直接由你来评分即可". The GT run (paid_runs/GT,
release_candidate_01, Judge cap 0, 0 requests sent) gave the captures, the gates and 7 program verdicts; the
other 72 conditions are judged here one by one against the frozen check text, from the 1280x900 and 768x1024
full-page captures (paid_runs/GT/collection-01), the two fixed-region zooms, extra crops of A and of the
hole of O, and pixel measurements on the captures.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-01.C3": "768 宽的整页图放大到 1280 宽后与 1280 宽的图对比，只有 0.7% 的像素（色块边缘）明显不同；边框、字母、厚度和叠压关系都同比例缩小。",
 "SR-01.C6": "海报上只有底面、边框和 O、K、A、Y 四个字母，没有标题、小字、图案、按钮或多余的字母。",
 "SR-01.C7": "底面取样为 rgb(16,0,97)，很暗的深蓝紫色。",
 "SR-01.C8": "底面各处取样都是同一个颜色，没有渐变或纹理。",
 "SR-02.C1": "上下左右四边都有边框，只有被 O、A、Y 盖住的地方看不到，不算缺。",
 "SR-02.C5": "外缘就是页面边缘，内缘四个角 (96,96)、(1184,96)、(96,1714)、(1184,1714) 都是直角。",
 "SR-02.C6": "边框取样为 rgb(0,209,232)，亮青蓝色。",
 "SR-02.C7": "边框四边取样都是同一个颜色，没有渐变或深浅分面。",
 "SR-03.C1": "O、K、A、Y 四个大写字母各一个，都认得出来。",
 "SR-03.C2": "四个字母都没有衬线，是几何无衬线体。",
 "SR-03.C3": "K 竖笔宽 222 像素，字母高 672 像素，约三分之一；Y 竖笔 225、O 左右两侧约 228，A 的两条腿粗细相近。",
 "SR-03.C4": "K 的竖笔两端和右下斜笔看得见的底端、A 的两脚、Y 的两臂顶端和竖笔底端都是平直切断的。",
 "SR-03.C5": "K、A、Y 的转角都是尖角，没有圆角。",
 "SR-03.C6": "摆正后的高度 K、A、Y 都是海报高度的 0.371，O 为 0.388（圆形字母略高是正常字形），看上去一样大。",
 "SR-03.C7": "四个字母的高度为海报高度的 0.37–0.39，约五分之二。",
 "SR-03.C8": "宽度占海报宽度 O 0.59、K 0.55、A 0.63、Y 0.57，都超过一半。",
 "SR-03.C9": "O 孔的长轴上端偏右，K 竖笔上端偏右，A 顶边左高右低，三个都是顺时针倾斜。",
 "SR-03.C10": "字母边缘清晰，没有另加的描边；放大图上 O 与 K 相接处一条发丝般的橙色细线是 O 的侧面边缘，不是描边。",
 "SR-03.C11": "字母周围没有模糊的阴影或发光，图上 99.3% 的像素是五种纯色，其余是边缘抗锯齿。",
 "SR-04.C1": "四个字母的正面之外都有沿斜向伸出的侧面。",
 "SR-04.C2": "放大图上四个侧面都与正面相连，是完整的一块，没有缝隙或分层。",
 "SR-04.C3": "侧面的远端边与正面的边平行等长，没有透视收缩。",
 "SR-04.C4": "侧面伸出的长度 O 约 58、K 约 58、A 约 58、Y 约 59 像素，基本相同。",
 "SR-04.C5": "约 58 像素对笔画 222 像素，约 0.26，约四分之一。",
 "SR-04.C6": "四个字母的正面各是一种均匀的颜色，没有渐变或高光。",
 "SR-04.C7": "四个字母的侧面各是一种均匀的颜色，O、A 孔内的内壁与外侧同色，不分明暗。",
 "SR-05.C1": "O 和 A 的正面都是 rgb(255,213,0)，明黄色。",
 "SR-05.C2": "K 的正面为 rgb(255,132,0)，橙色，与明黄、橙红都分得开。",
 "SR-05.C3": "Y 的正面为 rgb(255,77,0)，橙红色，与橙色分得开。",
 "SR-05.C4": "K 和 Y 的侧面都是 rgb(255,213,0)，明黄色。",
 "SR-05.C5": "A 的侧面为 rgb(255,132,0)，橙色。",
 "SR-05.C6": "O 的侧面为 rgb(255,77,0)，橙红色。",
 "SR-06.C1": "O 在左上，K 在它右边，A 在它下面。",
 "SR-06.C2": "O 的正面顶端在 207 像素处，K 的正面顶端在 127、侧面顶端被上边框盖住；O 比 K 低。",
 "SR-06.C3": "O 的左端在 27 像素处，落在左边框（0–96）范围内，没有碰到页面左边缘。",
 "SR-06.C4": "O 的正面宽约 757、高约 706 像素，接近正圆、略宽。",
 "SR-06.C5": "孔的中心 (405,559)，O 正面的中心约 (405,560)，在正中。",
 "SR-06.C6": "孔宽约 304 像素，为字母宽度的 0.40。",
 "SR-06.C7": "孔高约 335 像素，为字母高度的 0.47，接近一半。",
 "SR-06.C8": "从图上量孔的长轴，偏离竖直 10.0 度。",
 "SR-06.C9": "O 的外圈在右侧和下侧露出一道橙红色的月牙形侧面，伸向右下方。",
 "SR-06.C10": "O 的孔内左上侧有一道橙红色的月牙形内壁。",
 "SR-06.C11": "孔是通的，内壁以外看到深蓝紫色底面。",
 "SR-07.C1": "K 在右上，O 的右边。",
 "SR-07.C2": "K 顶端的黄色侧面碰到上边框内缘，左上角被切掉一点；橙色正面完整。",
 "SR-07.C3": "右上斜笔和右下斜笔都伸到右边框，在内缘 1184 像素处竖直中断。",
 "SR-07.C4": "放大图上，O 的右下方露出一小块橙色，是 K 竖笔的底端。",
 "SR-07.C5": "从图上量竖笔右缘，偏离竖直 13.0 度。",
 "SR-07.C6": "黄色侧面露在竖笔的左侧和顶端、右上斜笔的上侧、右下斜笔的左侧，伸向左上方。",
 "SR-08.C1": "A 在左下，O 的下方。",
 "SR-08.C2": "A 的顶端与 O 的下沿之间有一条约 30 像素的深色窄缝，不相碰。",
 "SR-08.C3": "A 的顶端是一条约 220 像素长的平边，不是尖顶。",
 "SR-08.C4": "A 的横笔上方有一个小三角形的孔。",
 "SR-08.C5": "A 顶边两端 (340,1001) 到 (559,1043)，倾斜约 10.9 度。",
 "SR-08.C6": "橙色侧面露在 A 的顶端、右腿的右侧和左腿的右侧，伸向右上方。",
 "SR-08.C7": "三角孔内左侧和下侧各有一条橙色内壁。",
 "SR-08.C8": "A 的左脚伸到页面左边缘，在 1493–1619 像素处被切断。",
 "SR-08.C9": "A 的右脚最低处在 1758 像素，伸进下边框（1714–1810），离页面底边还有约 52 像素。",
 "SR-09.C1": "Y 在右下，A 的右边。",
 "SR-09.C2": "Y 占 920–1623 像素，A 占 978–1758 像素，Y 整体更高。",
 "SR-09.C3": "Y 两臂的顶端都在 920 像素处，竖笔底端是水平的，没有旋转。",
 "SR-09.C4": "竖笔左右两缘都是上端偏右，向右倾斜。",
 "SR-09.C5": "从图上量竖笔两缘，都是 4.0 度。",
 "SR-09.C6": "黄色侧面露在左臂的左侧、右臂靠缺口的一侧、竖笔的左侧和底端，伸向左下方。",
 "SR-09.C7": "Y 右臂伸到页面右边缘，顶端的尖角在 920–952 像素处被切掉一点。",
 "SR-09.C8": "Y 的最低处在 1623 像素，离下边框内缘 1714 还有约 90 像素。",
 "SR-10.C1": "O 盖住左边框，A 盖住左边框和下边框，Y 盖住右边框。",
 "SR-10.C2": "K 在上边框和右边框的内缘处被盖住，边框上看不到 K。",
 "SR-10.C3": "O 的黄色正面和橙红色侧面盖住 K 竖笔的左侧和下部。",
 "SR-10.C4": "Y 左臂的黄色侧面盖住 A 的右上角，Y 竖笔的左下角盖住 A 右腿的橙色侧面，两处都是 Y 在前。",
 "SR-10.C5": "放大图上，Y 左臂顶端的黄色侧面压住 O 下沿的橙红色侧面，Y 在前。",
 "SR-10.C6": "放大图上，K 右下斜笔的最低处在右边框旁与 Y 右臂顶端碰在一起，没有空隙。",
}

rows = json.loads((RUN / "evidence_verdicts.json").read_text(encoding="utf-8"))
gates = json.loads((RUN / "gate_results.json").read_text(encoding="utf-8"))
budget = json.loads((RUN / "api_budget.json").read_text(encoding="utf-8"))
open_ids = [r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"]
assert set(open_ids) == set(PASS) and len(PASS) == len(open_ids), set(open_ids) ^ set(PASS)
assert not budget["attempts"]
# The text really sent to the Judge: the 11 rule notes and the 4 case waivers are in, every other condition is unchanged.
ROOT = HERE.parents[5]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/case_tools/evaluation_common"), str(HERE.parent / "preparation")]
import judge_notes  # noqa: E402
from build_light_plan import UPRIGHT_NOTES  # noqa: E402
rules = json.loads((HERE.parents[1] / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
requests, with_note, wrong = judge_notes.check_run(RUN, rules, UPRIGHT_NOTES)
assert (requests, with_note, wrong) == (len(PASS), 11 + len(UPRIGHT_NOTES), []), (requests, with_note, wrong)
verdicts = [{"evidence_id": r["evidence_id"], "verdict": "PASS" if r["evidence_id"] in PASS else r["verdict"],
             "decided_by": "claude_agent" if r["evidence_id"] in PASS else "program",
             "reason": PASS.get(r["evidence_id"], r["reason"])} for r in rows]
out = {"case_id": "case-256", "subject": "GT", "date": "2026-12-27",
       "user_words": "GT自检不需要调用接口，而是直接由你来评分即可",
       "run": "paid_runs/GT (release_candidate_01), 0 API requests, 0 CNY",
       "judge_text_check": {"requests": requests, "with_note": with_note, "differ_from_rules": wrong},
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"])
