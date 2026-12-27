"""Agent verdicts for the case-261 GT self-check (2026-12-27), no API. Structure from case-258.

User 2026-12-27 (case-255 thread): "GT自检不需要调用接口，而是直接由你来评分即可"; for this case: "冻结，并开始评测，做到 GT 自检停".
The GT run (paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent) gave the captures, the gates and the
program verdicts; the other conditions are judged here one by one against the frozen check text, from the 1280x900
captures (paid_runs/GT/collection-01), the 3x images of the default view, the turned view and both arrows, pixel
measurements, and the GT's own dimensions for true sizes.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-01.C2": "默认画面里只有楼梯和红球，没有文字、按钮、地面或别的物体；楼梯和球以外的非背景像素为 0。",
 "SR-02.C1": "白色台阶面和两面外墙都看得到，是从斜上方往下看。",
 "SR-02.C2": "台阶面宽 70.7、高 35.4 像素，正好 2:1；朝左上和朝右上的棱边斜度相同。",
 "SR-02.C3": "同方向的棱边互相平行，远处后角的台阶面和近处前角的台阶面一样大。",
 "SR-02.C4": "放大图上所有方柱的竖棱都是竖直的。",
 "SR-03.C2": "左前侧从左角数起，红球在第四级上。",
 "SR-03.C3": "球的底部在台阶面中心略偏下约 4 像素，看上去稳稳落在台阶面中央，没有悬空或陷入。",
 "SR-03.C4": "球径 50 像素，台阶面宽 70.7 像素，约七成。",
 "SR-03.C8": "球周围的台阶面都是纯白，看不到阴影。",
 "SR-03.C9": "球完整盖在台阶面后半部分和后面的深灰内壁上，没有被挡。",
 "SR-04.C1": "14 根方柱紧挨着围成一圈，每根顶面是一级台阶；柱间只有不到一像素的拼接线。",
 "SR-04.C2": "放大图上左前侧数出六级，左后侧六级，角柱两侧都计入。",
 "SR-04.C3": "右前侧三级，右后侧三级，角柱两侧都计入。",
 "SR-04.C4": "露出的台阶面都是同样大小的扁菱形，被挡住的按露出部分推断一致。",
 "SR-04.C5": "两面外墙的下边缘各是一条直线，在前角底端相接。",
 "SR-04.C7": "两面外墙从台阶面一直延伸到底，在最前面的竖棱相接。",
 "SR-04.C8": "每面外墙的柱面在同一平面上，只有极细的拼接线，规则注明不影响。",
 "SR-05.C1": "柱高从后角 2.00 边长起，经左角、前角、右角逐级升到最后一级 4.26 边长，外墙竖棱左、前、右依次变长。",
 "SR-05.C2": "相邻两级的高差都是 0.174 个边长。",
 "SR-05.C3": "高差 0.174 个边长，约六分之一，画面上看得出来。",
 "SR-05.C4": "后角台阶与右后侧最后一级紧挨着，中间没有露出背景。",
 "SR-05.C5": "相接处的深灰窄条与右后侧另一处高差一样宽，后角看上去只高一小级。",
 "SR-06.C1": "所有台阶面取样都是 rgb(255,255,255)，没有渐变。",
 "SR-06.C2": "放大图上台阶面没有线框，只有不到一像素的拼接线，规则注明不影响。",
 "SR-06.C3": "左后侧和左前侧的白色台阶面直接相连，之间没有灰色竖直面。",
 "SR-06.C4": "右前侧台阶之间有中灰窄条，右后侧台阶之间有深灰窄条。",
 "SR-07.C1": "四侧台阶中间是向下凹的空洞，能看到里面的墙。",
 "SR-07.C2": "空洞里看得到左后侧深灰的内壁，和右后侧方柱朝左前方的中灰面。",
 "SR-07.C3": "空洞里只有两种灰，没有黑色背景，也没有底面。",
 "DR-01.C2": "指针在楼梯上和在红球上都出现同一个箭头，各只有一个。",
 "DR-01.C10": "主体是向下弯的弧线，两端向上翘。",
 "DR-01.C11": "箭头尖在左端，指向左上方，右端没有。",
 "DR-01.C12": "箭头尖是两条短直线，里面是空的。",
 "DR-02.C1": "点击楼梯和点击红球后都换成同一个另一侧视角。",
 "DR-02.C2": "红球从左前侧转到右前侧，原来的左角到了最前面，原来的前角到了右边，是逆时针 90 度。",
 "DR-04.C1": "切换后台阶面仍是 70.7×35.4 像素的扁菱形。",
 "DR-04.C2": "切换后球径仍是 50 像素，台阶面大小不变。",
 "DR-05.C1": "切换后左前侧六级、右前侧六级，与默认视角里左后侧、左前侧的级数一致。",
 "DR-05.C2": "左角最低，沿左前侧、右前侧、右后侧逐级升高；左、前、右竖棱约 87、124、162 像素。",
 "DR-05.C3": "最高一级在右后侧末端向左前方拐出，与前一级紧挨。",
 "DR-05.C4": "左后侧没有方柱，最低一级和最高一级隔着大缺口。",
 "DR-05.C5": "最高一级看得到朝左前方的中灰面和朝右前方的深灰面，都从台阶面向下延伸。",
 "DR-05.C6": "最高一级的下部被右前侧的台阶挡住。",
 "DR-05.C7": "传送带下方和台阶之间是纯黑色。",
 "DR-05.C8": "红球在右前侧从前角数起的第四级，底部在台阶面中央附近，是原来那一级。",
 "DR-05.C9": "球完整盖在台阶面后半部分和最高一级的深灰面上。",
 "DR-06.C1": "缺口上有一条带子，一端接最高一级，一端接最低一级。",
 "DR-06.C2": "上端贴着最高一级台阶面的左下边，下端贴着最低一级台阶面的右上边；下端一角被第二级挡住，规则注明不影响。",
 "DR-06.C3": "默认视角的画面和放大图上都看不到带子，另一侧视角里有。",
 "DR-06.C4": "两条长边都是直线，没有弯曲或下垂。",
 "DR-06.C5": "带子上端与最高一级台阶面的左下边一样长；宽度就是一个边长。",
 "DR-06.C6": "看不到带子的侧边，是一张没有厚度的平面。",
 "DR-06.C7": "带子取样 rgb(102,102,102)，比中灰墙 136 暗，比深灰墙 85 略亮。",
 "DR-06.C8": "放大图上数出三条横贯的细线。",
 "DR-06.C9": "三条线间距相同，都是一个边长。",
 "DR-06.C10": "横线取样 rgb(136,136,136)，中灰色。",
 "DR-06.C11": "横线从左上斜向右下，与两端的边平行。",
 "DR-06.C12": "每条线两侧都有一道从 rgb(51,51,51) 渐变到带子颜色的窄暗影，放大图上过渡柔和。",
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
out = {"case_id": "case-261", "subject": "GT", "date": "2026-12-27",
       "user_words": "冻结，并开始评测，做到 GT 自检停",
       "run": "paid_runs/GT (release_candidate_01), 0 API requests, 0 CNY",
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"])
