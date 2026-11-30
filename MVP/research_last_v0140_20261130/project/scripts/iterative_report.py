"""Saved post-closure results only. Never selects a production candidate."""
import collections,json,pathlib
from checker_smoke_report import arm_summary,load,sha

def confusion(rows):
 out={e:{a:0 for a in ['PASS','FAIL','NO_VERDICT']} for e in ['PASS','FAIL']}
 for r in rows:
  v=r.get('conforms');out[r['expected']]['NO_VERDICT' if v is None else 'PASS' if v else 'FAIL']+=1
 return out

def report(root,out,plan,closure):
 cap=plan.get('max_candidates',plan.get('configured_max_candidates',10))
 dest=out/'summary.json'
 if dest.exists():raise ValueError('SUMMARY_ALREADY_EXISTS_NO_OVERWRITE')
 cases=[c for c in load(root/plan['evaluation_selection'])['cases'] if c['requirement_id'] in plan['requirements']]
 by_id=load(out/'pair_ids.json');rows_by={};runs={};operational={};cache={};trajectories={};transitions=[]
 for rid,identifier in by_id.items():
  base=root/'outputs/experiments'/identifier
  rows_by[rid]=load(base/'evaluation/all_candidate_diagnostics.json') if (base/'evaluation/evaluation_complete.json').exists() else []
  p=base/rid/'NLTL/run.json';runs[rid]=load(p) if p.exists() else {};operational[rid]=dict(status=runs[rid].get('status','NOT_RUN'),stop_reason=runs[rid].get('stop_reason'),delivery=runs[rid].get('delivery'),approval=runs[rid].get('final_approval'),candidates=runs[rid].get('candidate_attempts',0),max_candidates=runs[rid].get('effective_max_candidates'),calls=runs[rid].get('provider_calls',0),usage=runs[rid].get('token_usage'),seconds=runs[rid].get('elapsed_seconds'),routes=runs[rid].get('call_counts_by_route',{}))
  cp=base/'evaluation/raw_validation_cache.json'
  if cp.exists():
   c=load(cp);cache[rid]={k:c[k] for k in ['hits','misses','environment_sha256']}
 def selected(rid,wf,v):
  source=rows_by[rid];return [next((r for r in source if r['workflow']==wf and r['version']==v and r['case_id']==c['case_id']),dict(requirement_id=rid,case_id=c['case_id'],expected=c['expected'],conforms=None,counterpart_conforms=None)) for c in cases if c['requirement_id']==rid]
 def summarize(rows,ids):return dict(**arm_summary(rows,cases,ids),confusion=confusion(rows))
 arms={}
 order=['Single-shot','Last NLTL diagnostic','Official NLTL'] if plan.get('review_routing')=='binary_until_final' else ['Single-shot','Official NLTL','Last NLTL diagnostic']
 if plan.get('research_output_policy')=='research_last_candidate':order=['Single-shot','NLTL v2.0']
 for arm in order:
  rows=[]
  for rid in plan['requirements']:
   v=1 if arm=='Single-shot' else runs[rid].get('evaluation_candidate') if arm in ['Official NLTL','NLTL v2.0'] else (runs[rid].get('last_candidate') or {}).get('version')
   rows+=selected(rid,'Single-shot' if arm=='Single-shot' else 'NLTL',v)
  arms[arm]=summarize(rows,plan['requirements'])
 checkpoints={}
 for n in (range(1,cap+1) if plan.get('review_routing')=='binary_until_final' else [1,3,5,10]):
  reached=[rid for rid in plan['requirements'] if any(r['workflow']=='NLTL' and r['version']==n for r in rows_by[rid])]
  checkpoints[str(n)]=dict(reached=reached,not_reached=[r for r in plan['requirements'] if r not in reached],candidate=summarize([r for rid in reached for r in selected(rid,'NLTL',n)],reached) if reached else None,shared_initial_on_same_requirements=summarize([r for rid in reached for r in selected(rid,'Single-shot',1)],reached) if reached else None)
 for rid in plan['requirements']:
  versions=sorted({r['version'] for r in rows_by[rid] if r['workflow']=='NLTL'});trajectories[rid]=[]
  for v in versions:
   rs=selected(rid,'NLTL',v);h=next((h for h in runs[rid].get('history',[]) if h['version']==v),{})
   trajectories[rid].append(dict(version=v,sha256=rs[0].get('sha256') if rs else None,internal_status=h.get('status'),review=(h.get('review') or {}).get('assessment'),technical_qualifies=h.get('technical',{}).get('qualifies'),summary=summarize(rs,[rid])))
   if v==1:continue
   before=selected(rid,'NLTL',v-1)
   for a,b in zip(before,rs):
    for role in ['fixture']+(['counterfactual'] if 'counterpart_conforms' in b else []):
     key='conforms' if role=='fixture' else 'counterpart_conforms';x,y=a.get(key),b.get(key);expected=b['expected']=='PASS' if role=='fixture' else True
     change='UNCHANGED' if x==y else 'EXECUTION_RECOVERY' if x is None and y is not None else 'EXECUTION_REGRESSION' if y is None else 'RECOVERY' if y==expected else 'REGRESSION'
     transitions.append(dict(requirement_id=rid,case_id=b['case_id'],role=role,previous_version=v-1,version=v,before=x,after=y,change=change))
 summary=dict(label=plan.get('label','ITERATIVE_EXPOSED_DEVELOPMENT_SMOKE'),held_out=False,requirements=plan['requirements'],fixed_original_cases=len(cases),fixed_counterparts=sum(bool(c.get('counterfactual')) for c in cases),arms=arms,checkpoints=checkpoints,trajectories=trajectories,operational=operational,cache=cache,repair_transitions=transitions,transition_counts=dict(collections.Counter(x['change'] for x in transitions)),closure_sha256=sha(out/'dispatch_closed.json'),errors=closure['errors'],model_calls_in_report=0,qualification='Expected FAIL rejection is ordinary agreement only; strict intended attribution is separate. Checkpoints score reached requirements only, alongside their identical initial baseline. Missing iterations are not imputed. Last candidates remain diagnostics; no external-score selection.')
 summary['primary_accuracy_comparison']={'baseline':'Single-shot','nltl':'Last NLTL diagnostic','basis':'Actual last saved code, independently evaluated regardless of approval. Official delivery and approval remain separate; this does not authorize unapproved code.'}
 if plan.get('research_output_policy')=='research_last_candidate':
  summary['primary_accuracy_comparison']=dict(baseline='Single-shot',nltl='NLTL v2.0',basis='Actual last saved candidate under the preregistered research policy; approval recorded separately')
  summary['qualification']='Research output is the actual last saved candidate. Approval and technical outcomes remain explicit. Missing outputs receive no verdict. No external-score selection.'
 # Branch coverage describes actual routing, never assumes ten iterations occurred.
 routes=collections.Counter(k for run in runs.values() for k,n in run.get('call_counts_by_route',{}).items() for _ in range(n))
 summary['exercised_branches']=dict(plain_feedback_revisions=any(run.get('review_interface')=='plain_feedback_v1' and run.get('repair_calls',0)>0 for run in runs.values()),reviewer_guided_revisions=any(run.get('repair_counts',{}).get('reviewer_guided',0)>0 for run in runs.values()),uncertainty_feedback=any(run.get('repair_counts',{}).get('uncertainty',0) for run in runs.values()),technical_revisions=any(run.get('repair_counts',{}).get('technical',0) for run in runs.values()),semantic_revisions=any(run.get('repair_counts',{}).get('semantic',0) for run in runs.values()),mixed_revisions=any(run.get('repair_counts',{}).get('mixed',0) for run in runs.values()),ten_candidates=any(run.get('candidate_attempts')==10 for run in runs.values()),review_corrections=bool(routes['review_format_retry']),final_approval=bool(routes['review_final_approval']),final_corrections=bool(routes['review_final_approval_retry']),capacity_stop=any(run.get('status')=='CAPACITY_STOP' for run in runs.values()))
 dest.write_text(json.dumps(summary,indent=2)+'\n')
 lines=[f'ITERATIVE {cap}-CANDIDATE SMOKE — EXPOSED DEVELOPMENT','Primary code-accuracy comparison follows the frozen output policy. Approval is recorded separately.',f"Fixed tests: {len(cases)} originals + {summary['fixed_counterparts']} counterparts."]
 for arm,s in arms.items():
  lines += ['',arm,f"Ordinary correct {s['correct']}/{s['original_cases']}; macro requirement agreement {s['macro_requirement_agreement']:.4f}; all-tests-pass requirements {s['requirements_all_tests_pass']}/{len(plan['requirements'])}", 'Confusion (expected -> actual): '+json.dumps(s['confusion']),'Strict: '+json.dumps(s['strict_statuses']),f"Counterparts accepted {s['counterparts_accepted']}/{s['counterparts']}; executable originals {s['original_executable']}/{s['original_cases']}; scope-violating requirements {s['scope_violating_requirements']}"]
 lines += ['', 'Actual checkpoints: '+json.dumps({n:dict(reached=s['reached'],not_reached=s['not_reached']) for n,s in checkpoints.items()}),'Actual stops and approval: '+json.dumps(operational,indent=2),'Exercised branches (false = unexercised, not passed): '+json.dumps(summary['exercised_branches']),'Adjacent transitions: '+json.dumps(summary['transition_counts']),'Raw evaluation cache: '+json.dumps(cache),summary['qualification'],'No accuracy-based rerun or expansion is automatic.']
 (out/'REPORT.txt').write_text('\n'.join(lines)+'\n');print('\n'.join(lines[:22]),flush=True)
