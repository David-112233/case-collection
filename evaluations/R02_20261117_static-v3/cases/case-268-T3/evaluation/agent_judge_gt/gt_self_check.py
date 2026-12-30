"""Agent verdicts for the case-268 GT self-check (2026-12-30), no API. Structure from case-261.

User 2026-12-27 (case-255 thread): "GT自检不需要调用接口，而是直接由你来评分即可"; for this case: "冻结，做到 GT 自检停";
2026-12-30, on screenshots by GitHub Actions: "让现有任务中受限于截图方法而没有做的工作全部补做一下，做完再重新汇报".
The GT run (paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent; GitHub Actions run 52777360786, Chromium 151)
gave the captures, the gates and the program verdicts. The other conditions are judged here one by one against the
frozen check text, from its 29 captures (paid_runs/GT/collection-01), the 3x images of the closed and the opened envelope
(preparation/light_plan/future_crops) and measurements of those pictures.
The GT lost a duplicate <body> tag on 2026-12-30 (user: "都按建议做"). All 29 captures and the 3x images of this run are
pixel-identical to those of run 52714483371, on which the reasons below were written.
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-01.C2": "页面上只有信封和下面一行提示文字，没有标题、按钮或别的物体。",
 "SR-03.C5": "放大图上提示文字是手写花体（Sacramento），字母大多相连。",
 "SR-03.C6": "放大图上笔画约 1 到 2 像素宽，像细笔尖写的。",
 "SR-04.C1": "一个合着的信封，看到的是带三角封口和蝴蝶结的一面。",
 "SR-04.C3": "四条边横平竖直，没有歪斜或透视。",
 "SR-04.C4": "四角都是直角，放大图上看不到圆角。",
 "SR-04.C6": "信封面取样都是 rgb(233,151,140)，没有渐变，封口和折边旁边没有阴影。",
 "SR-05.C1": "封口是尖端朝下的三角形，从信封上边缘盖下来。",
 "SR-05.C2": "封口尖端在信封高度的 52%，正中略偏下。",
 "SR-05.C3": "封口左右对称，尖端在信封左右正中。",
 "SR-05.C4": "封口尖端和内芯下端在放大图上都是圆的。",
 "SR-05.C5": "两条斜边伸到信封左右两边、靠近上边缘的位置，封口上端与信封同宽。",
 "SR-05.C6": "封口外圈和信封都是 rgb(233,151,140)。",
 "SR-05.C7": "放大图上封口边缘有一条略深的细线，能分出封口和下面的信封。",
 "SR-05.C8": "封口里有一块灰绿色的倒三角形内芯。",
 "SR-05.C9": "内芯取样 rgb(163,202,192)，是灰绿色。",
 "SR-05.C10": "内芯上边与信封上边缘重合，宽度是信封的 93%。",
 "SR-05.C11": "内芯下端在信封高度的 41%。",
 "SR-05.C12": "内芯和封口的斜边平行，中间留边从上到下一样宽。",
 "SR-06.C1": "封口下方左右各有一条斜线，从两边向内往上，左右对称。",
 "SR-06.C2": "两条折边线的外端都在信封高度的 80% 处。",
 "SR-06.C3": "两条折边线都倾斜约 45 度。",
 "SR-06.C4": "两条线都到封口的边缘线为止，没有画到封口上面，也没有提前断开。",
 "SR-06.C5": "封口边缘和折边的线都约 1 像素，很细。",
 "SR-06.C6": "线的颜色取样约 rgb(229,132,119)，比信封略深的珊瑚色。",
 "SR-07.C1": "一根横绳从信封左边缘到右边缘，没有断开或伸出。",
 "SR-07.C2": "横绳是水平的，左右两端高差不到 2 像素，只在绳结附近微弯。",
 "SR-07.C3": "横绳在信封高度的 50% 到 51%。",
 "SR-07.C4": "横绳、绳圈和绳尾都是白色。",
 "SR-07.C5": "三处粗细一致，约 2 到 3 像素，是信封宽度的百分之一左右。",
 "SR-07.C6": "细绳完整地画在封口、内芯和折边线前面。",
 "SR-08.C1": "横绳上有一个蝴蝶结，由同样粗细的白绳组成。",
 "SR-08.C2": "放大图上数出两个绳圈。",
 "SR-08.C3": "放大图上数出两根绳尾。",
 "SR-08.C4": "两个绳圈和两根绳尾都从横绳上的同一个绳结伸出。",
 "SR-08.C5": "绳结在信封宽度的 71% 处，约十分之七。",
 "SR-08.C6": "两个绳圈都在绳结处收尖，外端是圆的，呈水滴形。",
 "SR-08.C7": "绳圈里能看到后面的封口和内芯，是空心的。",
 "SR-08.C8": "左边绳圈伸向左上方。",
 "SR-08.C9": "右边绳圈伸向右上方，不接近水平也不竖直。",
 "SR-08.C10": "两个绳圈长约为信封宽度的 25% 和 26%。",
 "SR-08.C11": "两根绳尾都略带弧度，没有卷起来。",
 "SR-08.C12": "左边绳尾伸向左下方，末端在信封宽度的 47% 处。",
 "SR-08.C13": "右边绳尾伸向右下方，末端在信封宽度的 94% 处，没有伸出信封。",
 "DR-01.C1": "点信封下部和点封口，都打开成同一个画面。",
 "DR-02.C1": "打开后信封下移约为信封高度的四成。",
 "DR-02.C2": "打开后信封四角的中心在 x≈628，离页面正中 640 约 12 像素。",
 "DR-02.C3": "信封顺时针倾斜，向右倒。",
 "DR-02.C4": "左右两条边都倾斜约 7 度。",
 "DR-02.C5": "信纸、文字和翻开的封口都跟着信封一起倾斜。",
 "DR-02.C6": "打开后信封下边长约 316 像素，合着时是 320，大小基本不变。",
 "DR-02.C8": "打开后的画面和放大图上看不到横绳和蝴蝶结。",
 "DR-03.C1": "信纸左右两侧各露出一块内壁。",
 "DR-03.C2": "内壁取样 rgb(229,132,119)，是比信封面深的珊瑚色，放大图上能分清里外。",
 "DR-03.C3": "左右各有一片折边从两边靠近上端处斜向中间下方，合成“V”形开口。",
 "DR-03.C4": "左右折边和下方折边都盖在信纸下部的前面。",
 "DR-03.C5": "三片折边都是 rgb(233,151,140)，和合着时的信封面相同。",
 "DR-03.C6": "下方有一片折边，上端是居中的圆尖端。",
 "DR-03.C7": "下方折边的圆尖端在信封高度的 41% 处。",
 "DR-03.C8": "下方折边的边缘线完整，盖在左右折边前面。",
 "DR-03.C9": "下方折边的两条细线仍从信封两边 80% 高度处往上，颜色和粗细与合着时一致。",
 "DR-04.C1": "封口从信封上边缘向上翻开，不再盖在信封前面。",
 "DR-04.C2": "翻开的封口在信纸后面，左右两侧各露出一小块。",
 "DR-04.C3": "封口尖端被信纸挡住，信纸上方看不到。",
 "DR-04.C4": "翻开的封口外圈是 rgb(229,132,119)，与内壁相同。",
 "DR-04.C5": "信纸两侧露出的封口上，靠内的一小块是灰绿色。",
 "DR-05.C1": "一张信纸从信封口向上伸出。",
 "DR-05.C2": "信纸取样 rgb(255,255,255)。",
 "DR-05.C3": "信纸是长方形，露出的上面两角是直角，边缘是直的。",
 "DR-05.C4": "信纸高出信封上边缘约为信封高度的 53%。",
 "DR-05.C5": "信纸宽度约为信封的 83%。",
 "DR-05.C6": "信纸下端插在折边后面，看不到下边缘。",
 "DR-05.C8": "各行左端对齐，右端参差不齐。",
 "DR-05.C9": "文字排成五行，都在信纸里。",
 "DR-05.C10": "文字上方留白约 35 像素，左右两边各留约 20 像素。",
 "DR-05.C11": "文字在露出的信纸的上部，下方留出约 100 像素的空白。",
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
out = {"case_id": "case-268", "subject": "GT", "date": "2026-12-30",
       "user_words": "冻结，做到 GT 自检停",
       "run": "paid_runs/GT (release_candidate_01, GitHub Actions), 0 API requests, 0 CNY",
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"])
