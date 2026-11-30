"""Expanded n<=8 development profile; v0.13.1 bounded capacity-retry lifecycle."""
import argparse,copy,json,pathlib,re,sys,subprocess
ROOT=pathlib.Path('/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/MVP/research_last_v0140_20261130/project');HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
import iterative_smoke as lifecycle
AUDIT='outputs/audits/20261130_RESEARCH_LAST_N8_V1/smoke';lifecycle.AUDIT=AUDIT
load=lifecycle.load;save=lifecycle.save;sha=lifecycle.sha
original_verify=lifecycle.verify;original_announce=lifecycle.announce

def verify():
 plan=original_verify()
 for name,h in plan['external_controls'].items():
  if sha(pathlib.Path(name))!=h:raise ValueError('EXTERNAL_FROZEN_CONTROL_CHANGED '+name)
 if len(plan['requirements'])!=len(set(plan['requirements'])):raise ValueError('DUPLICATE_REQUIREMENT')
 for rid,name in plan['manifests'].items():
  m=load(ROOT/name)
  if m['config']['maximum_candidate_attempts']!=8 or m['config']['pipeline_version']!='0.14.0' or m['requirements']!=[rid] or m['dispatch_ready'] is not True:raise ValueError('FROZEN_PROFILE_CHANGED')
 return plan
lifecycle.verify=verify

def announce(out,text):
 m=re.search(r'completed (\d+)/(\d+)',text)
 if m:
  done,total=map(int,m.groups());filled=30*done//total;text='['+'#'*filled+'-'*(30-filled)+'] '+text
 original_announce(out,text)
lifecycle.announce=announce

def tier_report(out,plan):
 from checker_smoke_report import arm_summary
 from iterative_report import confusion
 cases=[c for c in load(ROOT/plan['evaluation_selection'])['cases'] if c['requirement_id'] in plan['requirements']];ids=load(out/'pair_ids.json');data={};runs={}
 for rid,identifier in ids.items():
  b=ROOT/'outputs/experiments'/identifier;f=b/'evaluation/all_candidate_diagnostics.json';data[rid]=load(f) if f.exists() else [];f=b/rid/'NLTL/run.json';runs[rid]=load(f) if f.exists() else {}
 result={}
 for tier in ['ALL_RETAINED_LABELS_EXPLORATORY','EXISTING_REVIEWED20_SUBSET','ADDITIONAL_SOURCE_REVIEWED','OTHER_HISTORICAL_LABELS']:
  selected=cases if tier=='ALL_RETAINED_LABELS_EXPLORATORY' else [c for c in cases if c['evaluation_tier']==tier];requirements=[r for r in plan['requirements'] if any(c['requirement_id']==r for c in selected)];arms={}
  if not requirements:continue
  for arm in ['Single-shot','NLTL v2.0']:
   rows=[]
   for c in selected:
    rid=c['requirement_id'];v=1 if arm=='Single-shot' else runs[rid].get('evaluation_candidate') if arm=='NLTL v2.0' else (runs[rid].get('last_candidate') or {}).get('version');wf='Single-shot' if arm=='Single-shot' else 'NLTL'
    found=next((r for r in data[rid] if r['workflow']==wf and r['version']==v and r['case_id']==c['case_id']),None)
    attempted=found is not None or (ROOT/'outputs/experiments'/ids[rid]/rid/wf/'run.json').exists()
    row=dict(found) if found else dict(requirement_id=rid,case_id=c['case_id'],expected=c['expected'],conforms=None)
    row['execution_status']='NOT_RUN' if not attempted else 'NO_VERDICT' if row.get('conforms') is None else 'EVALUATED_UNCHANGED';rows.append(row)
   arms[arm]=dict(**arm_summary(rows,selected,requirements),confusion=confusion(rows),unstarted_original_cases=sum(r['execution_status']=='NOT_RUN' for r in rows),attempted_no_verdict_original_cases=sum(r['execution_status']=='NO_VERDICT' for r in rows))
  result[tier]=dict(requirements=requirements,original_cases=len(selected),counterparts=sum(bool(c.get('counterfactual')) for c in selected),arms=arms,interpretation='Historical expected labels are preserved; agreement is not newly certified regulatory correctness.' if tier in ['ALL_RETAINED_LABELS_EXPLORATORY','OTHER_HISTORICAL_LABELS'] else 'Finite source-reviewed represented cases only; coverage limits remain.')
 save(out/'EVALUATION_TIERS.json',dict(tiers=result,model_calls=0,qualification='Unstarted cases are coverage gaps, not observed model failures. Historical-label agreement and source-reviewed results are separate.'))
 physical_usage(out,plan)
 closure=load(out/'dispatch_closed.json');usage=load(out/'PHYSICAL_USAGE.json')
 report=['EXPANDED GPT-OSS N<=8 — EXPOSED DEVELOPMENT','The combined score uses historical labels; read the source-reviewed subsets separately.', 'Planned requirements '+str(len(plan['requirements']))+'; dispatched '+str(len(closure.get('started',[])))+'; not started '+str(len(closure.get('not_run',[]))), 'Dispatch errors: '+json.dumps(closure.get('errors',[])), 'Physical provider usage including the one shared initial: '+json.dumps(usage['totals'])]
 for tier,item in result.items():
  report += ['',tier+': '+str(item['original_cases'])+' originals, '+str(item['counterparts'])+' counterparts']
  for arm,values in item['arms'].items():report += [arm+': correct '+str(values['correct'])+'/'+str(values['original_cases'])+'; macro requirement agreement '+str(round(values['macro_requirement_agreement'],4))+'; all-tests-pass requirements '+str(values['requirements_all_tests_pass'])+'/'+str(len(item['requirements']))+'; confusion '+json.dumps(values['confusion'])+'; not started '+str(values['unstarted_original_cases'])+'; attempted/no verdict '+str(values['attempted_no_verdict_original_cases'])]
 report += ['','Full trajectories, approval, checkpoints, scope, execution and cache: REPORT.txt / summary.json.','Detailed source-review separation: EVALUATION_TIERS.json.','No evaluation score selects or revises production code.']
 (out/'EXPANDED_REPORT.txt').write_text('\n'.join(report)+'\n');print('\n'.join(report),flush=True)

