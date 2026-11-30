"""Post-closure accounting only. No candidate selection, inference or validation."""
import json,hashlib,collections,pathlib

def load(p):return json.loads(pathlib.Path(p).read_text())
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def arm_summary(rows,cases,requirements):
 totals=collections.Counter();strict=collections.Counter();admitted_strict=collections.Counter();per={}
 for rid in requirements:
  selected=[r for r in rows if r['requirement_id']==rid];planned=[c for c in cases if c['requirement_id']==rid];counts=collections.Counter()
  for c in planned:
   row=next(r for r in selected if r['case_id']==c['case_id']);actual=row.get('conforms');expected=c['expected']=='PASS'
   counts['original_cases']+=1;counts['correct']+=actual is not None and actual==expected;counts['wrong']+=actual is not None and actual!=expected;counts['execution_no_verdict']+=actual is None;counts['original_executable']+=actual is not None
   counts['positives']+=expected;counts['positive_accepted']+=expected and actual is True
   counts['scope_violation_cases']+=bool(row.get('scope_findings'))
   for role in ['fixture']+(['counterfactual'] if c.get('counterfactual') else []):
    value=row.get('conforms') if role=='fixture' else row.get('counterpart_conforms')
    exp=expected if role=='fixture' else True
    counts['all_tests']+=1;counts['all_tests_correct']+=value is not None and value==exp;counts['all_tests_executable']+=value is not None
    if role=='counterfactual':counts['counterparts']+=1;counts['counterparts_accepted']+=value is True;counts['counterparts_executable']+=value is not None
   if not expected:
    strict[row.get('strict_status') or 'NO_VERDICT']+=1;admitted_strict[row.get('admitted_strict_status') or ('INADMISSIBLE_SCOPE' if row.get('scope_findings') else row.get('strict_status')) or 'NO_VERDICT']+=1
  counts['scope_violating_requirements']=any(r.get('scope_findings') for r in selected)
  counts['requirements_all_tests_pass']=counts['all_tests_correct']==counts['all_tests'] and bool(counts['all_tests'])
  totals.update(counts);per[rid]=dict(counts,ordinary_agreement=counts['correct']/counts['original_cases'] if counts['original_cases'] else None,all_tests_pass=bool(counts['requirements_all_tests_pass']))
 return dict(totals,case_weighted_ordinary_agreement=totals['correct']/totals['original_cases'] if totals['original_cases'] else None,
  macro_requirement_agreement=sum(v['ordinary_agreement'] or 0 for v in per.values())/len(requirements),
  strict_statuses=dict(strict),scope_qualified_strict_statuses=dict(admitted_strict),per_requirement=per)

