"""Severity grading of confirmed FAIL Evidence for formal runs (DEC-038, evidence-severity/1.0).

Each already failed Evidence receives one level: light 0.5 / medium 1 / severe 1.5.
Grading never changes PASS/FAIL, never adds requirements, and never imputes a
default level: insufficient material stays UNRESOLVED and blocks the formal score.

The API contract, prompt and validation are the ones run in the DEC-030 experiment
(`experiment/severity.py`); this module is the formal entry used by `evaluate.py`.
"""
from __future__ import annotations

import copy
from typing import Any

from .experiment.severity import LEVELS, PROTOCOL, grade_failed_evidence

SCORING_VERSION = 'evidence-severity/1.0'


def source_contexts(compiled: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Exact original condition text per Evidence; no sentence splitting."""
    contexts = {}
    for requirement in compiled.get('requirements', []):
        for condition in requirement.get('conditions', []):
            contexts[requirement['id'] + '.' + condition['id']] = {
                'requirement_id': requirement['id'], 'dimension': requirement.get('dimension'),
                'source_condition': condition.get('source_check'),
                'requirement_description': requirement.get('description'),
                'frozen_assertions': copy.deepcopy(condition.get('assertions', []))}
    return contexts


def grade(compiled: dict[str, Any], failed_rows: list[dict[str, Any]], packet: dict[str, Any] | None,
          packet_directory, config: dict[str, Any], out, *, call=None) -> dict[str, Any]:
    """Grade every FAIL row once. Returns {evidence_id: severity result} plus the raw bundle.

    Opt-in light_inline_severity (DEC-052): a grade the Judge gave while deciding the same
    condition (with screenshots) is used as is; only FAIL rows without one, e.g. DEC-029
    dependency failures or an invalid inline grade, go to the separate text-only request.
    """
    inline = {}
    if config.get('light_inline_severity'):
        for row in failed_rows:
            judge = row.get('judge_result') or {}
            grade_value = (judge.get('inline_severity') if judge.get('verdict') == 'FAIL' else None) or row.get('inline_severity')
            if row.get('verdict') == 'FAIL' and grade_value:
                inline[row['evidence_id']] = {**copy.deepcopy(grade_value), 'evidence_id': row['evidence_id'],
                    'requirement_id': row.get('requirement_id'), 'condition_verdict': 'FAIL',
                    'evidence_refs': [row['evidence_id']], 'attempt_count': 0}
    rest = [r for r in failed_rows if r['evidence_id'] not in inline]
    bundle = grade_failed_evidence(rest, source_contexts(compiled), packet, packet_directory, config, out, call=call)
    if inline:
        bundle['results'] = list(inline.values()) + bundle['results']
        bundle['inline_graded'] = sorted(inline)
        bundle['failed_evidence_count'] = len(bundle['results'])
        bundle['status'] = 'COMPLETE' if all(r['status'] == 'SCORED' for r in bundle['results']) else 'PARTIAL'
        # The separate stage wrote only its own rows; the record keeps every grade used for scoring.
        from pathlib import Path
        from .common import write
        write(Path(out) / 'severity_results.json', bundle)
    bundle['scoring_version'] = SCORING_VERSION
    bundle['boundary'] = ('Formal DEC-038 severity grading. PASS/FAIL/UNRESOLVED verdicts are unchanged; '
                          'an UNRESOLVED severity is never imputed and blocks the formal score.')
    bundle['severity_source'] = {'kind': 'api', 'model': config.get('model'), 'provider': config.get('provider')}
    return bundle


__all__ = ['LEVELS', 'PROTOCOL', 'SCORING_VERSION', 'grade', 'source_contexts']
