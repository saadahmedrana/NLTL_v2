"""Frozen n<=8 launch profile over all currently ready requirements.
Uses existing v0.13.0 lifecycle; no model call except explicit launch.
"""
import argparse,copy,hashlib,json,pathlib,re,sys
ROOT=pathlib.Path('/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0')
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
import iterative_smoke as lifecycle
BASE='outputs/audits/20261127_ITERATIVE_PLAIN_FEEDBACK_DEVELOPMENT20_N5_V1'
AUDIT='outputs/audits/20261127_ALL_READY_PLAIN_FEEDBACK_N8_V1'
lifecycle.AUDIT=AUDIT
load=lifecycle.load;save=lifecycle.save;sha=lifecycle.sha
original_verify=lifecycle.verify
original_announce=lifecycle.announce

def verify():
 plan=original_verify()
 if sha(pathlib.Path(__file__))!=plan['launcher_sha256']:raise ValueError('FROZEN_LAUNCHER_CHANGED')
 if len(plan['requirements'])!=20 or len(set(plan['requirements']))!=20:raise ValueError('FROZEN_REQUIREMENT_SET_CHANGED')
 for name in plan['manifests'].values():
  m=load(ROOT/name)
  if m['config']['maximum_candidate_attempts']!=8 or m['config']['pipeline_version']!='0.13.0':raise ValueError('FROZEN_N8_PROFILE_CHANGED')
 return plan
lifecycle.verify=verify

def announce(out,text):
 m=re.search(r'completed (\d+)/(\d+)',text)
 if m:
  done,total=map(int,m.groups());width=20;filled=width*done//total
  text='['+'#'*filled+'-'*(width-filled)+'] '+text
 original_announce(out,text)
lifecycle.announce=announce

def prepare():
 dest=ROOT/AUDIT
 if dest.exists():raise ValueError('PREPARATION_EXISTS_NO_OVERWRITE')
 plan=load(ROOT/BASE/'plan.json')
 from nltlv2.hosted_pilot import verify as frozen
 frozen(ROOT,load(ROOT/plan['freeze_lock']))
 for name,h in plan['control_files'].items():
  if sha(ROOT/name)!=h:raise ValueError('BASE_PREPARATION_CHANGED '+name)
 for name,h in load(ROOT/plan['evaluation_lock'])['files'].items():
  if sha(ROOT/name)!=h:raise ValueError('EVALUATION_RESOURCES_CHANGED '+name)
 inventory=load(pathlib.Path(__file__).with_name('READINESS_INVENTORY.json'))
 if inventory['included']!=plan['requirements']:raise ValueError('READINESS_REQUIREMENT_SET_CHANGED')
 if any(x['blockers'] for x in inventory['rows'] if x['included']):raise ValueError('READINESS_BLOCKER')
 capacity=load(ROOT/BASE/'capacity_preflight.json')
 if any(x['exceeds_known_token_limit'] or x['material_context_truncated'] for x in capacity.values()):raise ValueError('INITIAL_CAPACITY_NOT_READY')
 manifests={};new={}
 for rid,name in plan['manifests'].items():
  m=load(ROOT/name);m['config']['maximum_candidate_attempts']=8
  m['freeze_lock']=AUDIT+'/dispatch.freeze.json';m['label']='HOSTED_GPT_OSS_SHARED_START_DEVELOPMENT'
  m['comparison_label']='ALL_CURRENTLY_READY_N8_EXPOSED_DEVELOPMENT_NOT_HELD_OUT'
  m['label_note']='Maximum eight code candidates including the exact shared initial; early reviewer acceptance allowed; final approver only at cap. All currently ready requirements; existing evaluation coverage limits retained.'
  m['selection_reason']='Included by pre-existing source/schema, approved caller scope and unchanged integrated evaluation readiness, not generated accuracy.'
  manifests[rid]=AUDIT+'/'+rid.replace('-','_')+'.manifest.json';new[rid]=m
 plan=copy.deepcopy(plan);plan.update(manifests=manifests,freeze_lock=AUDIT+'/dispatch.freeze.json',configured_max_candidates=8,max_candidates=8,label='ALL_CURRENTLY_READY_N8_EXPOSED_DEVELOPMENT_NOT_HELD_OUT',packet_policy='revision_context_v1',shared_initial_response=True,launcher_sha256=sha(pathlib.Path(__file__)),readiness_inventory=AUDIT+'/READINESS_INVENTORY.json',prepared_from=BASE,expansion_basis='All 20 currently approved, integrated evaluation-ready requirements of 313 indexed; 293 exclusions recorded. No new regulatory mapping or approval invented.',next_stage='Inspect every saved candidate, feedback and unchanged independent results; no automatic retry, tuning or expansion.')
 plan['per_requirement_limits'].update(code_candidates=8,code_revisions=7,primary_reviews=7,final_approval=1,physical_calls=36)
 plan['budget_derivation']='n=8 requires at most 8 code calls + 7 ordinary reviews*2 + 1 terminal approval*2 = 24 physical calls including one correction per response. Shared initial is generated once. Existing 36-call, 7080-second transport envelope retained unchanged; 16000 output per request. Max theoretical lifecycle calls across 20 = 480; transport reserve = 720. Early approval/failure stops sooner. No unbounded retry.'
 dest.mkdir()
 save(dest/'dispatch.freeze.json',load(ROOT/BASE/'dispatch.freeze.json'))
 save(dest/'READINESS_INVENTORY.json',inventory);save(dest/'capacity_preflight.json',capacity)
 (dest/'launcher.frozen.py').write_bytes(pathlib.Path(__file__).read_bytes())
 for rid,name in manifests.items():save(ROOT/name,new[rid])
 plan['control_files']={name:sha(ROOT/name) for name in list(manifests.values())+[plan['freeze_lock'],AUDIT+'/READINESS_INVENTORY.json',AUDIT+'/capacity_preflight.json',AUDIT+'/launcher.frozen.py']}
 save(dest/'plan.json',plan);verify();print('Prepared 20/313 currently ready requirements, n<=8, v0.13.0; zero model calls.',flush=True)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','verify','offline-test','launch','evaluate']);p.add_argument('--run-id');p.add_argument('--allow-model-calls',action='store_true');p.add_argument('--max-candidates',type=int,default=8);a=p.parse_args()
 if a.action=='prepare':prepare()
 elif a.action=='verify':verify();print('All-ready n=8 freeze verified; no model calls.',flush=True)
 elif a.action=='offline-test':lifecycle.offline_test()
 else:
  if not a.run_id:raise ValueError('EXPLICIT_NEW_RUN_ID_REQUIRED')
  group=lifecycle.lifecycle.run_id(a.run_id)
  if a.action=='launch':
   if a.max_candidates!=8:raise ValueError('THIS_FROZEN_EXPERIMENT_REQUIRES_N8')
   lifecycle.launch(group,a.allow_model_calls,8)
  else:lifecycle.evaluate(group)
if __name__=='__main__':main()
