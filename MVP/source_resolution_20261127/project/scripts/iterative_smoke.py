"""Prepare/verify/launch/evaluate the bounded iterative smoke. No implicit inference.
Uses existing hosted_pilot lifecycle and independent frozen evaluation resources.
"""
import argparse,copy,datetime,hashlib,json,os,pathlib,queue,subprocess,sys,threading,time
import checker_smoke as lifecycle
ROOT=pathlib.Path(__file__).resolve().parents[1]
AUDIT='outputs/audits/20261127_ITERATIVE_DIAGNOSTIC_SMOKE_PLAIN_FEEDBACK_V1'
REQUIREMENTS=['I2-005','TRF-010']
REASONS={'I2-005':'Approved source/schema/scope and evaluation available; quantity-valued numeric constraint.','TRF-010':'Approved source/schema/scope and evaluation available; categorical constraint and source branches.'}
sha=lifecycle.sha;load=lifecycle.load;save=lifecycle.save

def path(name):
 p=(ROOT/name).resolve()
 if not p.is_relative_to(ROOT):raise ValueError('PATH_ESCAPE')
 return p

def verify():
 from nltlv2.hosted_pilot import verify as frozen
 plan=load(path(AUDIT+'/plan.json'));frozen(ROOT,load(path(plan['freeze_lock'])))
 for name,h in plan['control_files'].items():
  if sha(path(name))!=h:raise ValueError('SMOKE_CONTROL_INTEGRITY_FAILURE '+name)
 for name,h in load(path(plan['evaluation_lock']))['files'].items():
  if sha(path(name))!=h:raise ValueError('EVALUATION_RESOURCE_CHANGED '+name)
 return plan

