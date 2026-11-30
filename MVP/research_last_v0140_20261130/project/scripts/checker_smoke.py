"""Thin two-pair handoff around existing hosted dispatch and offline evaluation.
Only `launch --allow-model-calls` can dispatch. No automatic accuracy-based rerun.
"""
import argparse,copy,datetime,hashlib,json,pathlib,subprocess,sys,os
ROOT=pathlib.Path(__file__).resolve().parents[1]
AUDIT='outputs/audits/20261126_CHECKER_FIXES_SMOKE_V4'
REQUIREMENTS=['TRF-015','TRF-036'] # Fixed before new inference; exposed development.
ORIGINAL='outputs/experiments/20261125_20_10_GPTOSS_TRF_015_01/manifest.frozen.json'
def load(p):return json.loads(pathlib.Path(p).read_text())
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def save(p,x):pathlib.Path(p).write_text(json.dumps(x,indent=2)+'\n')
def path(name):
 p=(ROOT/name).resolve()
 if not p.is_relative_to(ROOT):raise ValueError('PATH_ESCAPE')
 return p
def run_id(value):
 import re
 if not re.fullmatch(r'[A-Za-z0-9_-]+',value):raise ValueError('INVALID_RUN_ID')
 return value
def verify():
 from nltlv2.hosted_pilot import verify as frozen
 plan=load(path(AUDIT+'/plan.json'));frozen(ROOT,load(path(plan['freeze_lock'])))
 for name,h in plan['control_files'].items():
  if sha(path(name))!=h:raise ValueError('SMOKE_CONTROL_INTEGRITY_FAILURE '+name)
 lock=load(path(plan['evaluation_lock']))
 for name,h in lock['files'].items():
  if sha(path(name))!=h:raise ValueError('EVALUATION_RESOURCE_CHANGED '+name)
 return plan

def prepare():
 audit=path(AUDIT);audit.mkdir(exist_ok=False)
 original=load(path(ORIGINAL));old=load(path(original['freeze_lock']));files={}
 changed={'src/nltlv2/checks.py','src/nltlv2/sparql_analysis.py','src/nltlv2/runner.py','src/nltlv2/token_budget.py','tests/test_general_pipeline.py'}
 for name,h in old['files'].items():
  actual=sha(path(name))
  if actual!=h and name not in changed:raise ValueError('UNEXPECTED_RESOURCE_CHANGE '+name)
  files[name]=actual
 for folder in ['src/nltlv2','tests','scripts']:
  for f in path(folder).glob('*.py'):files[str(f.relative_to(ROOT))]=sha(f)
 # Verify all unchanged external evaluation resources before freezing controls.
 evaluation_lock=load(path(original['evaluation_lock']))
 for name,h in evaluation_lock['files'].items():
  if sha(path(name))!=h:raise ValueError('EVALUATION_INPUT_CHANGED '+name)
 freeze=AUDIT+'/dispatch.freeze.json';save(path(freeze),dict(snapshot_id='V0115_GENERAL_CHECKER_FIXES_20261126_V4',files=files,production_prompts='UNCHANGED',model_calls=0))
 manifests={}
 for rid in REQUIREMENTS:
  saved=load(path('outputs/experiments/20261125_20_10_GPTOSS_'+rid.replace('-','_')+'_01/manifest.frozen.json'))
  m=copy.deepcopy(saved);m.update(label='HOSTED_GPT_OSS_SHARED_START_SMOKE',pipeline_version='0.11.5',patch_snapshot='V0115_GENERAL_CHECKER_FIXES_20261126_V4',freeze_lock=freeze)
  m['requirements']=[rid];m['scope_files']={rid:saved['scope_files'][rid]};m['max_physical_calls']=11;m['max_execution_seconds']=600;m['max_reserved_output_tokens']=176000
  m['token_limits'].update(local_safety_margin_tokens=8192,require_verified_token_count=True)
  m['selection_reason']='Predetermined exposed development requirement; fresh inference only. '+('Foreign query predicate roles and engine namespace context.' if rid=='TRF-015' else 'Legal nested helper activation versus unsupported global-target reviewer claims.')
  m['prior_exposure']='Prior GPTOSS20 and saved checker replay; not held out. No saved candidate or diagnosis is supplied to inference.'
  name=AUDIT+'/'+rid.replace('-','_')+'.manifest.json';save(path(name),m);manifests[rid]=name
 plan=dict(requirements=REQUIREMENTS,manifests=manifests,freeze_lock=freeze,evaluation_lock=original['evaluation_lock'],evaluation_selection=original['evaluation_selection'],
  prepared_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),model='gpt-oss-120b',endpoint='https://ai-api-v2.aalto.fi/v1/responses',
  label='EXPOSED_DEVELOPMENT_SMOKE_NOT_HELD_OUT',max_calls=22,max_reserved_output_tokens=352000,max_dispatch_seconds=1200,local_safety_margin_tokens=8192,capacity_policy='Before every HTTP call: counted text + 16000 output reservation + 8192 local safety tokens <= known model/provider context ceiling. Unknown deployed framing remains explicit. Local refusal preserves candidates; no truncation.',
  all_original_and_counterpart_inputs_unchanged=True,official_delivery_policy_unchanged=True,control_files={name:sha(path(name)) for name in list(manifests.values())+[freeze]})
 save(audit/'plan.json',plan);verify();print(json.dumps(plan,indent=2))

