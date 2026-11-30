"""Read-only aggregation of saved results; never runs models or validation."""
import collections,copy,hashlib,json,pathlib,statistics
W=pathlib.Path(__file__).resolve().parent;M=W.parent
R=M/'capacity_retry_20261128/project';G=R/'outputs/experiments/GPTOSS_CAPACITY_RETRY_N8_20261128_01'
load=lambda p:json.loads(p.read_text())
save=lambda name,x:(W/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
summary=load(G/'summary.json');plan=load(G/'plan.frozen.json');selection=load(R/plan['evaluation_selection']);cases=selection['cases'];ids=load(G/'pair_ids.json')
contracts=load(M/'BENCHMARK_VOCABULARY/FINAL_LOCK_R13/requirement_term_index.json')['dependencyContracts']
mode={rid:contracts[rid]['verificationMode'] for rid in ids};started=[rid for rid in ids if (G.parent/ids[rid]/rid/'Single-shot/run.json').exists()]
arms=['Single-shot','Official NLTL','Last candidate'];rows={a:{} for a in arms};runs={};initials={};diagnostics={};inventories={};technical={};times={};proof=collections.Counter();feedback=collections.Counter();categories=collections.defaultdict(lambda:collections.defaultdict(set));statuses=collections.defaultdict(set)
provider=collections.defaultdict(collections.Counter);provider_time=collections.defaultdict(list);capacity=[];eval_times=[];all_candidate_rows=0;missing_evaluations=0;roles=collections.Counter();distinct_by_requirement={};review_proof=collections.Counter();delivery_errors=collections.Counter();response_states=collections.Counter()
for rid in started:
 b=G.parent/ids[rid];n=b/rid/'NLTL';s=b/rid/'Single-shot';runs[rid]=load(n/'run.json');initials[rid]=load(s/'run.json');inv=load(b/'candidate_inventory.json');inventories[rid]=inv
 ev=load(b/'evaluation/all_candidate_diagnostics.json');all_candidate_rows+=len(ev);diagnostics[rid]=ev;eval_times.append(load(b/'evaluation/evaluation_complete.json')['elapsed_seconds'])
 own=[c for c in cases if c['requirement_id']==rid];missing_evaluations+=len({(i['workflow'],i['version'],c['case_id']) for i in inv for c in own}-{(e['workflow'],e['version'],e['case_id']) for e in ev})
 roles.update(i['workflow'] for i in inv);distinct_by_requirement[rid]=len({i['sha256'] for i in inv})
 shared=load(b/rid/'pair.json') if (b/rid/'pair.json').exists() else {}
 proof['shared_candidate_bytes_equal']+=int((s/'candidate_01.ttl').read_bytes()==(n/'candidate_01.ttl').read_bytes())
 proof['shared_raw_response_equal']+=int(shared.get('shared_raw_equal',False));proof['one_initial_generation']+=int(shared.get('physical_initial_generations')==1)
 for p in n.glob('technical_*.json'):
  d=load(p);v=d['candidate_version'];technical[(rid,v)]=d
  for finding in d['findings']:
   categories['any'][finding['category']].add(rid)
   if v==1:categories['initial'][finding['category']].add(rid)
   if v==(runs[rid].get('last_candidate') or {}).get('version'):categories['last'][finding['category']].add(rid)
 for p in n.glob('request_*.json'):
  if not p.stem.split('_')[-1].isdigit():continue
  q=load(p)
  if q.get('route')=='review':
   body=json.loads(q['user']);v=body['candidate_version'];review_proof['ordinary_requests']+=1
   review_proof['latest_code_exact']+=int(body['full_candidate']==(n/f'candidate_{v:02d}.ttl').read_text())
   review_proof['technical_not_qualified_but_reviewed']+=int(not technical.get((rid,v),{}).get('qualifies',False))
   review_proof['parse_failure_but_reviewed']+=int(technical.get((rid,v),{}).get('analysis_availability',{}).get('turtle_parse')=='FAILED')
  if not q.get('route','').endswith('repair'):continue
  feedback['logical_revision_requests']+=1;v=q['payload']['candidate_version'];payload=q['payload']
  feedback['full_latest_code_equal']+=int(payload['previous_candidate']==(n/f'candidate_{v:02d}.ttl').read_text())
  integrity=n/(p.stem+'_integrity.json');i=load(integrity) if integrity.exists() else {}
  for key in ['feedback_same_version','reviewer_feedback_exact','revision_context_full','previous_code_full']:
   feedback[key]+=int(i.get(key,False))
  feedback['contains_exact_feedback_and_diagnostics']+=int(bool(payload.get('reviewer_feedback')) and isinstance(payload.get('technical_diagnostics'),list))
 for p in (b/'provider').glob('call_*_response.json'):
  d=load(p);route=d.get('token_budget',{}).get('route','UNKNOWN');usage=d.get('usage') or {};provider[route]['calls']+=1
  response_states[str(d.get('status'))]+=1
  if d.get('status')=='incomplete':delivery_errors['incomplete:'+route]+=1
  if not d.get('text') and d.get('status')=='completed':delivery_errors['completed_missing_final:'+route]+=1
  for k in ['input_tokens','output_tokens','total_tokens']:provider[route][k]+=usage.get(k,0) or 0
  provider[route]['seconds']+=d.get('elapsed_seconds',0);provider_time[route].append(d.get('elapsed_seconds',0))
 for p in (b/'provider').glob('capacity_retry_*_trigger.json'):capacity.append(dict(requirement_id=rid,artifact=str(p),**load(p)))
 for p in (b/'provider').glob('capacity_retry_*_exhausted.json'):capacity.append(dict(requirement_id=rid,artifact=str(p),**load(p)))
 for a in arms:
  wf='Single-shot' if a=='Single-shot' else 'NLTL';v=1 if a=='Single-shot' else runs[rid].get('evaluation_candidate') if a=='Official NLTL' else runs[rid]['last_candidate']['version']
  lookup={e['case_id']:e for e in ev if e['workflow']==wf and e['version']==v}
  for c in own:rows[a][c['case_id']]=copy.deepcopy(lookup.get(c['case_id'],dict(requirement_id=rid,case_id=c['case_id'],expected=c['expected'],conforms=None,admitted_conforms=None)))
 times[rid]=dict(initial_seconds=initials[rid]['elapsed_seconds'],continuation_seconds=runs[rid]['elapsed_seconds'],initial_plus_continuation_seconds=initials[rid]['elapsed_seconds']+runs[rid]['elapsed_seconds'],pair_wall_seconds=load(b/'dispatch_closed.json')['elapsed_seconds'])
 for a in arms:
  for c in own:
   row=rows[a][c['case_id']];v=1 if a=='Single-shot' else runs[rid].get('evaluation_candidate') if a=='Official NLTL' else runs[rid]['last_candidate']['version']
   row['saved_technical_qualifies']=technical.get((rid,v),{}).get('qualifies',False)

def score(arm,requirements,gate='raw'):
 requirements=list(requirements);cs=[c for c in cases if c['requirement_id'] in requirements];conf={e:{k:0 for k in ['PASS','FAIL','NO_VERDICT']} for e in ['PASS','FAIL']};by=collections.defaultdict(collections.Counter);strict=collections.Counter();counter=collections.Counter();scope=set()
 for c in cs:
  row=rows[arm].get(c['case_id'],{});v=row.get('conforms')
  if gate=='scope':v=row.get('admitted_conforms')
  if gate=='technical' and not row.get('saved_technical_qualifies'):v=None
  label='NO_VERDICT' if v is None else 'PASS' if v else 'FAIL';conf[c['expected']][label]+=1
  by[c['requirement_id']]['cases']+=1;by[c['requirement_id']]['correct']+=int(label==c['expected']);by[c['requirement_id']]['verdicts']+=int(v is not None)
  if row.get('scope_findings'):scope.add(c['requirement_id'])
  if c.get('counterfactual'):
   counter['cases']+=1;cv=row.get('counterpart_conforms');counter['passed']+=cv is True;counter['failed']+=cv is False;counter['no_verdict']+=cv is None;counter['negative_rejects_counterpart_passes']+=row.get('paired_observation') is True
  if c['expected']=='FAIL':strict[row.get('strict_status','NO_VERDICT')]+=1
 correct=conf['PASS']['PASS']+conf['FAIL']['FAIL'];nv=conf['PASS']['NO_VERDICT']+conf['FAIL']['NO_VERDICT'];verdicts=len(cs)-nv;tp=conf['FAIL']['FAIL'];fp=conf['PASS']['FAIL'];fn=conf['FAIL']['PASS'];tn=conf['PASS']['PASS']
 precision=tp/(tp+fp) if tp+fp else None;recall=tp/(tp+fn) if tp+fn else None
 return dict(requirements=len(requirements),cases=len(cs),correct=correct,false_acceptances=fn,false_rejections=fp,no_verdict=nv,verdicts=verdicts,confusion=conf,macro_accuracy=sum(by[r]['correct']/by[r]['cases'] for r in requirements)/len(requirements) if requirements else None,case_accuracy=correct/len(cs) if cs else None,verdict_coverage=verdicts/len(cs) if cs else None,verdict_only_accuracy=correct/verdicts if verdicts else None,all_original_cases_match=sum(by[r]['correct']==by[r]['cases'] for r in requirements),any_original_verdict=sum(by[r]['verdicts']>0 for r in requirements),scope_violating_requirements=len(scope),counterparts=dict(counter),strict_statuses=dict(strict),completed_verdict_precision_fail_positive=precision,completed_verdict_recall_fail_positive=recall,completed_verdict_f1_fail_positive=2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None)

groups={'planned242':list(ids),'started218':started,'exclude_TRF085': [r for r in started if r!='TRF-085'],'exclude_operational_failures': [r for r in started if runs[r]['status'] not in ['INFRASTRUCTURE_FAILURE','REVIEWER_FORMAT_FAILURE']]}
scores={name:{a:score(a,reqs) for a in arms} for name,reqs in groups.items()}
gated={gate:{a:score(a,started,gate) for a in arms} for gate in ['scope','technical']}
mode_tables={m:{'planned_requirements':sum(mode[r]==m for r in ids),'started_requirements':sum(mode[r]==m for r in started),'arms':{a:score(a,[r for r in started if mode[r]==m]) for a in arms}} for m in sorted(set(mode.values()))}
source_tables={s:{'planned_requirements':sum(r.split('-')[0]==s for r in ids),'started_requirements':sum(r.split('-')[0]==s for r in started),'arms':{a:score(a,[r for r in started if r.split('-')[0]==s]) for a in arms}} for s in ['I2','IMO','IMO26','TRF']}
per=[]
for rid in ids:
 per.append(dict(requirement_id=rid,source_group=rid.split('-')[0],verification_mode=mode[rid],started=rid in started,status=runs.get(rid,{}).get('status','NOT_RUN'),stop_reason=runs.get(rid,{}).get('stop_reason'),last_version=(runs.get(rid,{}).get('last_candidate') or {}).get('version'),final_assessment=(runs.get(rid,{}).get('final_approval') or {}).get('status'),times=times.get(rid),provider_usage=load(G/'PHYSICAL_USAGE.json')['per_requirement'].get(rid),arms={a:score(a,[rid]) for a in arms}))
checkpoints=[]
for n,item in summary['checkpoints'].items():
 checkpoints.append(dict(candidate=int(n),reached=len(item['reached']),cases=item['candidate']['original_cases'],correct=item['candidate']['correct'],wrong=item['candidate']['wrong'],no_verdict=item['candidate']['execution_no_verdict'],macro_accuracy=item['candidate']['macro_requirement_agreement'],shared_initial_macro=item['shared_initial_on_same_requirements']['macro_requirement_agreement']))
fixed8=[]
req8=summary['checkpoints']['8']['reached']
for n in range(1,9):
 x=[next(v for v in summary['trajectories'][rid] if v['version']==n)['summary'] for rid in req8]
 fixed8.append(dict(candidate=n,requirements=len(req8),cases=sum(v['original_cases'] for v in x),correct=sum(v['correct'] for v in x),no_verdict=sum(v['execution_no_verdict'] for v in x),macro_accuracy=statistics.mean(v['macro_requirement_agreement'] for v in x)))
def distribution(values):
 values=list(values);q=statistics.quantiles(values,n=4,method='inclusive')
 return dict(n=len(values),sum=sum(values),mean=statistics.mean(values),median=statistics.median(values),q1=q[0],q3=q[2],min=min(values),max=max(values))
timing={k:distribution(t[k] for t in times.values()) for k in next(iter(times.values()))};timing['offline_per_pair_seconds']=distribution(eval_times)
operation_counts=dict(collections.Counter(r['status'] for r in runs.values()));approval_counts=collections.Counter();raw_approval_counts=collections.Counter();assessment_rows=[]
for rid,r in runs.items():
 a=r.get('final_approval')
 if a:approval_counts[a['status']]+=1;raw_approval_counts[a.get('assessment')]+=1
for decision in ['ACCEPTED','REJECT','HUMAN_REVIEW_REQUIRED','TECHNICALLY_BLOCKED','REVIEWER_FORMAT_FAILURE','INFRASTRUCTURE_FAILURE']:
 reqs=[rid for rid,r in runs.items() if r['status']==decision];assessment_rows.append(dict(decision=decision,**score('Last candidate',reqs)))
changes=collections.Counter();change_rids=collections.defaultdict(set)
for t in summary['repair_transitions']:change_rids[t['change']].add(t['requirement_id'])
req_changes=collections.Counter();case_changes=collections.Counter();comparison_2x2=collections.Counter()
for rid in started:
 a=score('Single-shot',[rid]);b=score('Last candidate',[rid]);key='improved' if b['macro_accuracy']>a['macro_accuracy'] else 'worsened' if b['macro_accuracy']<a['macro_accuracy'] else 'unchanged';req_changes[key]+=1
 for c in [c for c in cases if c['requirement_id']==rid]:
  x=rows['Single-shot'][c['case_id']].get('conforms');y=rows['Last candidate'][c['case_id']].get('conforms');expected=c['expected']=='PASS';xc=x is not None and x==expected;yc=y is not None and y==expected
  comparison_2x2[f'{xc}->{yc}']+=1
  key='NO_VERDICT_TO_VERDICT' if x is None and y is not None else 'VERDICT_TO_NO_VERDICT' if x is not None and y is None else 'WRONG_TO_CORRECT' if not xc and yc else 'CORRECT_TO_WRONG' if xc and not yc else 'UNCHANGED_OR_STILL_INCORRECT';case_changes[key]+=1
repair_causes={k:{'case_transitions':n,'affected_requirements':len(change_rids[k])} for k,n in summary['transition_counts'].items()}
cache=dict(hits=sum(c['hits'] for c in summary['cache'].values()),misses=sum(c['misses'] for c in summary['cache'].values()))
artifacts={'run':str(G),'paper':str(pathlib.Path('/Users/sadisfaction570/Downloads/Ocean_Eng_Journal (48).pdf')),'mode_mapping':str(M/'BENCHMARK_VOCABULARY/FINAL_LOCK_R13/requirement_term_index.json')}
result=dict(artifacts=artifacts,model_calls=0,validation_reruns=0,score_definitions={'macro_accuracy':'Arithmetic mean of each requirement correct/original-case count; no-verdict cases count zero.','raw':'Unchanged execution behavior regardless admission, approval or saved technical eligibility.','scope_gate':'Saved admitted_conforms; out-of-population targeting receives no verdict.','technical_gate':'Post-hoc sensitivity only: use saved NLTL technical qualification for the same initial/last code, no checks rerun.','fail_positive_metrics':'Violation detection is positive. Precision/recall/F1 calculated only over completed verdicts; no-verdict cases excluded, coverage reported separately.'},counts={'planned_requirements':len(ids),'started_requirements':len(started),'nl_candidates':roles['NLTL'],'single_shot_records':roles['Single-shot'],'saved_revisions':roles['NLTL']-len(started),'distinct_shapes_summed_per_requirement':sum(distinct_by_requirement.values()),'candidate_original_case_rows':all_candidate_rows,'missing_candidate_case_evaluations':missing_evaluations,'reached8':len(req8)},shared_initial_proof=dict(proof),feedback_handoff_proof=dict(feedback),scores=scores,gated_scores=gated,by_verification_mode=mode_tables,by_source=source_tables,checkpoints=checkpoints,fixed_reached8_cohort=fixed8,statuses=operation_counts,final_assessment_counts=dict(approval_counts),raw_final_assessment_counts=dict(raw_approval_counts),approvals_vs_behavior=assessment_rows,provider_usage=load(G/'PHYSICAL_USAGE.json'),provider_by_route={k:dict(v) for k,v in provider.items()},timing=timing,capacity_events=capacity,repair_transitions=repair_causes,initial_to_last_requirement_changes=dict(req_changes),initial_to_last_case_changes=dict(case_changes),initial_to_last_correctness_pairs=dict(comparison_2x2),technical_diagnostic_requirements={phase:{cat:{'count':len(rids),'requirements':sorted(rids)} for cat,rids in cats.items()} for phase,cats in categories.items()},cache=cache,per_requirement=per)
result.update(ordinary_review_packet_proof=dict(review_proof),provider_response_states=dict(response_states),provider_delivery_errors=dict(delivery_errors))
save('RESULTS_DATA.json',result)
save('PER_REQUIREMENT_RESULTS.json',per)
print(json.dumps({k:result[k] for k in ['counts','shared_initial_proof','feedback_handoff_proof','statuses','final_assessment_counts','raw_final_assessment_counts','initial_to_last_requirement_changes','cache']},indent=2))