def prepare():
 from nltlv2.core import GenerationProject
 from nltlv2.schema import Schema
 from nltlv2.admission import load_admission
 from nltlv2.requests import initial_request
 from nltlv2.token_budget import load_counter,preflight
 from nltlv2.iterative import MAX_CALLS,MAX_SECONDS
 audit=path(AUDIT)
 if audit.exists():raise ValueError('PREPARATION_EXISTS_NO_OVERWRITE')
 original=load(path('outputs/experiments/GPTOSS_CHECKER_DEVELOPMENT20_20261126_01/plan.frozen.json'))
 eval_lock=load(path(original['evaluation_lock']))
 for name,h in eval_lock['files'].items():
  if sha(path(name))!=h:raise ValueError('EVALUATION_INPUT_CHANGED '+name)
 files={};seed=load(path(original['freeze_lock']))
 # Pin current executable identities plus the original frozen source/schema data.
 mutable=('src/','tests/','scripts/','prompts/','configs/','docs/')
 for name,h in seed['files'].items():
  actual=sha(path(name))
  if actual!=h and not name.startswith(mutable):raise ValueError('UNEXPECTED_SOURCE_OR_EVALUATION_CHANGE '+name)
  files[name]=actual
 for folder,pattern in [('src/nltlv2','*.py'),('tests','*.py'),('scripts','*.py'),('prompts','*.txt'),('evaluation','*.py')]:
  for f in path(folder).glob(pattern):files[str(f.relative_to(ROOT))]=sha(f)
 freeze=AUDIT+'/dispatch.freeze.json';manifests={};capacity={};readiness={}
 project=GenerationProject(ROOT);schema=Schema(project)
 for rid in REQUIREMENTS:
  old=load(path('outputs/experiments/GPTOSS_CHECKER_DEVELOPMENT20_20261126_01_'+rid.replace('-','_')+'/manifest.frozen.json'))
  m=copy.deepcopy(old);cfg=m['config'];cfg.pop('repair_limits',None)
  cfg.update(packet_policy='revision_context_v1',review_interface='plain_feedback_v1',review_routing='binary_until_final',workflow='iterative_v1',maximum_candidate_attempts=10,delivery_policy='final_approval',review_contract_version=4,live_progress=True,pipeline_version='0.13.0',continuation=dict(max_provider_calls=MAX_CALLS))
  cfg['context_resolution'].update(max_reviews_per_run=12,max_reviews_per_candidate=3,max_rounds=2)
  m.update(label='HOSTED_GPT_OSS_SHARED_START_SMOKE',pipeline_version='0.13.0',patch_snapshot='ITERATIVE_DIAGNOSTIC_PLAIN_FEEDBACK_V1_20261127',freeze_lock=freeze,requirements=[rid],scope_files={rid:old['scope_files'][rid]},max_physical_calls=MAX_CALLS,max_execution_seconds=MAX_SECONDS,max_reserved_output_tokens=MAX_CALLS*16000,request_timeout_seconds=180,start_requirement_reserve_seconds=0,final_review='Terminal approver only at the configured code-candidate cap; early ordinary reviewer approval stops without a terminal call. Same GPT-OSS model, no repair after final assessment.',selection_reason=REASONS[rid],label_note='Exposed development smoke; same-model final role is not independent-model verification.')
  m['token_limits'].update(local_safety_margin_tokens=1024,require_verified_token_count=True)
  if cfg['model']!='gpt-oss-120b' or cfg['generation_max_tokens']!=16000 or cfg['review_max_tokens']!=16000:raise ValueError('SMOKE_MODEL_OUTPUT_SETTINGS_CHANGED')
  admission=load_admission(project,dict(cfg,admission_file=m['scope_files'][rid]),schema,rid)
  if not admission['valid']:raise ValueError('SMOKE_ADMISSION_NOT_READY '+rid)
  ctx=schema.context(rid);ctx['admission']=admission['context'];ctx['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.'
  request=initial_request(project,ctx,{k:cfg[k] for k in ['model','generation_max_tokens','review_max_tokens']})
  counter=load_counter(ROOT,m['token_limits']);budget=preflight(dict(input=[dict(content=[dict(type='input_text',text=request[k])]) for k in ['system','user']],max_output_tokens=16000),m['token_limits'],counter)
  if budget['exceeds_known_token_limit']:raise ValueError('INITIAL_SMOKE_CAPACITY_NOT_READY '+rid)
  capacity[rid]=budget;readiness[rid]=dict(source=True,schema=True,scope=True,evaluation=True,initial_capacity=True,later_capacity='Verified on complete actual request before every HTTP call; stop without truncation if exceeded',selection_basis=REASONS[rid],exposed_development=True)
  name=AUDIT+'/'+rid.replace('-','_')+'.manifest.json';manifests[rid]=name
  # Keep not-yet-written manifests in memory until all resource checks pass.
  readiness[rid]['manifest']=m
 audit.mkdir()
 save(path(freeze),dict(snapshot_id='ITERATIVE_DIAGNOSTIC_PLAIN_FEEDBACK_V1_20261127',files=files,model_calls=0,historical_results_unchanged=True))
 for rid,name in manifests.items():save(path(name),readiness[rid].pop('manifest'))
 save(audit/'capacity_preflight.json',capacity)
 plan=dict(review_routing='binary_until_final',accuracy_reporting='Evaluate every saved candidate and the actual last candidate regardless of approval; official delivery/approval separate.',final_approver_only_at_limit=True,requirements=REQUIREMENTS,manifests=manifests,freeze_lock=freeze,evaluation_lock=original['evaluation_lock'],evaluation_selection=original['evaluation_selection'],model='gpt-oss-120b',endpoint='https://ai-api-v2.aalto.fi/v1/responses',label='PRESELECTED_EXPOSED_ITERATIVE10_SMOKE',prepared_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),readiness=readiness,per_requirement_limits=dict(code_candidates=10,code_revisions=9,primary_reviews=12,retrieval_rounds=2,final_approval=1,response_corrections_per_review_or_approval=1,physical_calls=36,reserved_output_tokens=576000,dispatch_seconds=MAX_SECONDS,http_timeout_seconds=180),budget_derivation='Ten-candidate capacity envelope remains 36 calls. Binary routing uses at most 10 code calls + (9 ordinary reviews + 1 terminal approval)*2 including one response correction = 30; retrieval adds no model calls. Early approval stops with no terminal call. All calls reserve 16000 output tokens. 36*180 + 600 local-work allowance = 7080 seconds dispatch window; local finalization may add overhead. No unbounded retries.',context_policy='Complete actual supplied text +16000 output +1024 safety margin <=131072 model context before EVERY request. Public pinned o200k_harmony tokenizer; deployed provider framing/revision/lower limits remain unverified. No byte guard, silent truncation or automatic model change.',all_original_and_counterpart_inputs_unchanged=True,cleanup_policy='No automatic deletion. After user reports completed smoke: analyze, inventory exact disposable paths, preserve compact reproducibility evidence and record any deletions. Existing outputs never recursively deleted.',next_stage='After user reports smoke complete, analyze operational behavior before any five-requirement preparation; no accuracy-seeking rerun.',control_files={name:sha(path(name)) for name in list(manifests.values())+[freeze,AUDIT+'/capacity_preflight.json']})
 save(audit/'plan.json',plan);verify();print(json.dumps(dict(prepared=AUDIT,requirements=REQUIREMENTS,limits=plan['per_requirement_limits'],model_calls=0),indent=2))