def pair_ids(group,plan):return {rid:group+'_'+rid.replace('-','_') for rid in plan['requirements']}
def close_pair(base):
 receipt=load(base/'dispatch_closed.json')
 if receipt.get('dispatch_closed') is not True or receipt.get('outstanding_provider_processes')!=0:raise ValueError('PAIR_DISPATCH_NOT_CLOSED')
 for file,key in [('selected_outputs.json','selection_manifest_sha256'),('candidate_inventory.json','all_candidate_inventory_sha256')]:
  if sha(base/file)!=receipt[key]:raise ValueError('PAIR_CLOSURE_INTEGRITY_FAILURE')
 for name,h in receipt['all_candidate_sha256'].items():
  if sha(path(name))!=h:raise ValueError('CANDIDATE_CHANGED_AFTER_CLOSURE')
 return receipt

def credential_path():
 value=os.environ.get('NLTL_ENV_FILE')
 if not value:raise ValueError('NLTL_ENV_FILE_REQUIRED_BEFORE_RUN_CREATION')
 p=pathlib.Path(value).expanduser().resolve()
 if not p.is_file() or p.is_relative_to(ROOT):raise ValueError('EXTERNAL_CREDENTIAL_CONFIGURATION_REQUIRED')
 return p # Validate the path only; never read or print its secret contents here.

