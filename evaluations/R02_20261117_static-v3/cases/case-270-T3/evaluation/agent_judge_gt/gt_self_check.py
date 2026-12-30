"""Agent verdicts for the case-270 GT self-check (2026-12-30), no API. Structure from case-258.

User 2026-12-27 (case-255 thread): "GT自检不需要调用接口，而是直接由你来评分即可"; for this case: "冻结，做到 GT 自检停";
2026-12-30, captures by GitHub Actions: "让现有任务中受限于截图方法而没有做的工作全部补做一下".
The GT run (paid_runs/GT, release_candidate_01, Judge cap 0, 0 requests sent) gave the captures, the gates and the
program verdicts; the other conditions are judged here one by one against the frozen check text, from the captures
(paid_runs/GT/collection-01), the 3x images of the ornament and the button in the default and the clicked state, colour
samples of these images, and the GT's own dimensions for true sizes (block 40, base top 360, wire frame 280).
Running: python agent_judge_gt/gt_self_check.py  -> agent_judge_gt/gt_self_check.json
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "paid_runs/GT"
PASS = {
 "SR-02.C1": "底座和方块的顶面都看得到，竖直的正面和侧面也看得到，是从斜上方俯视。",
 "SR-02.C2": "有文字的正面朝画面左下方，右边能看到侧面，底座最近的角在前方偏右（约 x=720）。",
 "SR-02.C3": "爱心右端的方块比左端略大，底座近的边也比远的边长，变形不夸张。",
 "SR-02.C8": "375×667 和 1280×640 下摆件整体按比例缩小，底座四个角都在画面里；1280×640 时只有影子最下面的尖碰到页面底边，底座没有被切。",
 "SR-03.C1": "爱心下面有一块扁平的正方形底座。",
 "SR-03.C2": "底座侧面往外斜，底边比顶面的边长一圈，像矮棱台。",
 "SR-03.C3": "放大图上底座的边和角都是直棱，没有圆角。",
 "SR-03.C4": "底座顶面边长 360，爱心宽 280，约 1.29 倍。",
 "SR-03.C5": "底座高约 26，不到一个方块（40），看得出厚度。",
 "SR-03.C6": "取样：顶面 rgb(33,32,36) 到 (4,4,5)，正面 (25,24,26) 到 (3,3,4)，侧面 (19,18,20) 到 (2,2,2)，都是深灰到黑。",
 "SR-03.C7": "顶面与正面、正面与侧面的交界处明暗不同（如 31 对 19、3 对 19），三个面分得开。",
 "SR-03.C8": "顶面和正面都从画面左侧的深灰平滑变到右侧的黑色。",
 "SR-03.C9": "侧面近端约 19，中间约 11，远端约 2，由近到远变黑。",
 "SR-03.C10": "默认状态下底座顶面只有渐变，没有纹理和网格。",
 "SR-04.C1": "底座上的文字是“Heart”。",
 "SR-04.C2": "文字在朝左下的正面上，中心与这一面对角线的交点只差几个像素（3 倍图上约 (525,1085) 对 (535,1082)）。",
 "SR-04.C3": "文字沿着正面的斜度一起向右下倾斜，贴在面上。",
 "SR-04.C4": "字高约为正面高度的三分之一，上下都留有空。",
 "SR-04.C5": "文字取样 rgb(82,82,82)，是没有色彩的灰，在近黑的面上认得出来。",
 "SR-04.C6": "字形是无衬线的 Lato。",
 "SR-05.C1": "底座下方有一片影子。",
 "SR-05.C2": "影子沿正面和右侧面的下边都露出来。",
 "SR-05.C3": "露出的一条与底座侧面的高度差不多宽，没有大片铺开。",
 "SR-05.C4": "影子取样 rgb(13,18,24)，旁边背景 (23,33,45)，比背景暗；与底座正面的灰黑色之间有清楚的分界。",
 "SR-05.C5": "放大图上影子的边是清晰的直线，没有模糊。",
 "SR-06.C1": "底座上是由彩色正方体拼成的像素风格立体爱心。",
 "SR-06.C2": "所有方块边长都是 40，画面上只有透视带来的大小差别。",
 "SR-06.C3": "相邻方块紧挨着，放大图上只有极细的拼接线，规则注明不影响。",
 "SR-06.C4": "从顶面看，爱心前后只有一个方块厚。",
 "SR-06.C5": "爱心竖直立着，尖朝下。",
 "SR-06.C6": "最下面的方块在底座顶面的正中。",
 "SR-06.C7": "最下面方块的底边高度与底座顶面相同，画面上正好落在面上。",
 "SR-06.C8": "爱心正面与有文字的一面朝向相同，横向棱边与底座的边平行。",
 "SR-06.C9": "露在外面的顶面和侧面都画出来了，没有缺面。",
 "SR-06.C10": "同一方块取样，如黄色：顶面 (255,234,167)、正面 (204,187,134)、侧面 (153,140,100)，依次变暗。",
 "SR-06.C12": "方块没有描边，只有极细的拼接线，规则注明不影响。",
 "SR-06.C13": "爱心附近的底座顶面取样仍是平滑渐变，没有投影。",
 "SR-06.C14": "爱心盖在底座后方的边缘上，遮挡正确。",
 "SR-07.C1": "从上到下数出 6 行，没有多余的行。",
 "SR-07.C2": "第一行 4 个，在第 2、3 格和第 5、6 格，中间和两端各空一格。",
 "SR-07.C3": "第二、三行都是连续 7 个。",
 "SR-07.C4": "第四行 5 个，在第 2 至 6 格。",
 "SR-07.C5": "第五行 3 个，在第 3 至 5 格。",
 "SR-07.C6": "最下面一行 1 个，在第 4 格。",
 "SR-08.C1": "列出的 10 格都是粉色。",
 "SR-08.C2": "第二行第 3、5 格和第四行第 4 格是玫红色，明显比粉色深。",
 "SR-08.C3": "第一行第 2 格和第二行第 1 格是薄荷绿。",
 "SR-08.C4": "第一行第 3 格和第三行第 1 格是浅青色，与薄荷绿、天蓝色分得开。",
 "SR-08.C5": "第二行第 4 格和第四行第 2 格是天蓝色。",
 "SR-08.C6": "第一行第 5 格和第五行第 3 格是淡紫色。",
 "SR-08.C7": "第一行第 6 格和第六行第 4 格是浅黄色。",
 "SR-08.C8": "第二行第 7 格和第五行第 5 格是浅粉橙色，与旁边的珊瑚红分得开。",
 "SR-08.C9": "第三行第 7 格和第四行第 6 格是珊瑚红色，与粉色分得开。",
 "SR-08.C10": "上沿和下沿两遍从左往右都是薄荷绿、浅青、天蓝、淡紫、浅黄、浅粉橙、珊瑚红。",
 "SR-09.C6": "放大图上按钮边缘的底色直接变到背景，没有边框线。",
 "SR-09.C7": "按钮四周的背景取样与别处一致，没有投影或外发光。",
 "DR-02.C1": "点击后爱心周围出现立方体形状的线框。",
 "DR-03.C1": "线框由小立方体格子组成，格子边长 40，与方块一样大。",
 "DR-03.C2": "放大图上宽、深、高各数出 7 格。",
 "DR-03.C3": "里面的格线也画了出来，透过前面的线能看到后面层层的线。",
 "DR-03.C4": "线框在底座顶面正中，四周各留出 40，正好一格，没有伸出底座。",
 "DR-03.C5": "线框的边与底座的边平行，远处的格子更小，与摆件是同一个透视。",
 "DR-03.C6": "方块的边与格线对齐，正好落在格子里。",
 "DR-03.C7": "爱心在前后 7 格的第 4 格，前后各有 3 格。",
 "DR-03.C8": "爱心最上面一行的上方还有一层空格。",
 "DR-03.C9": "格线是约一像素的实线。",
 "DR-03.C12": "竖线一直到底座的顶面为止，没有悬空，也没有穿过底座。",
 "DR-03.C13": "放大图上方块正面有淡淡的格线横过。",
 "DR-03.C14": "方块上只看到前面的线，后面的线被挡住，方块仍不透明。",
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
out = {"case_id": "case-270", "subject": "GT", "date": "2026-12-30",
       "user_words": "冻结，做到 GT 自检停",
       "run": "paid_runs/GT (release_candidate_01), captured by GitHub Actions, 0 API requests, 0 CNY",
       "gates": {g["gate_id"]: g["verdict"] for g in gates},
       "counts": {f"{who} {verdict}": n for (who, verdict), n in Counter((v["decided_by"], v["verdict"]) for v in verdicts).items()},
       "verdicts": verdicts}
(HERE / "gt_self_check.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["counts"], out["gates"])
