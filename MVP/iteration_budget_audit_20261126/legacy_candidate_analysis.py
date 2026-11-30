from pathlib import Path
import zipfile,csv,io,json,collections
with zipfile.ZipFile('../FULL_CANDIDATE_SUMMARIES.zip') as z:
 read=lambda suffix:list(csv.DictReader(io.StringIO(z.read(next(n for n in z.namelist() if n.endswith('/'+suffix))).decode())))
 rows=read('candidate_summary.csv');trans=read('repair_transitions.csv')
groups=collections.defaultdict(list)
for x in rows:groups[(x['generation_run'],x['requirement_id'])].append(x)
for v in groups.values():v.sort(key=lambda x:int(x['attempt_number']))
by={}
for n in [1,2,3,4]:
 selected=[max((x for x in v if int(x['attempt_number'])<=n),key=lambda x:int(x['attempt_number'])) for v in groups.values()]
 by[n]=dict(available_requirement_runs=len(selected),unique_requirements=len({x['requirement_id'] for x in selected}),raw_last_candidate_exact=sum(x['exact_requirement_behavioral_correctness']=='True' for x in selected),case_correct=sum(int(x['cases_correct']) for x in selected),case_total=sum(int(x['cases_total']) for x in selected),reached=sum(any(int(x['attempt_number'])==n for x in v) for v in groups.values()))
steps={}
for n in [2,3,4]:
 a=[x for x in trans if int(x['to_attempt'])==n];steps[n]=dict(transition_count=len(a),counts=dict(collections.Counter(x['transition_class'] for x in a)),requirements={k:len({x['requirement_id'] for x in a if x['transition_class']==k}) for k in sorted({x['transition_class'] for x in a})})
d=dict(candidate_rows=len(rows),requirement_runs=len(groups),unique_requirements=len({x['requirement_id'] for x in rows}),generation_runs=sorted({x['generation_run'] for x in rows}),max_observed_candidate=max(int(x['attempt_number']) for x in rows),raw_diagnostic_budget_snapshots=by,adjacent_transitions=steps,qualification='Historical main LUNA model/pipeline only. Existing saved evaluation, no reruns. Raw last-produced snapshots retain early stopped outputs; not counterfactual official approval. Missing zero-candidate runs are not fabricated. Distinct source/schema/evaluation policy from current GPT-OSS; cannot establish its ideal n.')
Path('iteration_budget_audit_20261126/legacy_candidate_curves.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))
