"""Load identity-bound evaluator environment gaps without changing raw evidence."""
from pathlib import Path

from ..compiler import digest
from ..policy import read_json


def environment_gaps(plan, packet, directory: Path | None):
    if directory is None:
        return []
    directory = Path(directory)
    path = directory / 'collection_environment_review.json'
    if not path.exists():
        return []
    review = read_json(path)
    if (review.get('contract_version') != 'acquisition-environment-review/1.0'
            or review.get('case_id') != plan['case_id']
            or review.get('case_id') != packet['case_id']
            or review.get('subject') != packet['subject']
            or review.get('plan_sha256') != packet['plan_sha256']
            or review.get('packet_sha256') != digest(directory / 'evidence_packet.json')):
        raise ValueError('environment review belongs to another subject, plan or raw packet')
    gaps = review.get('environment_gaps')
    known = {c['evidence_id'] for c in plan['conditions']}
    if not isinstance(gaps, list):
        raise ValueError('environment gaps must be an explicit list')
    for gap in gaps:
        if (not isinstance(gap, dict) or gap.get('evaluator_side') is not True
                or not isinstance(gap.get('id'), str) or not gap['id']
                or not isinstance(gap.get('reason'), str) or not gap['reason']
                or not isinstance(gap.get('affected_evidence'), list)
                or not gap['affected_evidence']
                or not all(isinstance(e, str) and e in known for e in gap['affected_evidence'])
                or 'verdict' in gap):
            raise ValueError('environment gap requires exact Evidence scope and evaluator cause, never a verdict')
    return gaps
