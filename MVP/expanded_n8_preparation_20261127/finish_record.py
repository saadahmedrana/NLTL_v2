from pathlib import Path
import json,hashlib,csv,collections,datetime
W=Path(__file__).resolve().parent;R=W.parent.parent/'NLTLv2.0';A='outputs/audits/20261127_EXPANDED_READY_N8_V1'
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan=load(R/A/'plan.json');assessment=load(W/'FINAL_READINESS.json');selection=load(R/plan['evaluation_selection']);manifest=load(W/'INSTALL_MANIFEST.json');run='GPTOSS_EXPANDED_N8_20261127_01'
assert len(plan['requirements'])==73 and len(selection['cases'])==745 and sum(bool(c.get('counterfactual')) for c in selection['cases'])==145
for name,h in manifest['files'].items():assert sha(R/name)==h,name
for p in [R/'outputs/experiments'/run]+[R/'outputs/experiments'/(run+'_'+r.replace('-','_')) for r in plan['requirements']]:assert not p.exists(),str(p)
old=load(R/'outputs/audits/20261127_ITERATIVE_PLAIN_FEEDBACK_DEVELOPMENT20_N5_V1/plan.json')
for lock in [load(R/old['freeze_lock']),load(R/old['evaluation_lock'])]:
 for name,h in lock['files'].items():assert sha(R/name)==h,name
with (W/'REQUIREMENT_READINESS.csv').open('w',newline='') as f:
 fields=['requirement_id','old_full_benchmark','included','root','primary_exclusion','all_blockers','original_case_count','reviewed_original_cases','legacy_original_cases'];writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
 for r in assessment['readiness']:
  cs=[c for c in selection['cases'] if c['requirement_id']==r['requirement_id']];writer.writerow(dict(requirement_id=r['requirement_id'],old_full_benchmark=r['old_full_benchmark'],included=r['requirement_id'] in plan['requirements'],root=r.get('root'),primary_exclusion=r['blockers'][0] if r['blockers'] else '',all_blockers=' | '.join(r['blockers']),original_case_count=len(cs),reviewed_original_cases=sum(c['gold_expectation_verified'] for c in cs),legacy_original_cases=sum(not c['gold_expectation_verified'] for c in cs)))
