# Runtime integration contract (implementation in progress)

The input is the current preparation compiled_eval_rules + acquisition_plan + target_registry + gt_reference. Do not mutate their semantics or source expectations. Reuse resolved-probes/1.0 and acquisition evidence packet contracts from preparation/evidence_packet.py.

`target_resolver.resolve(page, registry, reference, subject, config=None)` returns a resolution certificate accepted by validate_resolution. Ambiguity stays unresolved. No GT selectors on subjects; no expected-value filtering of actual groups. Config is case-specific under the case directory.

`deterministic_evaluator.evaluate(compiled, plan, packet)` returns a list of condition rows: `{evidence_id, requirement_id, condition_id, mandatory, verdict, reason, atoms, evidence_refs}`. Atoms carry their ids, verdicts, reasons, member identities and sample/asset references. `judge_required` identifies unresolved authorized Judge paths; numeric FAIL cannot be overridden by visual fallback. Independent unresolved atoms survive a condition FAIL.

`quality_gates.evaluate(html, policy, input_data, browser_facts=None)` returns gate rows `{gate_id, verdict, fatal, reason, facts}`. Facts have stable `fact_id` and evidence references. Finite unsupported syntax is UNRESOLVED, not a claim of universal coverage.

`aggregate_scores.aggregate(compiled, condition_rows, gates, publication=None, dependencies=None)` returns requirements, attribution, diagnostics, unresolved and formal_score/publication_status. Default formal publication is disabled. Explicit per-fact/member causal links only; no natural-language dependency inference. Direct gate duplicates require matching concrete fact identities. DEC-029 and evidence-severity/1.0 apply; no legacy Requirement fixed penalty is calculated.

Root owns shared orchestration, API Judge, release/validation, schemas and documents. Module agents own their named module and dedicated tests only. GT/synthetic fixtures only during Codex preparation; no inspection or manual judgment of tested outputs.
