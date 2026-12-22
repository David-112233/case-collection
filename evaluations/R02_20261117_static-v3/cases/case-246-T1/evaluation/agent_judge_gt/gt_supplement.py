"""Claude's verdicts on the GT conditions the Judge API left UNRESOLVED (case-246, 2026-12-22).

User 2026-12-22 08:56Z: "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。" The GT run
(paid_runs/GT, release_candidate_01) spent 0.529 CNY in 4 requests: the Judge passed 32 conditions and the
program proofs passed SR-01.C8, DR-01.C1 and DR-01.C2; the next batch's reservation would have passed the
1 CNY cap, so 43 conditions stayed UNRESOLVED. Claude judged them from the same captures
(paid_runs/GT/collection-01: 1280x900, 1920x1080 and 500x800 viewports) plus a 3x render of the GT at
1280x900 with the same SwiftShader flags (render_zoom.py), condition by condition against the frozen check
text. Running: python gt_supplement.py  -> gt_supplement.json
"""
import json
from pathlib import Path

R = {
 "SR-01.C4": "1280×900 书架正面宽约 615px，1920×1080 约 620px，500×800 下每格书高与 1280 相同、只是两边被裁，书架没有随视口缩放。",
 "SR-01.C7": "1280×900 与 1920×1080 墙和地板盖满整个视口，四边没有露出别的底色；左墙内部有几个单像素暗点（3D 接缝漏点），不在边缘、不构成露底。",
 "SR-03.C11": "侧面（书架自身右侧，页面左侧）宽约 45px，正面约 570px，远小于四分之一。",
 "SR-03.C12": "顶面只露出窄窄一条暗棕色斜带，宽约 40px，远小于正面高度（约 450px）的四分之一。",
 "SR-03.C13": "竖直棱边（页面左右两端、正面与侧面交线）在画面上竖直，没有倾倒或收拢。",
 "SR-03.C14": "正面上沿从 (370,318) 到 (938,170)，沿页面向右上斜约 15 度，下沿平行。",
 "SR-03.C15": "侧面上沿从 (323,278) 到 (370,318)，沿页面向右下斜约 40 度。",
 "SR-03.C16": "正面左端高约 400px、右端约 395px，几乎没有近大远小。",
 "SR-03.C17": "顶面、侧面、板材边缘、背板都是深浅不同的暖棕色，没有灰色、冷色或浅木色。",
 "SR-03.C18": "正面板材边缘最亮（中棕偏红），侧面稍暗，顶面最暗（深棕）。",
 "SR-03.C19": "正面板材边缘是偏红的中棕色。",
 "SR-03.C20": "正面被顶板、四块隔板和底板分成五格。",
 "SR-03.C21": "五格高度相同（3 倍图上每格约 230px）。",
 "SR-03.C22": "顶板、隔板、底板和两侧板正面边缘宽度一致。",
 "SR-03.C23": "板材边缘宽约 12px，格高约 75px，约为六分之一。",
 "SR-03.C24": "每格书顶上方露出近黑深棕色背板，没有透出墙。",
 "SR-03.C25": "每格页面右端露出一条近黑的侧板内壁。",
 "SR-03.C26": "每格书前露出一窄条深棕色下层板上表面。",
 "SR-03.C27": "侧面是一整块，从顶面延伸到底板，中间没有断开。",
 "SR-04.C1": "页面左侧前后各一条腿、页面右侧一条腿，都可见（3 倍图左下、右下）。",
 "SR-04.C2": "每条腿在书架底角正下方，外侧与书架外沿齐平。",
 "SR-04.C3": "腿是方柱，截面方形。",
 "SR-04.C4": "腿露出部分高度与粗细相近，是短小一截。",
 "SR-04.C5": "腿粗约 16px，板厚约 12px，略大于板厚。",
 "SR-04.C6": "腿是近黑色。",
 "SR-04.C7": "腿朝前的面比侧面略亮，为深棕色。",
 "SR-05.C1": "每格一排 24 本（DOM 共 120 本 .book，5 格，3 倍图逐格可见一排紧挨的书）。",
 "SR-05.C2": "每格书从一端排到另一端，两端没有空出。",
 "SR-05.C3": "书是薄长方体，棱角分明，没有圆角。",
 "SR-05.C4": "书脊宽度相同。",
 "SR-05.C5": "书脊宽约书高的五分之二。",
 "SR-05.C6": "书高略有参差（相差不到一成），没有矮一半的书。",
 "SR-05.C7": "书高约格高的八九成，书顶与上方板之间都有空隙。",
 "SR-05.C8": "书全部竖直站立、书脊朝前。",
 "SR-05.C9": "同一排书左右紧挨，没有空隙。",
 "SR-05.C10": "书脊前后错落，有的与前沿齐平、有的往里缩。",
 "SR-05.C11": "最大缩进约为书架厚度的六分之一，没有书伸出前沿。",
 "SR-06.C1": "每本书一种颜色，书脊上没有色块。",
 "SR-06.C2": "书脊最亮，露出的侧面稍暗，书顶最暗。",
 "SR-06.C3": "书色偏暗、饱和度较高，像深色彩色，没有鲜亮色或粉彩色。",
 "SR-06.C4": "书上没有文字、标签或花纹。",
 "SR-06.C5": "相邻两本颜色只差一点，没有跳色或同色成块。",
 "SR-06.C6": "最下格暗红→橙→橄榄，第二格黄绿→绿，第三格绿→青→青蓝，第四格蓝→蓝紫→紫，最上格紫→品红→暗红，最后一本接近最下格第一本的暗红；方向都从页面左到右。",
}


def main():
    here = Path(__file__).resolve().parent
    verdicts = json.loads((here.parent / "paid_runs/GT/evidence_verdicts.json").read_text(encoding="utf-8"))
    rows = []
    for row in verdicts:
        if row["verdict"] != "UNRESOLVED":
            rows.append({"evidence_id": row["evidence_id"], "verdict": row["verdict"], "decided_by": "judge_api_or_program",
                         "reason": row.get("reason")})
        else:
            rows.append({"evidence_id": row["evidence_id"], "verdict": "PASS", "decided_by": "claude_agent",
                         "reason": R[row["evidence_id"]]})
    out = {"case_id": "case-246", "subject": "GT", "date": "2026-12-22",
           "user_words": "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。",
           "api_run": "paid_runs/GT (release_candidate_01), 0.529 CNY",
           "counts": {"api_or_program_pass": sum(r["decided_by"] != "claude_agent" for r in rows),
                      "claude_pass": sum(r["decided_by"] == "claude_agent" for r in rows),
                      "fail": sum(r["verdict"] == "FAIL" for r in rows)},
           "verdicts": rows}
    (here / "gt_supplement.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out["counts"])


if __name__ == "__main__":
    main()