def credential_path():
 value=os.environ.get('NLTL_ENV_FILE')
 if not value:raise ValueError('NLTL_ENV_FILE_REQUIRED_BEFORE_RUN_CREATION')
 p=pathlib.Path(value).expanduser().resolve()
 if not p.is_file() or p.is_relative_to(ROOT):raise ValueError('EXTERNAL_CREDENTIAL_CONFIGURATION_REQUIRED')
 if os.environ.get('NLTL_ALLOW_MODEL_CALLS')!='YES':raise ValueError('NLTL_ALLOW_MODEL_CALLS_MUST_BE_YES')
 return p

def final_progress_status(run):
 if run.get('final_approval'):return run['final_approval']['status']
 return 'NOT_REQUIRED_EARLY_REVIEWER_APPROVAL' if run.get('early_reviewer_acceptance') else 'NOT_REACHED'

def announce(out,text):
 print(text,flush=True)
 with (out/'live_progress.log').open('a') as f:f.write(text+'\n')

def tee_child(command,logfile,base,rid,completed,total,group_start,candidate_limit=10):
 env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1')
 with logfile.open('x') as log:
  child=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,env=env)
  lines=queue.Queue()
  def read():
   for line in child.stdout:lines.put(line)
  reader=threading.Thread(target=read,daemon=True);reader.start();last=None;next_heartbeat=0
  try:
   while child.poll() is None or reader.is_alive() or not lines.empty():
    try:line=lines.get(timeout=0.25);log.write(line);log.flush()
    except queue.Empty:pass
    state={}
    for wf in ['Single-shot','NLTL']:
     p=base/rid/wf/'progress.json'
     try:
      if p.exists():state=load(p)
     except (ValueError,OSError):pass # Writer may currently be replacing progress; artifacts remain authoritative.
    calls=0
    try:calls=load(base/'provider/physical_calls.json')['started']
    except (ValueError,OSError):pass
    signature=(state.get('candidate',1),state.get('phase','starting'),calls,state.get('stop_reason'))
    if signature!=last or time.monotonic()>=next_heartbeat:
     announce(logfile.parent,f"[{rid} completed {completed}/{total}] candidate {signature[0]}/{candidate_limit} | {signature[1]} | calls {calls}/36 | elapsed {time.monotonic()-group_start:.1f}s | stop {signature[3] or '-'}");last=signature;next_heartbeat=time.monotonic()+5
  except BaseException:
   child.terminate();child.wait(timeout=30);raise
  finally:reader.join(timeout=1);child.stdout.close()
  return child.wait()