def physical_usage(out,plan):
 import collections
 totals=collections.Counter();routes=collections.Counter();per={}
 for rid,identifier in load(out/'pair_ids.json').items():
  provider=ROOT/'outputs/experiments'/identifier/'provider';marker=provider/'physical_calls.json';started=load(marker).get('started',0) if marker.exists() else 0;bucket=collections.Counter();phase=collections.Counter();responses=0;uncertain=[]
  for f in sorted(provider.glob('call_*_response.json')):
   response=load(f);responses+=1;request=f.with_name(f.name.replace('_response','_request'));route=load(request)['route'] if request.exists() else 'UNKNOWN';phase[route]+=1;usage=response.get('usage') or {}
   for k in ['input_tokens','output_tokens','total_tokens']:bucket[k]+=usage.get(k,0) or 0
   bucket['provider_seconds']+=response.get('elapsed_seconds',0) or 0
   if response.get('identity_status')!='MATCH' or not usage:uncertain.append(dict(call=response.get('physical_call'),identity=response.get('identity_status'),usage_available=bool(usage)))
  bucket['started_calls']=started;bucket['saved_response_records']=responses;bucket['missing_response_records']=max(0,started-responses);totals.update(bucket);routes.update(phase);per[rid]=dict(bucket,routes=dict(phase),uncertainty=uncertain)
 save(out/'PHYSICAL_USAGE.json',dict(totals=dict(totals),routes=dict(routes),per_requirement=per,shared_initial_counted_once=True,includes_initial_generation=True,model_calls_during_offline_reporting=0,dispatch_wall_seconds=load(out/'dispatch_closed.json').get('elapsed_seconds')))


def evaluate(group):
 lifecycle.lifecycle.ROOT=ROOT;out,saved,receipt=lifecycle.lifecycle.closed(group);plan=verify()
 if saved.get('prepared_plan_sha256')!=sha(ROOT/AUDIT/'plan.json'):raise ValueError('RUN_PREPARATION_MISMATCH')
 for name,h in saved['runtime_manifest_sha256'].items():
  if sha(ROOT/name)!=h:raise ValueError('RUNTIME_MANIFEST_CHANGED')
 if (out/'summary.json').exists():
  if load(out/'summary.json')['closure_sha256']!=sha(out/'dispatch_closed.json'):raise ValueError('SAVED_CLOSURE_CHANGED')
 for index,identifier in enumerate(receipt['pair_receipts'],1):
  b=ROOT/'outputs/experiments'/identifier;done=b/'evaluation/evaluation_complete.json'
  if done.exists():
   if load(done)['dispatch_closed_sha256']!=sha(b/'dispatch_closed.json'):raise ValueError('SAVED_EVALUATION_CLOSURE_CHANGED')
   print('Reusing completed offline evaluation '+identifier,flush=True);continue
  print('[Evaluation '+str(index)+'/'+str(len(receipt['pair_receipts']))+'] '+identifier,flush=True)
  subprocess.run([sys.executable,'-u',str(HERE/'evaluate_expanded_saved.py'),'--project',str(ROOT),'--run-id',identifier],check=True)
 if not (out/'summary.json').exists():
  from iterative_report import report
  report(ROOT,out,saved,receipt)
 if not (out/'EVALUATION_TIERS.json').exists():tier_report(out,saved)
 else:print((out/'EXPANDED_REPORT.txt').read_text(),flush=True)
 print('Offline evaluation complete; zero model calls. Results: '+str(out),flush=True)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['verify','offline-test','launch','evaluate']);p.add_argument('--run-id');p.add_argument('--max-candidates',type=int,default=8);p.add_argument('--allow-model-calls',action='store_true');p.add_argument('--profile',choices=['smoke','full'],default='smoke');a=p.parse_args()
 global AUDIT
 AUDIT='outputs/audits/20261130_RESEARCH_LAST_N8_V1/'+a.profile;lifecycle.AUDIT=AUDIT
 if a.action=='verify':plan=verify();print('Expanded frozen profile verified: '+str(len(plan['requirements']))+' requirements, n<=8; no model calls.',flush=True)
 elif a.action=='offline-test':lifecycle.offline_test()
 else:
  if not a.run_id:raise ValueError('EXPLICIT_NEW_RUN_ID_REQUIRED')
  group=lifecycle.lifecycle.run_id(a.run_id)
  if a.action=='launch':
   if a.max_candidates!=8:raise ValueError('THIS_FROZEN_PROFILE_REQUIRES_N8')
   lifecycle.launch(group,a.allow_model_calls,8)
  else:evaluate(group)
if __name__=='__main__':main()
