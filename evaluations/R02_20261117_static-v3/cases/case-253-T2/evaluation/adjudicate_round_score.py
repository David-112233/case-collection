"""Case-253 R02 round score (2026-12-22, rules manual_v1 frozen 09:10Z, release_candidate_01): module scoring.

Reads paid_runs/<model> (Judge API runs, each under the user's 3 CNY per-output Judge cap) and writes
round_final_score.json with two scores per model:
- pipeline: the Judge/program verdicts as they are; UNRESOLVED charges nothing.
- proposed: pipeline plus Claude's review in ADJ, checked against each run's own screenshots and the output source.
  Status USER_CONFIRMED_ADJUDICATIONS: the user chose these on 2026-12-22 09:50Z ("用建议分"), so the proposed
  score is the final score. Review rules (same as case-243's second pass, which the user confirmed): a downstream condition fails only when the
  part it needs is confirmed missing (DEC-029), then at the light band's lower bound 0.25; one fact is charged once
  (a second condition hit by the same fact is DUPLICATE, no deduction); what is only unseen is not charged.
deepseek: the first run's first Judge request came back BILLING_UNKNOWN (0.77 CNY held) and no other request was sent;
the 72 unanswered conditions were re-run alone in deepseek-v4-pro-0813_retry02 (same cap). Conditions still UNRESOLVED
after that were judged by Claude (in ADJ).
Scoring (eval_rules.json score_modules): D = sum over modules of max(0, cap - deductions); caps M1 0.5, M2 0.5, M3 9;
Final = max(0, D - 2 x ordinary gate violations). No gate failed. Bands (DEC-052): light 0.25-0.75, medium 0.75-1.25,
severe 1.25-1.75. Run directories are not modified.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = json.loads((HERE.parent / "rules_drafts/manual_v1/eval_rules.json").read_text(encoding="utf-8"))
MODULES = RULES["score_modules"]["modules"]
SUBJECTS = ("kimi-k3", "qwen3.8-max", "deepseek-v4-pro-0813")
RETRY = {"deepseek-v4-pro-0813": ("deepseek-v4-pro-0813_retry02", "preparation/supplement_deepseek_retry02.json")}
DUP = "DUPLICATE"

# evidence_id -> (verdict, level, deduction, reason); verdict DUPLICATE = same fact as another charged condition
ADJ = {
 "kimi-k3": {
  "SR-03.C1": ("FAIL", "medium", 1.0, "流水线 PASS。外壳左上方画了一整块灰蓝侧壁（源码把“前侧面”画在小键盘自身的左边 x=-252..-308），画面上看到的是左侧面；右侧面（页面右下方）没有画。条文写明看到另外的侧面不满足。"),
  "SR-03.C2": ("FAIL", "medium", 1.0, "流水线 PASS。源码 scale(1,0.866)，外壳在画面上宽约 590、高约 540，接近正方形，没有压成横放的菱形（GT 约压到一半）。条文写明接近正方形不满足。"),
  "SR-04.C7": ("FAIL", "light", 0.25, "流水线 PASS。外壳右侧面没有画（SR-03.C1 已确认），按依赖政策（DEC-029）下游判 FAIL，轻档下沿。"),
  "SR-05.C1": ("FAIL", "medium", 0.75, "流水线 PASS。暗影画在左上方那块侧壁（小键盘的左侧面）上，页面左下方的前侧面是均匀的浅灰，没有暗影。下游 C2–C6 按条文“只是位置不对时照常判”，照常 PASS。"),
  "SR-07.C4": ("FAIL", "medium", 1.0, "流水线 PASS。键帽侧面压在顶面底下，画面上看不到任何侧面，键帽是平的方块。条文写明扁平得几乎看不到侧面不满足。"),
  "SR-07.C3": (DUP, None, 0, "流水线 PASS。键帽没有高度，与 SR-07.C4 是同一事实（键帽是平的），已在 C4 扣，本条不再扣。"),
  "SR-07.C11": ("FAIL", "light", 0.25, "流水线 PASS。白色键帽没有可见侧面（SR-07.C4 已确认），按依赖政策下游判 FAIL，轻档下沿。"),
  "SR-07.C13": ("FAIL", "light", 0.25, "流水线 PASS。橙色键帽没有可见侧面（SR-07.C4 已确认），按依赖政策下游判 FAIL，轻档下沿。"),
  "SR-07.C14": ("FAIL", "light", 0.25, "流水线 PASS。同 SR-07.C13。"),
  "DR-01.C2": ("FAIL", "light", 0.75, "流水线 PASS。源码按下时把键帽沿小键盘前后方向平移 20（transform translate(0,20)），画面上 5 向页面左下方滑出、压在 2 上面，不是向下陷进托盘；轻档上沿。"),
 },
 "qwen3.8-max": {
  "SR-04.C1": ("FAIL", "severe", 1.75, "流水线 FAIL 1.3。13 个键帽全部在托盘外右侧，直接立在背景上，托盘是空的，小键盘分成两块；取重档上沿。"),
  "SR-04.C3": ("FAIL", "medium", 1.0, "流水线 PASS。托盘是一张没有厚度的平板（源码 .tray 只有 translateZ(0) 一层），看不到侧壁。条文写明薄得像一张卡片不满足。"),
  "SR-04.C5": (DUP, None, 0, "流水线 FAIL 1.5。键帽不在槽里与 SR-04.C1 是同一事实，已在 C1 扣；托盘内部比上沿暗、四周一圈白边，看得出浅槽。"),
  "SR-04.C7": ("FAIL", "light", 0.25, "流水线 PASS。托盘没有侧壁（SR-04.C3 已确认），右侧面不存在，按依赖政策下游判 FAIL，轻档下沿。"),
  "SR-04.C9": (DUP, None, 0, "流水线 FAIL 1.5。托盘里全空，与 SR-04.C1（键帽不在托盘里）是同一事实，已在 C1 扣。"),
  "SR-04.C10": ("FAIL", "light", 0.25, "流水线 FAIL 1.3。键帽不在托盘里（SR-04.C1 已确认），没有键帽与内沿之间的缝，按依赖政策下游判 FAIL，轻档下沿。"),
  "SR-04.C11": ("FAIL", "light", 0.25, "流水线 FAIL 1.3。同 SR-04.C10。"),
  "SR-05.C1": ("FAIL", "light", 0.25, "流水线 FAIL 1.0。托盘没有侧壁（SR-04.C3 已确认），没有前侧面可放暗影，按依赖政策下游判 FAIL，轻档下沿。"),
  "SR-05.C2": ("FAIL", "light", 0.25, "流水线 FAIL 0.8。前侧面上没有暗影（SR-05.C1），按条文的依赖关系下游判 FAIL，轻档下沿。"),
  "SR-05.C3": ("FAIL", "light", 0.25, "流水线 PASS。同 SR-05.C2。"),
  "SR-05.C4": ("FAIL", "light", 0.25, "流水线 PASS。同 SR-05.C2。"),
  "SR-05.C5": ("FAIL", "light", 0.25, "流水线 FAIL 0.8。同 SR-05.C2。"),
  "SR-05.C6": ("FAIL", "light", 0.25, "流水线 PASS。同 SR-05.C2。"),
  "SR-07.C3": ("FAIL", "light", 0.25, "流水线 PASS。键帽不在托盘里（SR-04.C1 已确认），无法高出外壳上沿，按依赖政策下游判 FAIL，轻档下沿。"),
 },
 "deepseek-v4-pro-0813": {
  "SR-01.C4": ("FAIL", "light", 0.5, "接口未答。1280×800 与 1920×1080 下小键盘竖直方向超出页面（顶部贴边、下部被裁），375×667 下贴在页面上方，竖直不居中；水平居中。"),
  "SR-01.C5": ("PASS", None, 0, "流水线 FAIL 1.5（Judge 理由是没有旋转）。小键盘宽约 770px，占 1280 的约 60%，宽度符合；没有旋转已在 SR-03.C4 扣。"),
  "SR-01.C7": ("PASS", None, 0, "接口未答。375×667 下小键盘完整、等比缩小，宽约页面的六成，没有被裁或变形（与 kimi 的同类情况同样判通过）。"),
  "SR-01.C8": ("FAIL", "medium", 1.0, "程序判 FAIL（页面可滚动，1280×800 与 1920×1080 下小键盘被裁），运行时没有给档，按中档 1.0。"),
  "SR-03.C2": (DUP, None, 0, "流水线 FAIL 1.5。正上方俯视的平面图，与 SR-03.C1 是同一事实，已在 C1 扣。"),
  "SR-03.C5": (DUP, None, 0, "流水线 FAIL 1.3。角位不对是因为没有旋转 45 度，与 SR-03.C4 是同一事实，已在 C4 扣。"),
  "SR-04.C5": ("PASS", None, 0, "接口未答。托盘内部比外沿暗一圈，键帽立在里面，看得出浅槽。"),
  "SR-04.C7": ("FAIL", "light", 0.25, "接口未答。外壳没有厚度（SR-04.C3 已确认），右侧面不存在，按依赖政策下游判 FAIL，轻档下沿。"),
  "SR-05.C1": ("FAIL", "light", 0.25, "接口未答。外壳没有前侧面（SR-04.C3 已确认），按依赖政策下游判 FAIL，轻档下沿。"),
  "SR-05.C2": ("FAIL", "light", 0.25, "接口未答。前侧面上没有暗影（SR-05.C1），按条文的依赖关系下游判 FAIL，轻档下沿。"),
  "SR-05.C3": ("FAIL", "light", 0.25, "接口未答。同 SR-05.C2。"),
  "SR-05.C4": ("FAIL", "light", 0.25, "接口未答。同 SR-05.C2。"),
  "SR-05.C5": ("FAIL", "light", 0.25, "接口未答。同 SR-05.C2。"),
  "SR-05.C6": ("FAIL", "light", 0.25, "接口未答。同 SR-05.C2。"),
  "SR-07.C3": (DUP, None, 0, "流水线 FAIL 1.0。键帽是平的，与 SR-07.C4 是同一事实，已在 C4 扣。"),
  "SR-07.C11": ("FAIL", "light", 0.25, "接口未答。键帽没有可见侧面（SR-07.C4 已确认），按依赖政策下游判 FAIL，轻档下沿。"),
  "SR-07.C13": ("FAIL", "light", 0.25, "接口未答。同 SR-07.C11。"),
  "SR-07.C14": ("FAIL", "light", 0.25, "接口未答。同 SR-07.C11。"),
  "SR-08.C5": ("PASS", None, 0, "流水线 FAIL 0.8。页面实际加载了 BioRhyme（浏览器记录到 fonts.gstatic.com 的 biorhyme 字体文件），截图上是宽粗的衬线字，Judge 看错。"),
  "SR-08.C6": (DUP, None, 0, "流水线 FAIL 1.3。字符平放在键面上，朝向与小键盘一致；画面上不斜是因为小键盘没旋转，已在 SR-03.C4 扣。"),
  "SR-08.C7": (DUP, None, 0, "流水线 FAIL 1.3。字头朝小键盘后方，是对的；画面上朝上是因为小键盘没旋转，已在 SR-03.C4 扣。"),
  "SR-08.C8": ("FAIL", "light", 0.5, "接口未答。数字是中灰蓝（#4a5a6e），但“+”“-”是近黑的深棕色（#3a2a1a），2 个成员不符，轻档中段。"),
  "SR-08.C9": ("FAIL", "light", 0.5, "接口未答。字的四周一圈 1px 深色描边（text-shadow 上下左右各 1px），不是只在页面下方露出的厚度边，看起来是平印描边字。"),
  "DR-01.C1": ("PASS", None, 0, "接口未答。按住 5、0、.、+、-、数字区 5 时，画面上变化的正是同字符的那个键帽。"),
  "DR-01.C2": ("FAIL", "medium", 1.0, "接口未答。按住时键帽整个消失（源码 translateZ(-6px) 无透视，键帽沉到托盘底面之下被挡住），留下一块灰色空位，不是向下移约五分之一；中档。"),
  "DR-01.C4": ("PASS", None, 0, "接口未答。按住时与默认状态的差异只在被按的键帽范围内。"),
  "DR-01.C6": ("PASS", None, 0, "接口未答。同时按住 5 和 + 时两个键帽都处于按下状态（都消失），与 C2 同一表现已在 C2 扣。"),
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


def load_run(name):
    run = HERE / "paid_runs" / name
    verdicts = json.loads((run / "evidence_verdicts.json").read_text(encoding="utf-8"))
    scored = {e["evidence_id"]: e for e in json.loads((run / "score_result.json").read_text(encoding="utf-8"))["evidence_scores"]}
    gates = json.loads((run / "gate_results.json").read_text(encoding="utf-8"))
    assert all(g["verdict"] == "PASS" for g in gates), name
    rows = {}
    for v in verdicts:
        e = scored.get(v["evidence_id"], {})
        rows[v["evidence_id"]] = {"evidence_id": v["evidence_id"], "verdict": v["verdict"], "level": e.get("level"),
                                  "deduction": e.get("deduction") or 0, "run": name}
    return rows


def main():
    result = {"case_id": "case-253", "round": "R02_20261117_static-v3",
              "release": "evaluation/runtime/release_candidate_01.json",
              "rules": "rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 冻结，80 条，模块上限 0.5/0.5/9）",
              "status": "USER_CONFIRMED_ADJUDICATIONS", "user_words": "用建议分（2026-12-22 09:50Z）", "final_scores": {}, "modules": MODULES, "subjects": {}}
    gt = json.loads((HERE / "agent_judge_gt/gt_supplement.json").read_text(encoding="utf-8"))
    result["gt"] = {"counts": gt["counts"], "note": "GT 80 条全过：接口 32 条 + 程序 8 条，Claude 补判 40 条（用户允许：GT 自测最多 1 元，其余 Claude 判）"}
    budgets = json.loads((HERE / "paid_runs/judge_budget_summary.json").read_text(encoding="utf-8"))["subjects"]
    for s in SUBJECTS:
        pipe = load_run(s)
        if s in RETRY:
            name, subset_file = RETRY[s]
            subset = set(json.loads((HERE / subset_file).read_text(encoding="utf-8"))["evidence_ids"])
            assert subset == {k for k, v in pipe.items() if v["verdict"] == "UNRESOLVED"}, s
            retry = load_run(name)
            for k in subset:
                pipe[k] = retry[k]
        prop = {k: dict(v) for k, v in pipe.items()}
        changes = []
        for eid, (verdict, level, ded, reason) in ADJ[s].items():
            changes.append({"evidence_id": eid, "pipeline": pipe[eid]["verdict"], "pipeline_deduction": pipe[eid]["deduction"],
                            "proposed": verdict, "level": level, "deduction": ded, "reason": reason})
            prop[eid].update(verdict=verdict, level=level, deduction=ded)
        assert not [k for k, v in prop.items() if v["verdict"] == "UNRESOLVED"], (s, [k for k, v in prop.items() if v["verdict"] == "UNRESOLVED"])
        pm, pt = scores(pipe)
        qm, qt = scores(prop)
        b = budgets[s]
        result["subjects"][s] = {
            "judge_cost_cny": {"settled": round(b["settled_cny"], 4), "unknown_held": round(b["unknown_reserved_cny"], 4), "cap": b["cap_cny"],
                               "runs": b["runs"]},
            "gates": "G1-G5 PASS",
            "pipeline": {"counts": {k: sum(v["verdict"] == k for v in pipe.values()) for k in ("PASS", "FAIL", "UNRESOLVED")},
                         "modules": pm, "final": pt},
            "proposed": {"counts": {k: sum(v["verdict"] == k for v in prop.values()) for k in ("PASS", "FAIL", DUP)},
                         "modules": qm, "final": qt, "changes": changes}}
        result["final_scores"][s] = qt
        print(s, "pipeline", pt, pm and {k: v["score"] for k, v in pm.items()}, "| proposed", qt, {k: v["score"] for k, v in qm.items()})
    (HERE / "round_final_score.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
