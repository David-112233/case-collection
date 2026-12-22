"""Score an agent-judged run (Claude as Judge, no Judge API) for one case of R02 (manual_v2 rules).

Run from the case directory:  python3 evaluation/preparation/score_agent_judge.py
Reads rules_drafts/manual_v2/eval_rules.json and evaluation/agent_verdicts.py; writes
evaluation/agent_judge_01/verdicts.json and evaluation/round_final_score.json.
Scoring (DEC-050/053): module score = max(0, cap - sum of deductions of FAILed evidence in the module); D = sum;
Final = max(0, D - 2 x failed ordinary gates); fatal gate G1 -> 0. UNRESOLVED evidence carries no deduction and makes
the score provisional.
"""
import importlib.util
import json
import pathlib

BANDS = {"light": (0.25, 0.75), "medium": (0.75, 1.25), "severe": (1.25, 1.75)}
SUBJECTS = ["GT", "kimi-k3", "qwen3.8-max", "deepseek-v4-pro-0813"]


def main():
    case = pathlib.Path.cwd()
    rules_path = case / "rules_drafts/manual_v2/eval_rules.json"
    rules = json.loads(rules_path.read_text())
    spec = importlib.util.spec_from_file_location("agent_verdicts", case / "evaluation/agent_verdicts.py")
    av = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(av)

    evidence, req_of = [], {}
    for req in rules["static_requirements"] + rules["dynamic_requirements"]:
        for ev in req["mandatory_evidence"]:
            eid = f"{req['id']}.{ev['id']}"
            evidence.append(eid)
            req_of[eid] = req["id"]
    modules = rules["score_modules"]["modules"]
    mod_of = {r: m["id"] for m in modules for r in m["requirements"]}
    assert set(req_of.values()) <= set(mod_of), "requirement without module"
    assert abs(sum(m["cap"] for m in modules) - 10) < 1e-9
    fatal = set(rules["scoring"]["gates"]["fatal"]["gate_ids"])
    ordinary = set(rules["scoring"]["gates"]["ordinary"]["gate_ids"])

    out_verdicts, subjects = {}, {}
    for s in SUBJECTS:
        given = av.VERDICTS.get(s, {})
        unknown = set(given) - set(evidence)
        assert not unknown, f"{s}: unknown evidence {sorted(unknown)}"
        rows, ded = [], {m["id"]: 0.0 for m in modules}
        counts = {"PASS": 0, "FAIL": 0, "UNRESOLVED": 0}
        for eid in evidence:
            verdict, band, d, reason = given.get(eid, ("PASS", None, 0.0, ""))
            assert verdict in counts
            if verdict == "FAIL":
                lo, hi = BANDS[band]
                assert lo <= d <= hi, f"{s} {eid}: {d} outside {band}"
                ded[mod_of[req_of[eid]]] += d
            else:
                assert d == 0, f"{s} {eid}: deduction on {verdict}"
            counts[verdict] += 1
            rows.append({"evidence_id": eid, "verdict": verdict, "band": band, "deduction": d, "reason": reason})
        gates = av.GATES[s]
        mods = [{"id": m["id"], "name": m["name"], "cap": m["cap"], "deductions": round(ded[m["id"]], 4),
                 "score": round(max(0.0, m["cap"] - ded[m["id"]]), 4)} for m in modules]
        d_total = round(sum(m["score"] for m in mods), 4)
        failed_fatal = sorted(g for g, v in gates.items() if v == "FAIL" and g in fatal)
        failed_ordinary = sorted(g for g, v in gates.items() if v == "FAIL" and g in ordinary)
        final = 0.0 if failed_fatal else round(max(0.0, d_total - 2 * len(failed_ordinary)), 4)
        out_verdicts[s] = rows
        subjects[s] = {
            "counts": counts, "gates": gates, "gate_note": av.GATE_NOTES.get(s, ""),
            "failed_fatal_gates": failed_fatal, "failed_ordinary_gates": failed_ordinary,
            "modules": mods, "dimension_score": d_total, "final_score": final,
            "provisional": counts["UNRESOLVED"] > 0,
            "unresolved": [r["evidence_id"] for r in rows if r["verdict"] == "UNRESOLVED"],
            "summary": av.SUMMARY.get(s, ""),
        }

    (case / "evaluation/agent_judge_01/verdicts.json").write_text(
        json.dumps({"case_id": rules["case_id"], "rules": str(rules_path.relative_to(case)), "verdicts": out_verdicts},
                   ensure_ascii=False, indent=1) + "\n")
    result = {
        "case_id": rules["case_id"],
        "round": "R02_20261117_static-v3",
        "run": "agent_judge_01（2026-12-22）",
        "judge": "Claude（Agent）逐条件判定与判档；未调用 Judge API（用户 2026-12-22 要求）",
        "rules": f"{rules_path.relative_to(case)}（revision {rules['revision']}，{len(evidence)} 条 Evidence，{rules['rule_status']}）",
        "evidence_basis": "evaluation/agent_judge_01/<subject>/ 截图与 facts.json，及输出源码；理由见 evaluation/agent_verdicts.py",
        "render_environment": "云端 Chromium 152 headless，Playwright 1.62.0，无 GPU，ANGLE SwiftShader（见 facts.json 的 launch_args）",
        "scoring": "DEC-050/053：模块分 = max(0, 上限 − 模块内 FAIL 扣分之和)；D = Σ；Final = max(0, D − 2 × 普通门禁违规数)；G1 致命 → 0。UNRESOLVED 不扣分，分数标为暂定。",
        "modules": [{"id": m["id"], "name": m["name"], "cap": m["cap"], "requirements": m["requirements"]} for m in modules],
        "subjects": subjects,
        "status": "AGENT_JUDGED_PENDING_USER_REVIEW",
    }
    (case / "evaluation/round_final_score.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
    for s in SUBJECTS:
        v = subjects[s]
        print(rules["case_id"], s, v["counts"], [m["score"] for m in v["modules"]], "D", v["dimension_score"],
              "gates", v["failed_ordinary_gates"], "Final", v["final_score"], "provisional" if v["provisional"] else "")


if __name__ == "__main__":
    main()