inputs=[W.parent/'BENCHMARK_VOCABULARY/FINAL_LOCK_R13/requirement_term_index.json',W.parent/'evaluation_audit/authoritative_run.json',W.parent/'evaluation_audit/outputs/20261108T124921Z/retained_rows.json',W.parent/'all_ready_n8_preparation_20261127/READINESS_INVENTORY.json',R/'evaluation/selections/case_inventory.json']
(W/'PREPARATION_INPUT_HASHES.json').write_text(json.dumps({str(p):sha(p) for p in inputs},indent=2)+'\n')
exclusions=dict(collections.Counter(r['blockers'][0] for r in assessment['readiness'] if r['old_full_benchmark'] and r['blockers']))
receipt=dict(finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),pipeline_version='0.13.0',run_id=run,prepared_not_launched=True,model_calls=0,requirements=73,original_cases=745,counterparts=145,new_scope_declarations=53,old_full_benchmark=268,excluded_from_old_full=195,exclusive_exclusion_counts=exclusions,original_reviewed_subset=dict(requirements=20,original_cases=272),additional_source_reviewed_originals=7,other_historical_label_originals=466,offline_tests_passed=460,packet_checks_passed=73,initial_max_budget=max(x['budget']['budgeted_total_with_safety_margin'] for x in load(W/'PACKET_VERIFICATION.json')['rows']),model_context_limit=131072,actual_every_request_preflight_required=True,production_code_or_prompts_modified=False,regulatory_source_or_schema_or_expected_labels_modified=False,existing_source_and_evaluation_hashes_unchanged=True,new_artifact_files=len(manifest['files']),new_artifact_hashes_verified=True,run_id_unused=True,plan_sha256=sha(R/A/'plan.json'),commands={str(W/n):sha(W/n) for n in ['launch.zsh','evaluate.zsh']})
(W/'PREPARATION_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
text=f'''Prepared expanded GPT-OSS n<=8 experiment — 27 November 2026

Run ID: {run}
Prepared and verified only; no model calls launched.

73 of the retained 268 requirements pass the current non-invented mapping,
source/experimental-scope, all-input-population and capacity preparation checks.
All 745 original cases of those requirements are included unchanged, together
with 145 existing saved counterparts. No original case within an included
requirement is removed because a generated candidate succeeds or fails.
The 195 excluded requirements have explicit reasons in REQUIREMENT_READINESS.csv
and the frozen readiness_inventory.json. Another 45 indexed requirements are
outside the retained 268/2160-case benchmark and have no retained benchmark cases.

Evidence tiers:
- Existing reviewed20 subset: 272 unchanged originals, reported separately.
- Additional previously source-reviewed I2-042: 7 originals, reported separately.
- Other historical labels: 466 originals, exploratory agreement only.
The latter are not promoted to certified regulatory truth. Known label/source
questions and unavailable oracle analyses remain explicit. Expected labels are
not changed or used in production. Source-reviewed finite cases are not a
certificate of complete regulatory compliance.

What changed:
- New frozen experiment profile, 53 new synthetic research scope declarations
  following existing explicit owner roots, and exact evaluation-only copies.
- New offline adapter reuses the existing unchanged SHACL executor, cache and
  report components, while preserving separate source-review/legacy-label tiers.
- Added progress bar and full physical usage accounting including shared start.
- No production code, prompt, regulatory source, ontology, representation binding,
  existing admission, expected label, acceptance criterion or old result changed.
- No model calls; no new agents; no accuracy-driven rerun.

Scope authorization is the user's expanded synthetic research preparation
instruction. Scope declarations contain no new regulatory thresholds or answers.
Real-vessel eligibility and upstream engineering authenticity are not certified;
represented conditions, unknown context and missing values remain for review.
No owner is inferred from RDFS domain. Every selected input has a complete
RDFS population proof under the unchanged admission guard. Fixture bytes match
the retained originals and remain graph-isomorphic after copying.

Workflow remains v0.13.0: exact shared initial output, per-candidate technical
checks and ordinary review before cap, exact current feedback/full code/context
for revision, every candidate preserved, early reviewer acceptance allowed.
At candidate 8 only, final assessment replaces correction review and cannot
trigger a ninth candidate or override technical blockers. Last-candidate
accuracy and official delivery remain separate. n=8 is a ceiling, not a forced
number of repairs or a demonstrated optimal n.

Capacity: 16000 output tokens per call; pinned public tokenizer; initial and
later-route source packets checked with token reserves for code/feedback.
Exact actual requests are checked again before every call. No silent truncation.
Provider framing, any lower deployed provider limit and future diagnostics/
retrieved-context size remain uncertainty; a capacity failure is recorded rather
than sending an oversized request. Existing finite 36-call/7080-second per-
requirement transport envelope is unchanged; the binary n=8 lifecycle needs at
most 24 calls with one correction per review/final response. Infrastructure or
integrity failures can stop dispatch; unstarted requirements are coverage gaps,
not observed model errors. There is no automatic accuracy-seeking retry.

Verification: 460 offline tests passed, including eight-candidate routing.
All 73 actual initial request contexts were independently rebuilt twice and
matched; no evaluation fields or noncanonical admitted input identities enter
those packets. Generic adapter tests preserve malformed-code no verdicts,
wrong legacy labels, strict-attribution uncertainty, source-oracle failures and
safe exact-cache reuse. 1914 newly installed artifact hashes match. Old source
and evaluation freeze hashes remain unchanged. Run ID was unused at verification.

Launch (leave terminal open, Mac plugged in, lid open):
/bin/zsh "{W/'launch.zsh'}"

After Dispatch closed, independent offline evaluation:
/bin/zsh "{W/'evaluate.zsh'}"

caffeinate prevents idle sleep while each command runs. Inference shows a live
bar, requirement/completed total, candidate/8, phase, calls/36, elapsed and stop.
Detailed request/response, code, feedback, findings, diffs and logs are preserved.
Evaluation shows per-requirement/input/validation progress and preserves its log.
Existing run IDs cannot be overwritten. Do not edit frozen controls while running.

Main reports after evaluation:
outputs/experiments/{run}/EXPANDED_REPORT.txt
outputs/experiments/{run}/EVALUATION_TIERS.json
outputs/experiments/{run}/summary.json
outputs/experiments/{run}/PHYSICAL_USAGE.json
Generic detailed REPORT.txt and every pair's candidate-level reports are kept.
Evaluation runs every distinct saved candidate on unchanged inputs, caching only
identical shape/input/environment/base computations. It never selects a
production candidate by its external score.
'''
(W/'README.txt').write_text(text);print(json.dumps(receipt,indent=2))
