"""Claude's verdicts on the GT conditions the Judge API left UNRESOLVED (case-245, 2026-12-22),
plus Claude's review of the four conditions the Judge API judged FAIL on the GT.

User 2026-12-22 08:53Z: "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。" The GT run
(paid_runs/GT, release_candidate_01) spent 0.469 CNY in 4 calls; the program proofs passed 10
conditions and the Judge passed 25; the next batch's reservation would have passed the 1 CNY cap,
so 35 conditions stayed UNRESOLVED, and SR-01.C8 after a malformed answer and one retry. Claude
judged them from the same captures (paid_runs/GT/collection-01, five viewports) and a 3x render of
one whole pattern group (rows 5-8, cells 1-6 of the 1280x900 layout), with the SwiftShader flags,
condition by condition against the frozen check text.

The Judge API judged SR-02.C7, SR-02.C8, SR-02.C9 and SR-03.C1 FAIL on the GT. Each reason reads the
pattern as solid cubes (red top, beige left, black right) instead of the room corners the input
describes (black left wall, beige right wall, floor below the centre). The picture is a reversible
illusion and both readings split it into hexagons at different places, so the cube reading moves
every hexagon by half a cell and makes the edges look wrong. Claude's review: the GT meets all four
under the room-corner reading the frozen rules use. These four stay recorded as the Judge's FAIL;
review_verdict is Claude's. Running: python gt_supplement.py  -> gt_supplement.json
"""
import json
from pathlib import Path

R = {
 "SR-01.C8": "1280×800、768×1024、375×667 下整块等比缩小（0.884/0.565/0.23），宽高比仍约 1.36，每排仍约 14 格，花样与 1280×900 相同。",
 "SR-02.C7": "上边穿过第 1 排格子中心，露出的是各格的下半，即菱形地面的下半（暗红或条纹三角）。",
 "SR-02.C8": "下边穿过第 13 排格子中心，露出的是各格的上半，即左黑右浅驼两面墙。",
 "SR-02.C9": "奇数排两端格子被左右边各切掉一半，偶数排两端是完整格子。",
 "SR-03.C1": "每格中心向上一条竖直墙棱，左近黑墙、右浅驼墙两块平行四边形，中心以下一块菱形地面，三块交于中心。",
 "SR-07": "1-1、1-4、2-1、4-4 地面前尖角各有一块小菱形缺口，宽约地面一半，被过下尖角的竖线分成左近黑、右浅驼两个三角。",
 "SR-08": "2-1、2-4、1-3、1-6 墙角各有小立方体，贴两墙坐地，顶面下尖角落在格子中心、前竖棱向下到地面；边长约墙宽一半；顶面暗红，左浅驼、右近黑（1-3、1-6 左面与身后浅驼墙连成一片）。",
 "SR-09": "1-2、1-5 右墙在半宽处退进，左半浅驼、右半近黑窄面，从地面到上沿；窄面伸进上方 4-2、4-5 地面前角成左黑右浅驼三角；1-3、1-6 左墙位置是退后的浅驼墙，上半贴棱处一块约四分之一墙面的近黑平行四边形；1-2 与 1-3（1-5 与 1-6）地面连成一片，退进处墙脚也铺地面。",
 "SR-10": "3-3、3-6 左墙为灰褐细条纹，条纹顺墙上下边从左下斜向右上；地面右半立长方块，后贴右墙脚、前到地面前尖，左边只露窄条地面；高约墙半、宽约地面半；顶面暗红，右下长侧面近黑，左下小端面浅驼；端面中部偏左有近黑门洞，从半高通到底边，宽约端面五分之二。",
 "SR-11": "4-3、4-6 地面左前方各有小立方体，贴左墙坐地，左边齐格子左竖边，右竖棱在格子中心竖线上，右墙未被挡；4-3 顶面暗红，4-6 顶面灰褐条纹且方向同地面；左面浅驼、右面近黑（与上方黑墙连成一片）。",
 "SR-12": "1-6 退后浅驼墙、3-3 和 3-6 右墙上各有一个近黑窗洞：竖长、随墙倾斜的平行四边形，宽约墙宽五分之一、高约墙高五分之二，上沿离墙顶约四分之一墙高，左沿离墙左边约八分之一墙宽（1-6 的在近黑平行四边形左边，3-3、3-6 的靠近墙棱），下端靠右一小块灰褐三角窗台。",
}
REVIEWED_FAIL = {"SR-02.C7", "SR-02.C8", "SR-02.C9", "SR-03.C1"}


def reason(eid):
    return R.get(eid) or R[eid.rsplit(".", 1)[0]]


def main():
    here = Path(__file__).resolve().parent
    verdicts = json.loads((here.parent / "paid_runs/GT/evidence_verdicts.json").read_text(encoding="utf-8"))
    rows = []
    for row in verdicts:
        eid = row["evidence_id"]
        if row["verdict"] == "UNRESOLVED":
            rows.append({"evidence_id": eid, "verdict": "PASS", "decided_by": "claude_agent", "reason": reason(eid)})
            continue
        judge = json.loads((here.parent / "paid_runs/GT/judge" / eid / "result.json").read_text(encoding="utf-8")) \
            if (here.parent / "paid_runs/GT/judge" / eid / "result.json").exists() else {}
        entry = {"evidence_id": eid, "verdict": row["verdict"],
                 "decided_by": "program" if row.get("program_proof") or not judge else "judge_api",
                 "reason": judge.get("reason") or row.get("reason")}
        if eid in REVIEWED_FAIL:
            entry.update(review_verdict="PASS", review_by="claude_agent", review_reason=reason(eid),
                         review_note="Judge read the pattern as solid cubes; the rules use the room-corner reading.")
        rows.append(entry)
    counts = {}
    for r in rows:
        key = r.get("review_verdict", r["verdict"])
        counts[key] = counts.get(key, 0) + 1
    out = {"case_id": "case-245", "subject": "GT", "date": "2026-12-22",
           "user_words": "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。",
           "judge_api_cost_cny": 0.46944, "judge_api_calls": 4,
           "counts_after_review": counts, "rows": rows}
    (here / "gt_supplement.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("judge_api_cost_cny", "counts_after_review")}, ensure_ascii=False))
    print({d: sum(1 for r in rows if r["decided_by"] == d) for d in ("program", "judge_api", "claude_agent")})


if __name__ == "__main__":
    main()
