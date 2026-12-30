#!/usr/bin/env bash
# Every case-265 step that needs Chromium, in order: build ab/c/d, light plan, variant tests, release candidate, GT run.
# 0 API requests: the GT cap is 0 and its transport refuses to send. Stops at the first failure.
# On the round's own machine: CASE265_POLICY=round bash <this file>. Elsewhere the environment must match evaluation_policy_cloud.json.
# Afterwards, without a browser: judge the open conditions from paid_runs/GT and write agent_judge_gt/gt_self_check.json.
set -euo pipefail
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
CASE=evaluations/R02_20261117_static-v3/cases/case-265-T1
PREP=$CASE/evaluation/preparation; RUN=$CASE/evaluation/runtime
python3 cases/case-265-T1/rules_drafts/manual_v1/final_sources.py >/dev/null
python3 "$PREP/test_program_proofs.py"
# results of an earlier GT version would stop the light plan and the release
rm -rf "${PREP:?}/light_plan" "${RUN:?}/release_candidate_01.json" "${CASE:?}/evaluation/paid_runs/GT" "${CASE:?}/evaluation/paid_runs/GT_preflight.json"
for stage in ab c d; do python3 "$PREP/build_case.py" "$stage"; done
python3 "$PREP/build_light_plan.py" --runtime "$RUN"
python3 -m scripts.eval_rules_generation.runtime.release --case "$CASE" --preparation "$PREP" --runtime "$RUN" --out "$RUN/release_candidate_01.json"
python3 "$PREP/run_paid_evaluation.py" --release "$RUN/release_candidate_01.json" --subject GT --execute