def report(root,out,plan,closure):
 destination=out/'summary.json'
 if destination.exists():raise ValueError('SUMMARY_ALREADY_EXISTS_NO_OVERWRITE')
 if not closure.get('dispatch_closed') or closure.get('outstanding_provider_processes')!=0:raise ValueError('CLOSURE_REQUIRED')
 cases=[c for c in load(root/plan['evaluation_selection'])['cases'] if c['requirement_id'] in plan['requirements']]
 arms={k:[] for k in ['Single-shot','Official NLTL','Last NLTL diagnostic']};transitions=[];operational={};timings={};tokens=collections.Counter()
 for rid,identifier in load(out/'pair_ids.json').items():
  base=root/'outputs/experiments'/identifier;complete=base/'evaluation/evaluation_complete.json'
  rows=load(base/'evaluation/all_candidate_diagnostics.json') if complete.exists() else []
  selection=load(base/'selected_outputs.json') if (base/'selected_outputs.json').exists() else {'workflows':{'NLTL':{rid:{}}}}
  last=max((r['version'] for r in rows if r['workflow']=='NLTL'),default=None)
  versions={'Single-shot':('Single-shot',1),'Official NLTL':('NLTL',selection['workflows']['NLTL'][rid].get('version')),'Last NLTL diagnostic':('NLTL',last)}
  operational[rid]=dict(run_id=identifier,official=selection['workflows']['NLTL'][rid],last_version=last,internal_approval_separate_from_correctness=True)
  for arm,(wf,v) in versions.items():
   for c in cases:
    if c['requirement_id']!=rid:continue
    row=next((r for r in rows if r['workflow']==wf and r['version']==v and r['case_id']==c['case_id']),None)
    arms[arm].append(row or dict(requirement_id=rid,case_id=c['case_id'],expected=c['expected'],conforms=None,counterpart_conforms=None,strict_status='NO_VERDICT' if c['expected']=='FAIL' else None,execution_status='NO_VERDICT' if rows else 'NOT_RUN'))
  for wf in ['Single-shot','NLTL']:
   d=base/rid/wf;p=d/'run.json'
   if not p.exists():continue
   run=load(p);categories=collections.defaultdict(lambda:dict(seconds=0,calls=0,input_tokens=0,output_tokens=0,total_tokens=0))
   for h in run.get('history',[]):
    for metric in h.get('request_metrics',[]):
     kind=metric.get('route','UNKNOWN');bucket=categories[kind];bucket['calls']+=1;bucket['seconds']+=metric.get('elapsed_seconds',0)
     for key in ['input_tokens','output_tokens','total_tokens']:bucket[key]+=(metric.get('usage') or {}).get(key,0) or 0
   check_seconds=sum(h.get('deterministic_check_seconds',0) for h in run.get('history',[]))
   timings[rid+'/'+wf]=dict(request_routes=dict(categories),check_seconds=check_seconds,workflow_seconds=run.get('elapsed_seconds'),technical_semantic_repairs=run.get('repair_counts',{}),provider_calls=run.get('provider_calls'),internal_status=run['status'])
   for bucket in categories.values():
    for key in ['input_tokens','output_tokens','total_tokens']:tokens[key]+=bucket[key]
  timings[rid+'/evaluation']=load(complete)['elapsed_seconds'] if complete.exists() else None
  for new in [r for r in rows if r['workflow']=='NLTL' and r['version']>1]:
   old=next(r for r in rows if r['workflow']=='NLTL' and r['version']==new['version']-1 and r['case_id']==new['case_id'])
   for role in ['fixture']+(['counterfactual'] if 'counterfactual' in new['verdicts'] else []):
    a=old['verdicts'][role];b=new['verdicts'][role];expected=new['expected']=='PASS' if role=='fixture' else True
    before=a.get('conforms');after=b.get('conforms');change='UNCHANGED' if before==after else 'EXECUTION_RECOVERY' if before is None and after is not None else 'EXECUTION_REGRESSION' if after is None else 'RECOVERY' if after==expected else 'REGRESSION'
    transitions.append(dict(requirement=rid,before_version=old['version'],after_version=new['version'],case_id=new['case_id'],role=role,change=change,before=a,after=b,strict_before=old.get('strict_status'),strict_after=new.get('strict_status'),diff=str(base/rid/'NLTL'/f"diff_{old['version']:02}_{new['version']:02}.patch")))
 summary=dict(label='FRESH_SHARED_START_EXPOSED_DEVELOPMENT_SMOKE',held_out=False,requirements=plan['requirements'],fixed_original_cases=len(cases),fixed_counterparts=sum(bool(c.get('counterfactual')) for c in cases),
  arms={arm:arm_summary(rs,cases,plan['requirements']) for arm,rs in arms.items()},operational=operational,tokens=dict(tokens),timings=timings,
  provider_internal_timings='UNAVAILABLE',repair_transitions=transitions,closure_sha256=sha(out/'dispatch_closed.json'),errors=closure['errors'],
  qualification='Last candidate is diagnostic only, including rejected, unexecutable and out-of-scope outputs. No score-based selection. Ordinary agreement is not strict intended-defect detection.',model_calls_in_report=0)
 destination.write_text(json.dumps(summary,indent=2)+'\n')
 lines=['GPT-OSS CHECKER SMOKE — DEVELOPMENT, NOT HELD OUT',f"Fixed denominators: {len(cases)} originals, {summary['fixed_counterparts']} counterparts",'']
 for arm,s in summary['arms'].items():
  lines += [arm,f"Original agreement {s['correct']}/{s['original_cases']}; macro requirement agreement {s['macro_requirement_agreement']:.3f}; requirements passing all original+counterpart tests {s['requirements_all_tests_pass']}/{len(plan['requirements'])}",f"Positive acceptance {s['positive_accepted']}/{s['positives']}; counterpart acceptance {s['counterparts_accepted']}/{s['counterparts']}; original execution {s['original_executable']}/{s['original_cases']}; scope-violating requirements {s['scope_violating_requirements']}",'Strict: '+json.dumps(s['strict_statuses']),json.dumps(s['per_requirement'],indent=2),'']
 lines+=['Internal approval: '+json.dumps(operational,indent=2),'Tokens and timings: '+json.dumps(dict(tokens=dict(tokens),timings=timings),indent=2),'Exact adjacent repair diffs, violations and counterpart transitions: summary.json','Infrastructure/closure errors: '+json.dumps(closure['errors']),'No accuracy-based rerun is authorized. A software/infrastructure defect stops further dispatch.']
 (out/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines[:20]))
