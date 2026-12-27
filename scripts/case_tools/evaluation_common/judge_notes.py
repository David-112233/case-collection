"""Send a rule condition's `note` to the Judge together with its `check`.

The preparation compiler and the runtime carry only `check` as `criterion.source_condition`, and project_request() sends
only that text. A waiver kept in `note` ("看不清的不因此判不满足") therefore never reached the Judge. Adding the note to the
declaration `scope` does not help: `criterion.judge_scope` is stored in request.json but is not sent (case-257, case-258).

install(config) wraps light_judge_v1_2_2.prepare_envelope and appends the note to `criterion.source_condition`, so
request.json, the cost estimate and the text really sent all hold it. Conditions without a note stay byte-identical. The
rules, the compiled files and the shared runtime are not changed, and a config without `condition_notes` changes nothing.

build_light_plan.py:       config["condition_notes"] = judge_notes.condition_notes(rules, extra_notes)
run_paid_evaluation.py:    judge_notes.install(judge_config)          # before evaluate.run
Offline check after a run (0 API), against what project_request() really sends:
    python scripts/case_tools/evaluation_common/judge_notes.py <run directory> <eval_rules.json>
"""
import json
import sys
from pathlib import Path

# A note may say that something is judged by another condition ("本条不判"). Read alone, that could look like "no
# verdict", so the Judge is told what it means.
NOT_JUDGED = '（“不判”“不看”的情形不算不满足，不因此给 FAIL；看得见的其余内容照常判，没有其他问题就是 PASS。）'


def _conditions(rules):
    for requirement in rules["static_requirements"] + rules["dynamic_requirements"]:
        for condition in requirement["mandatory_evidence"]:
            yield requirement["id"] + "." + condition["id"], condition


def condition_notes(rules, extra_notes=None):
    """{evidence_id: text to append}. `extra_notes` (case-specific) holds a waiver that stands in another
    condition's note but also applies here, because the Judge reads each condition by itself."""
    extra_notes = dict(extra_notes or {})
    result = {}
    for eid, condition in _conditions(rules):
        note = (condition.get("note") or "") + extra_notes.pop(eid, "")
        if note:
            result[eid] = " 备注：" + note + (NOT_JUDGED if "不判" in note or "不看" in note else "")
    if extra_notes:
        raise ValueError("extra_notes name unknown conditions: " + ", ".join(sorted(extra_notes)))
    return result


def install(config):
    """Wrap once per process; returns the number of conditions with a note."""
    notes = config.get("condition_notes")
    if not notes:
        return 0
    from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
    original = getattr(light.prepare_envelope, "_without_notes", light.prepare_envelope)

    def prepare_envelope(plan, packet, evidence_id, directory, config):
        envelope = original(plan, packet, evidence_id, directory, config)
        if evidence_id in notes:
            envelope["criterion"]["source_condition"] += notes[evidence_id]
        return envelope
    prepare_envelope._without_notes = original
    light.prepare_envelope = prepare_envelope
    return len(notes)


def check_run(run_directory, rules, extra_notes=None):
    """Compare every stored Judge request with the rules; returns (requests checked, with note, problems)."""
    from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
    notes, checks = condition_notes(rules, extra_notes), dict(_conditions(rules))
    problems, seen = [], []
    for path in sorted(Path(run_directory).glob("judge/*/request.json")):
        eid = path.parent.name
        request = json.loads(path.read_text(encoding="utf-8"))
        seen.append(eid)
        if light.project_request(request)["condition"] != checks[eid]["check"] + notes.get(eid, ""):
            problems.append(eid)
    return len(seen), sum(eid in notes for eid in seen), problems


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    total, noted, wrong = check_run(sys.argv[1], json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")))
    print(json.dumps({"requests": total, "with_note": noted, "differ_from_rules": wrong}, ensure_ascii=False))
    sys.exit(1 if wrong or not total else 0)