def launch(group,allow,max_candidates=10):
 if not allow:raise ValueError('EXPLICIT_MODEL_AUTHORIZATION_REQUIRED')
 if type(max_candidates) is not int or not 1<=max_candidates<=10:raise ValueError('MAX_CANDIDATES_MUST_BE_1_TO_10')
 plan=verify();credential_path();ids={rid:group+'_'+rid.replace('-','_') for rid in plan['requirements']}
 out=path('outputs/experiments/'+group)
 for p in [out]+[path('outputs/experiments/'+identifier) for identifier in ids.values()]:
  if p.exists():raise ValueError('RUN_ALREADY_EXISTS_NO_OVERWRITE '+str(p))
 out.mkdir();runtime=copy.deepcopy(plan);runtime.update(max_candidates=max_candidates,prepared_plan_sha256=sha(path(AUDIT+'/plan.json')),runtime_manifest_sha256={})
 (out/'dispatch_manifests').mkdir()
 for rid,name in plan['manifests'].items():
  m=load(path(name));m['config']['maximum_candidate_attempts']=max_candidates;m['prepared_manifest_sha256']=sha(path(name))
  target=out/'dispatch_manifests'/(rid.replace('-','_')+'.json');save(target,m);runtime['manifests'][rid]=str(target.relative_to(ROOT));runtime['runtime_manifest_sha256'][str(target.relative_to(ROOT))]=sha(target)
 plan=runtime
 save(out/'plan.frozen.json',plan);save(out/'pair_ids.json',ids);started=[];errors=[];start=time.monotonic()
 try:
  for index,(rid,identifier) in enumerate(ids.items()):
   verify()
   for name,h in plan['runtime_manifest_sha256'].items():
    if sha(path(name))!=h:raise ValueError('RUNTIME_MANIFEST_INTEGRITY_FAILURE')
   started.append(identifier);base=path('outputs/experiments/'+identifier)
   save(out/'progress.json',dict(started=started,current=rid,completed=index,total=len(ids)))
   code=tee_child([sys.executable,'-u','-m','nltlv2.hosted_pilot','--project',str(ROOT),'--manifest',plan['manifests'][rid],'--run-id',identifier,'--allow-model-calls'],out/(rid+'.log'),base,rid,index,len(ids),start,max_candidates)
   lifecycle.ROOT=ROOT;receipt=lifecycle.close_pair(base)
   run=load(base/rid/'NLTL/run.json') if (base/rid/'NLTL/run.json').exists() else {}
   announce(out,f"[{rid} completed {index+1}/{len(ids)}] candidate {run.get('candidate_attempts',0)}/{max_candidates} | complete | calls {receipt['physical_calls']}/36 | elapsed {time.monotonic()-start:.1f}s | stop {run.get('stop_reason',run.get('status','NOT_RUN'))} | final {final_progress_status(run)}")
   save(out/'progress.json',dict(started=started,current=rid,completed=index+1,total=len(ids),stop_reason=run.get('stop_reason'),final_approval=final_progress_status(run)))
   fatal={'INFRASTRUCTURE_FAILURE','REQUEST_INTEGRITY_FAILURE','RESOURCE_ATTRIBUTION_UNCERTAIN','CAPACITY_STOP','PROVIDER_CALL_LIMIT_EXHAUSTED','WORKFLOW_TIME_LIMIT_EXHAUSTED','OUTPUT_TOKEN_LIMIT_EXHAUSTED'}
   if code or receipt['errors'] or run.get('status') in fatal or run.get('operational_failure') or (run.get('final_approval') or {}).get('failure_status') in fatal:
    errors.append(dict(requirement=rid,exit_code=code,status=run.get('status'),stop_reason=run.get('stop_reason'),errors=receipt['errors'],further_dispatch_stopped=True));break
 except BaseException as e:errors.append(dict(type=type(e).__name__,diagnostic=str(e),further_dispatch_stopped=True))
 finally:
  receipts={};pending=[]
  for identifier in started:
   try:lifecycle.close_pair(path('outputs/experiments/'+identifier));receipts[identifier]=sha(path('outputs/experiments/'+identifier+'/dispatch_closed.json'))
   except Exception:pending.append(identifier)
  save(out/'dispatch_closed.json',dict(dispatch_closed=not pending,outstanding_provider_processes=0 if not pending else None,pending_closure=pending,pair_receipts=receipts,started=started,not_run=[v for v in ids.values() if v not in started],errors=errors,plan_sha256=sha(out/'plan.frozen.json'),elapsed_seconds=time.monotonic()-start,no_automatic_retry=True))
 announce(out,'Dispatch '+('closed' if not pending else 'closure unavailable')+'. Logs: '+str(out))
 if errors:raise SystemExit(2)

