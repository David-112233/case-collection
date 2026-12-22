"""Case-246 R02 round score (2026-12-22, rules manual_v1 frozen 08:57Z, release_candidate_01): module scoring.

Reads paid_runs/<model> (Judge API runs, each under the user's 3 CNY per-output cap) and writes
round_final_score.json with two scores per model:
- pipeline: the Judge/program verdicts as they are; UNRESOLVED charges nothing.
- proposed: pipeline plus Claude's review proposals in ADJ (Judge misses checked against the run's own
  screenshots and the output source). Status USER_CONFIRMED_ADJUDICATIONS: the user chose these on
  2026-12-22 09:29Z ("用建议分"), so the proposed score is the final score.
Scoring (eval_rules.json score_modules): D = sum over modules of max(0, cap - deductions); caps M1 page 1,
M2 room 1, M3 bookcase 3.5, M4 books 4.5; Final = max(0, D - 2 x ordinary gate violations). No gate failed.
Bands (DEC-052): light 0.25-0.75, medium 0.75-1.25, severe 1.25-1.75. Run directories are not modified.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
MODULES = RULES["score_modules"]["modules"]
SUBJECTS = ("kimi-k3", "qwen3.8-max", "deepseek-v4-pro-0813")

# evidence_id -> (verdict, level, deduction, reason)
ADJ = {
 "kimi-k3": {
  "SR-05.C1": ("PASS", None, 0, "流水线 UNRESOLVED（Judge 数不清）。源码 ROWS=5、COLS=24，每格画 24 本，截图上每格书从一端排到另一端。"),
  "SR-03.C15": ("FAIL", "medium", 1.0, "流水线 PASS。画面上书架侧面（页面右侧的黑色斜块）上下边沿沿页面向右上斜，条文要求向右下斜约 40 度，写明向上斜不满足。"),
  "SR-03.C27": ("FAIL", "medium", 0.75, "流水线 PASS。没有整块侧面：页面右侧是五块各自独立的黑色斜块（源码是每格内壁伸出正面），格与格之间断开，露出正面板边；条文写明中间断开不满足。"),
  "SR-06.C5": ("FAIL", "light", 0.5, "流水线 PASS。源码明度按 30+8·sin(1.7·序号) 摆动，相邻两本明度差最多约 16 个百分点，截图上一亮一暗交替明显（如最上格左端），属于条文说的明显跳色；色相顺序本身是渐变的，取轻档中段。"),
 },
 "qwen3.8-max": {
  "SR-01.C2": ("FAIL", "severe", 1.75, "流水线 UNRESOLVED。源码 FY=-18，书架整个画在画布上方之外，画面上没有书架；采证完整，缺失是输出造成的，按缺失判 FAIL（与同份 C4–C6 同档）。"),
  "SR-01.C3": ("FAIL", "severe", 1.75, "同 SR-01.C2，书架不在画面上。"),
  "SR-02.C1": ("FAIL", "light", 0.25, "流水线 UNRESOLVED。后墙本身是竖直的灰褐墙面，但书架不在画面上，看不出与书架背面平行；依赖书架的那一半按输出缺失判 FAIL，取轻档下沿。"),
  "SR-02.C2": ("PASS", None, 0, "流水线 UNRESOLVED。后墙占页面左侧和上方大部分，延伸到左边缘（上边缘被画布上下的深色边条隔开，已在 SR-01.C7 扣过）；书架缺失不影响本条要看的墙面范围。"),
 },
 "deepseek-v4-pro-0813": {
  "SR-03.C14": ("FAIL", "medium", 1.0, "流水线 PASS。书架正面上下边沿在画面上完全水平（板边 y 不随 x 变），条文写明水平不满足；与 Kimi 同一事实同一档值。"),
  "SR-03.C15": ("FAIL", "medium", 1.0, "流水线 PASS。侧面在页面右侧，上沿从 (960,135) 到 (1049,60)，沿页面向右上斜，条文写明向上斜不满足。"),
  "SR-01.C7": ("FAIL", "light", 0.5, "流水线 PASS。后墙宽 70% 又被 clip-path 裁掉三成，只盖到页面约 49% 宽；49%–70% 之间露出场景底色（浅米色），从页面上边缘一直到地板，属于画面边缘露出别的底色。"),
  "SR-02.C8": ("FAIL", "light", 0.5, "流水线 PASS。墙角线是一条贯穿整页的 2px 竖线，在地板上一直画到页面下边缘；两面墙之间隔着一段底色，没有在这条线上相交。"),
  "SR-04.C7": ("FAIL", "light", 0.25, "流水线 UNRESOLVED（腿太小）。三条腿各只画成一个约 12px 的纯色小方块，只有一个面，看不出朝前的面比其他面亮；采证完整，取轻档下沿。"),
  "SR-05.C5": ("PASS", None, 0, "流水线 UNRESOLVED。书脊宽 18–30px、书高约 100px，比值约四分之一左右，没有接近书高或细成一条线；宽度不一已在 SR-05.C4 扣过。"),
 },
}


def scores(rows):
    out, total = {}, 0
    for m in MODULES:
        d = sum(r["deduction"] for r in rows.values() if r["verdict"] == "FAIL" and r["evidence_id"].split(".")[0] in m["requirements"])
        v = max(0.0, m["cap"] - d)
        out[m["id"]] = {"cap": m["cap"], "deductions": round(d, 3), "score": round(v, 3)}
        total += v
    return out, round(total, 3)


def main():
    result = {"case_id": "case-246", "round": "R02_20261117_static-v3",
              "release": "evaluation/runtime/release_candidate_01.json",
              "rules": "rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 08:56Z 冻结，78 条，模块上限 1/1/3.5/4.5）",
              "status": "USER_CONFIRMED_ADJUDICATIONS", "user_words": "用建议分（2026-12-22 09:29Z）",
              "final_scores": {},
              "modules": MODULES, "subjects": {}}
    gt = json.loads((HERE / "agent_judge_gt/gt_supplement.json").read_text(encoding="utf-8"))
    result["gt"] = {"counts": gt["counts"], "note": "GT 78 条全过：接口与程序 35 条，Claude 补判 43 条（用户允许）"}
    for s in SUBJECTS:
        run = HERE / "paid_runs" / s
        verdicts = json.loads((run / "evidence_verdicts.json").read_text(encoding="utf-8"))
        scored = {e["evidence_id"]: e for e in json.loads((run / "score_result.json").read_text(encoding="utf-8"))["evidence_scores"]}
        gates = json.loads((run / "gate_results.json").read_text(encoding="utf-8"))
        assert all(g["verdict"] == "PASS" for g in gates), s
        pipe = {}
        for v in verdicts:
            e = scored.get(v["evidence_id"], {})
            pipe[v["evidence_id"]] = {"evidence_id": v["evidence_id"], "verdict": v["verdict"],
                                      "level": e.get("level"), "deduction": e.get("deduction") or 0}
        prop = {k: dict(v) for k, v in pipe.items()}
        changes = []
        for eid, (verdict, level, ded, reason) in ADJ[s].items():
            changes.append({"evidence_id": eid, "pipeline": pipe[eid]["verdict"], "proposed": verdict,
                            "level": level, "deduction": ded, "reason": reason})
            prop[eid].update(verdict=verdict, level=level, deduction=ded)
        assert not [k for k, v in prop.items() if v["verdict"] == "UNRESOLVED"], s
        pm, pt = scores(pipe)
        qm, qt = scores(prop)
        budget = json.loads((run / "api_budget.json").read_text(encoding="utf-8"))
        result["subjects"][s] = {
            "judge_cost_cny": round(sum(a.get("cost_cny", 0) for a in budget["attempts"]), 4),
            "gates": "G1-G5 PASS",
            "pipeline": {"counts": {k: sum(v["verdict"] == k for v in pipe.values()) for k in ("PASS", "FAIL", "UNRESOLVED")},
                         "modules": pm, "final": pt},
            "proposed": {"modules": qm, "final": qt, "changes": changes}}
        result["final_scores"][s] = qt
        print(s, "pipeline", pt, "proposed", qt)
    (HERE / "round_final_score.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
