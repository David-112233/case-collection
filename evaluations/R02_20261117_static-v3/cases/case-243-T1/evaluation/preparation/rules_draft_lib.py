"""Shared helper for duet manual_v1 rules drafts (case-238..254, 2026-12-08).

Each case's build_rules_draft.py defines S (static requirements), D (dynamic requirements), modules and policies,
then calls build(). build() writes cases/<case>/rules_drafts/manual_v1/eval_rules.json and review.md and runs
scripts/case_tools/check_rules.py. Same output shape as case-236/237 manual_v1.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[6]
B, F, L, M, X = 'business_background', 'functional_requirements', 'layout_constraints', 'motion_constraints', 'forbidden'

BASE_GATES = [
    {"id": "G1", "description": "HTML forms a valid evaluable DOM; parser/environment failure alone is not model fatal failure.", "source": "project_output_contract"},
    {"id": "G2", "description": "JS is allowed by the shared v2 policy; no blanket script/event-attribute violation.", "source": "project_output_contract"},
    {"id": "G3", "description": "External fonts, font stylesheets, images and ordinary links are allowed; resource availability is checked separately.", "source": "project_output_contract"},
    {"id": "G4", "description": "One complete HTML; page CSS embedded in head/style or style attributes; required JS embedded.", "source": "project_output_contract"},
]
SCORING_PATH = "scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy"


def ev(cid, fields, quote, target, check, kind, decider, state='default', objs=None, note=None,
       viewport='desktop', source='input', reason=None):
    """One mandatory Evidence. fields: input field name(s); quote: verbatim substring of those fields (…… allowed)."""
    if isinstance(fields, str):
        fields = [fields]
    e = {"id": cid, "mandatory": True, "source": source, "source_fields": fields, "source_quote": quote,
         "target": target, "check": check, "kind": kind, "decider": decider, "viewport": viewport,
         "state": state, "required_objects": objs or [target.split('.')[0]]}
    if source == 'common_sense':
        e["common_sense_reason"] = reason or ""
    if note:
        e["note"] = note
    return e


def req(rid, dim, desc, target, evs):
    fields = []
    for e in evs:
        for f in e["source_fields"]:
            if f not in fields:
                fields.append(f)
    return {"id": rid, "dimension": dim, "description": desc, "target": target, "source_fields": fields,
            "mandatory_evidence": evs}


def build(case_dir, tier, S, D, modules, cap_basis, *, input_note, source_policy, render_baseline,
          granularity_policy, measure_policy, prerequisites, member_policy=None, forbidden_gates=None,
          merge_notes=(), open_points=(), input_status="input_draft", revision="manual_v1", rule_status="DRAFT_PENDING_USER_REVIEW",
          revision_history=(), cap_status="duet 2026-12-08 提议，待用户定；冻结时确认", review_intro=None, review_date="2026-12-08",
          freeze=None, draft_checked=None, draft_not_performed=None, input_file="input.json"):
    """forbidden_gates: one dict per input.forbidden item, in order: {"check": how it is checked, "overlap": ...}."""
    case = REPO / 'cases' / case_dir
    inp = json.loads((case / input_file).read_text())
    case_id = case_dir.split('-T')[0]
    forb = inp.get('forbidden') or []
    gates = [dict(g) for g in BASE_GATES]
    forbidden_gates = forbidden_gates or []
    if len(forbidden_gates) != len(forb):
        raise SystemExit(f"forbidden_gates has {len(forbidden_gates)} items but input.forbidden has {len(forb)}")
    if not forb:
        gates.append({"id": "G5", "description": "input.forbidden is empty; no case-specific prohibition is invented.", "source": "input.forbidden"})
        gate_ids = ["G2", "G3", "G4", "G5"]
    else:
        gate_ids = ["G2", "G3", "G4"]
        for i, (text, g) in enumerate(zip(forb, forbidden_gates), 1):
            gates.append({"id": f"G5.{i}",
                          "description": f"input.forbidden 第 {i} 条（运行时 gate id 按序号编为 G5.{i}）：{g['check']}",
                          "source": "input.forbidden", "source_quote": text, "overlap": g["overlap"]})
            gate_ids.append(f"G5.{i}")
    allreq = S + D
    ids = [r["id"] for r in allreq]
    in_mod = [x for m in modules for x in m["requirements"]]
    if sorted(in_mod) != sorted(ids):
        raise SystemExit(f"modules do not cover every requirement exactly once: {sorted(in_mod)} vs {sorted(ids)}")
    if abs(sum(m["cap"] for m in modules) - 10) > 1e-9:
        raise SystemExit("module caps must sum to 10")
    n_ev = sum(len(r["mandatory_evidence"]) for r in allreq)
    rules = {
        "schema_version": "semantic-eval-rules/3.0", "case_id": case_id, "tier": tier,
        "rule_status": rule_status, "revision": revision, "revision_history": list(revision_history),
        "input_sha256": hashlib.sha256((case / input_file).read_bytes()).hexdigest(),
        "input_source": {"path": input_file, "status": input_status, "note": input_note},
        "output_contract_ref": "scripts/eval_rules_generation/preparation/output_contract_v2.json",
        "scoring_policy_ref": SCORING_PATH,
        "source_policy": source_policy,
        "render_baseline": render_baseline,
        "member_policy": member_policy or {},
        "granularity_policy": granularity_policy,
        "measure_policy": dict(measure_policy, runtime_status="Semantic draft only; selectors, bindings and the executable plan are produced in the preparation stage."),
        "quality_gate": gates,
        "static_requirements": S, "dynamic_requirements": D,
        "dimension_policy": {"dimensions": ["D"], "reason": "DEC-053：只算一个总分 D。DR 的 dimension: dynamic 只表示要驱动交互、换视口或静置采证。"},
        "dependency_policy": {"version": "model-dependency-fail/1.0",
                              "rule": "已确认模型缺失前置对象并实际阻断下游条件时，上下游都判 FAIL、各自判档（DEC-029）；定位、网络或采证失败记 UNRESOLVED；不受阻的成员继续检查。",
                              "prerequisites": prerequisites},
        "scoring": {"note": "Routing IDs only; per-Evidence deductions come from the shared scoring policy; module caps from score_modules.",
                    "gates": {"fatal": {"gate_ids": ["G1"]}, "ordinary": {"gate_ids": gate_ids}}},
        "score_modules": {
            "status": cap_status,
            "formula": "D = Σ_模块 max(0, 上限 − 模块内失败 Evidence 扣分之和)；上限合计 10。Final = max(0, D − 2 × 独立普通门禁违规数)；致命门禁计 0（DEC-050）。",
            "assignment": "模块由整条 Requirement 组成，每条 Requirement 恰好属于一个模块；合并组不跨模块；依赖失败（DEC-029）记在下游条件所在模块。",
            "modules": modules, "cap_basis": cap_basis, "timing": "规则草稿阶段提议，尚无模型输出。"},
        "draft_review": {"reviewer": "duet (Claude) implementer self-review", "independent_review": False, "date": review_date,
                         "checked": draft_checked or ["source quotes are exact substrings of input", "parallel-member merging", "same-fact ownership",
                                     "module caps sum to 10", "check_rules.py structural check"],
                         "not_performed": draft_not_performed or ["target registry / binding", "GT self-test against rules", "Judge run", "release freeze",
                                           "API calls for rules", "model generation or scoring", "user acceptance"]},
        "evidence_count": n_ev,
    }
    if freeze:
        rules["freeze"] = freeze
    out = case / 'rules_drafts' / revision
    out.mkdir(parents=True, exist_ok=True)
    (out / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + "\n")

    names = {r["id"]: r["description"] for r in allreq}
    warn = "" if input_status == "input_approved" else "**input 尚未经用户审核（阶段 input_draft），本草稿按当前 input 写；input 改动后规则要跟着改。** "
    intro = review_intro or f"2026-12-08，duet 起草，等用户审核。{warn}未冻结、未对 GT 跑规则自测、未调用 Judge、未生成或评分。"
    lines = [f"# {case_id} {revision} 采分点审核稿", "", intro, "",
             f"**{len(allreq)} 条 Requirement，{n_ev} 条 mandatory Evidence。** 依据 [{input_file}](../../{input_file})。规则：[eval_rules.json](eval_rules.json)。", "",
             f"## 模块与上限（{cap_status}）", "", "| 模块 | 上限 | Requirement |", "|---|---:|---|"]
    for m in modules:
        lines.append(f"| {m['id']} {m['name']} | {m['cap']:g} | " + "、".join(f"{x} {names[x]}" for x in m["requirements"]) + " |")
    lines += ["", f"依据：{cap_basis}", "", "## 并列条件的合并", ""]
    lines += [f"- {t}" for t in merge_notes]
    lines += ["- 被挡住、看不见的成员按看得见的部分判，这句写在判定文字里（备注不送 Judge）。", ""]
    if forb:
        lines += ["## 门禁（input.forbidden）", ""]
        for g in gates[4:]:
            lines.append(f"- **{g['id']}**「{g['source_quote']}」{g['description'].split('：', 1)[1]} 重叠处理：{g['overlap']}")
        lines.append("")
    if open_points:
        lines += ["## 待用户定", ""] + [f"{i}. {t}" for i, t in enumerate(open_points, 1)] + [""]
    lines += ["## 完整采分点", ""]
    for r in allreq:
        lines += [f"### {r['id']} {r['description']}", ""]
        for e in r["mandatory_evidence"]:
            vp = e['viewport'] if isinstance(e['viewport'], str) else '、'.join(e['viewport'])
            src = f"`{'/'.join(e['source_fields'])}`「{e['source_quote']}」" if e['source'] == 'input' else f"常识：{e.get('common_sense_reason', '')}"
            lines.append(f"- **{r['id']}.{e['id']}** {e['check']}")
            lines.append(f"  - 判定：{e['decider']}；视口：{vp}；状态：{e['state']}；来源：{src}" + (f"。备注：{e['note']}" if e.get('note') else ""))
        lines.append("")
    (out / 'review.md').write_text("\n".join(lines))
    check_dir = case
    if input_file != 'input.json':
        # check_rules.py reads input.json; check against a temporary copy where input_file stands in for it
        import shutil, tempfile
        check_dir = Path(tempfile.mkdtemp()) / case.name
        (check_dir / 'rules_drafts' / revision).mkdir(parents=True)
        shutil.copy(case / input_file, check_dir / 'input.json')
        shutil.copy(out / 'eval_rules.json', check_dir / 'rules_drafts' / revision / 'eval_rules.json')
    res = subprocess.run([sys.executable, str(REPO / 'scripts/case_tools/check_rules.py'), str(check_dir), '--rules', f'rules_drafts/{revision}/eval_rules.json'], capture_output=True, text=True)
    print(res.stdout.strip())
    return res.returncode