def evaluate(group):
 lifecycle.ROOT=ROOT;out,saved,receipt=lifecycle.closed(group)
 if (out/'summary.json').exists():
  # Historical completed evaluations are read, never recomputed with changed code.
  if load(out/'summary.json')['closure_sha256']!=sha(out/'dispatch_closed.json'):raise ValueError('SAVED_SUMMARY_CLOSURE_CHANGED')
  for identifier in receipt['pair_receipts']:
   base=path('outputs/experiments/'+identifier)
   if load(base/'evaluation/evaluation_complete.json')['dispatch_closed_sha256']!=sha(base/'dispatch_closed.json'):raise ValueError('SAVED_EVALUATION_CLOSURE_CHANGED')
  print('Reusing completed saved evaluation; no validation or model calls.',flush=True)
  print((out/'REPORT.txt').read_text(),flush=True);return
 plan=verify()
 if saved.get('prepared_plan_sha256')!=sha(path(AUDIT+'/plan.json')):raise ValueError('RUN_PLAN_NOT_CURRENT_FROZEN_SMOKE')
 for name,h in saved['runtime_manifest_sha256'].items():
  if sha(path(name))!=h:raise ValueError('RUNTIME_MANIFEST_INTEGRITY_FAILURE')
 plan=saved
 for identifier in receipt['pair_receipts']:
  base=path('outputs/experiments/'+identifier);done=base/'evaluation/evaluation_complete.json'
  if done.exists():
   if load(done)['dispatch_closed_sha256']!=sha(base/'dispatch_closed.json'):raise ValueError('SAVED_EVALUATION_CLOSURE_CHANGED')
   continue
  subprocess.run([sys.executable,'-u',str(path('evaluation/evaluate_iterative_shared_start.py')),'--project',str(ROOT),'--run-id',identifier],check=True)
 from iterative_report import report
 report(ROOT,out,plan,receipt)

def offline_test():
 import unittest
 from nltlv2.core import offline_network_guard
 suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
 with offline_network_guard():result=unittest.TextTestRunner(verbosity=1).run(suite)
 if not result.wasSuccessful():raise SystemExit(1)
 print('Offline verification passed; zero model calls.',flush=True)

def main():
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','verify','offline-test','launch','evaluate']);p.add_argument('--run-id',required=False);p.add_argument('--allow-model-calls',action='store_true');p.add_argument('--max-candidates',type=int,default=10);a=p.parse_args()
 if a.action=='prepare':prepare()
 elif a.action=='verify':verify();print('Iterative smoke freeze verified; no model calls.')
 elif a.action=='offline-test':offline_test()
 else:
  if not a.run_id:raise ValueError('EXPLICIT_NEW_RUN_ID_REQUIRED')
  group=lifecycle.run_id(a.run_id)
  if a.action=='launch':launch(group,a.allow_model_calls,a.max_candidates)
  else:evaluate(group)
if __name__=='__main__':main()