def launch(group,allow):
 if not allow:raise ValueError('EXPLICIT_MODEL_AUTHORIZATION_REQUIRED')
 plan=verify();credential_path();out=path('outputs/experiments/'+group);out.mkdir(exist_ok=False);ids=pair_ids(group,plan);started=[];errors=[]
 save(out/'plan.frozen.json',plan);save(out/'pair_ids.json',ids)
 try:
  for rid,identifier in ids.items():
   verify();started.append(identifier);save(out/'progress.json',dict(started=started,current=rid))
   with (out/(rid+'.log')).open('x') as log:
    code=subprocess.call([sys.executable,'-m','nltlv2.hosted_pilot','--project',str(ROOT),'--manifest',plan['manifests'][rid],'--run-id',identifier,'--allow-model-calls'],stdout=log,stderr=subprocess.STDOUT)
   base=path('outputs/experiments/'+identifier);receipt=close_pair(base)
   statuses=[]
   for wf in ['Single-shot','NLTL']:
    p=base/rid/wf/'run.json'
    if p.exists():statuses.append(load(p)['status'])
   fatal={'INFRASTRUCTURE_FAILURE','REQUEST_INTEGRITY_FAILURE','RESOURCE_ATTRIBUTION_UNCERTAIN'}
   if code or receipt['errors'] or fatal.intersection(statuses):
    errors.append(dict(requirement=rid,exit_code=code,statuses=statuses,errors=receipt['errors'],further_dispatch_stopped=True));break
 except BaseException as e:
  errors.append(dict(type=type(e).__name__,diagnostic=str(e),further_dispatch_stopped=True))
 finally:
  receipts={};pending=[]
  for identifier in started:
   try:
    base=path('outputs/experiments/'+identifier);close_pair(base);receipts[identifier]=sha(base/'dispatch_closed.json')
   except Exception:pending.append(identifier)
  save(out/'dispatch_closed.json',dict(dispatch_closed=not pending,outstanding_provider_processes=0 if not pending else None,pending_closure=pending,pair_receipts=receipts,started=started,not_run=[v for v in ids.values() if v not in started],errors=errors,plan_sha256=sha(out/'plan.frozen.json'),no_automatic_retry=True))
 if errors:raise SystemExit(2)
 print('Smoke dispatch closed. Run independent evaluation; accuracy does not authorize repeats.')

def closed(group):
 out=path('outputs/experiments/'+group);plan=load(out/'plan.frozen.json');receipt=load(out/'dispatch_closed.json')
 if receipt.get('dispatch_closed') is not True or receipt.get('outstanding_provider_processes')!=0:raise ValueError('ALL_DISPATCH_CLOSURE_REQUIRED')
 if sha(out/'plan.frozen.json')!=receipt['plan_sha256']:raise ValueError('SMOKE_PLAN_CHANGED')
 for identifier,h in receipt['pair_receipts'].items():
  base=path('outputs/experiments/'+identifier)
  if sha(base/'dispatch_closed.json')!=h:raise ValueError('PAIR_RECEIPT_CHANGED')
  close_pair(base)
 return out,plan,receipt

def evaluate(group):
 verify();out,plan,receipt=closed(group)
 for identifier in receipt['pair_receipts']:
  base=path('outputs/experiments/'+identifier);done=base/'evaluation/evaluation_complete.json'
  if done.exists():
   if load(done)['dispatch_closed_sha256']!=sha(base/'dispatch_closed.json'):raise ValueError('SAVED_EVALUATION_CLOSURE_CHANGED')
   continue # Reuse a complete frozen evaluation; never overwrite it.
  subprocess.run([sys.executable,str(path('evaluation/evaluate_hosted_shared_start.py')),'--project',str(ROOT),'--run-id',identifier],check=True)
 from checker_smoke_report import report
 report(ROOT,out,plan,receipt)

def monitor(group):
 out=path('outputs/experiments/'+group)
 for name in ['progress.json','dispatch_closed.json','summary.json']:
  p=out/name
  if p.exists():print(name,json.dumps(load(p),indent=2))
 for logfile in out.glob('*.log'):
  print(str(logfile));print('\n'.join(logfile.read_text().splitlines()[-3:]))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','verify','offline-test','launch','monitor','evaluate']);p.add_argument('--run-id',default='GPTOSS_CHECKER_SMOKE_20261126_01');p.add_argument('--allow-model-calls',action='store_true');a=p.parse_args();g=run_id(a.run_id)
 if a.action=='prepare':prepare()
 elif a.action=='verify':verify();print('Frozen smoke resources verified; no model calls.')
 elif a.action=='offline-test':
  import unittest
  from nltlv2.core import offline_network_guard
  suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
  with offline_network_guard():result=unittest.TextTestRunner(verbosity=1).run(suite)
  if not result.wasSuccessful():raise SystemExit(1)
 elif a.action=='launch':launch(g,a.allow_model_calls)
 elif a.action=='monitor':monitor(g)
 else:evaluate(g)
