"""Unlaunched full development comparison; reuses existing smoke lifecycle.
No inference except explicit launch. All 20 requirements are previously exposed.
"""
import argparse,copy,json,sys,pathlib
import checker_smoke as lifecycle
ROOT=lifecycle.ROOT
AUDIT='outputs/audits/20261126_CHECKER_FIXES_DEVELOPMENT20_V1'
SMOKE='GPTOSS_CHECKER_SMOKE_20261126_02'
def prepare():
 smoke_plan=lifecycle.verify();group,_,receipt=lifecycle.closed(SMOKE)
 if receipt['errors']:raise ValueError('SMOKE_OPERATIONAL_ERRORS_REQUIRE_REVIEW')
 # Require actual completed inference and independent evaluation on both pairs.
 physical=0
 for identifier in receipt['pair_receipts']:
  base=ROOT/'outputs/experiments'/identifier;r=lifecycle.close_pair(base);physical+=r['physical_calls']
  complete=lifecycle.load(base/'evaluation/evaluation_complete.json')
  if complete['dispatch_closed_sha256']!=lifecycle.sha(base/'dispatch_closed.json'):raise ValueError('SMOKE_EVALUATION_BINDING_CHANGED')
  for f in (base/'provider').glob('call_*_http.json'):
   if lifecycle.load(f)['status_code']!=200:raise ValueError('SMOKE_HTTP_FAILURE')
  for f in (base/'provider').glob('attempt_*_token_budget.json'):
   if lifecycle.load(f)['exceeds_known_token_limit']:raise ValueError('SMOKE_CAPACITY_FAILURE')
  for f in (base/'provider').glob('call_*_response.json'):
   if lifecycle.load(f).get('status')!='completed':raise ValueError('SMOKE_INCOMPLETE_PROVIDER_OUTPUT')
 if physical!=6:raise ValueError('UNEXPECTED_SMOKE_CALL_ACCOUNTING')
 audit=lifecycle.path(AUDIT);audit.mkdir(exist_ok=False)
 files=dict(lifecycle.load(ROOT/smoke_plan['freeze_lock'])['files'])
 files['scripts/checker_development20.py']=lifecycle.sha(pathlib.Path(__file__))
 freeze=AUDIT+'/dispatch.freeze.json'
 lifecycle.save(ROOT/freeze,dict(snapshot_id='V0115_CHECKER_CAPACITY_DEVELOPMENT20_20261126_V1',files=files,source_same_as_smoke=True,production_prompts='UNCHANGED',model_calls=0))
 # Reuse the exact previously executed twenty IDs, scopes and evaluation subsets.
 requirements=sorted(p.name.removeprefix('20261125_20_10_GPTOSS_').removesuffix('_01').replace('_','-') for p in (ROOT/'outputs/experiments').glob('20261125_20_10_GPTOSS_*'))
 if len(requirements)!=20:raise ValueError('FROZEN_TWENTY_REQUIREMENT_SET_REQUIRED')
 manifests={}
 for rid in requirements:
  old=lifecycle.load(ROOT/('outputs/experiments/20261125_20_10_GPTOSS_'+rid.replace('-','_')+'_01/manifest.frozen.json'));m=copy.deepcopy(old)
  m.update(label='HOSTED_GPT_OSS_SHARED_START_DEVELOPMENT',patch_snapshot='V0115_CHECKER_CAPACITY_DEVELOPMENT20_20261126_V1',freeze_lock=freeze,requirements=[rid],scope_files={rid:old['scope_files'][rid]})
  m['token_limits'].update(local_safety_margin_tokens=8192,require_verified_token_count=True)
  m['comparison_label']='EXPOSED_TWENTY_REQUIREMENT_DEVELOPMENT_COMPARISON_NOT_HELD_OUT'
  m['prior_exposure']='Same twenty requirements and unchanged evaluation subsets; informed fixes. No historical candidate, diagnosis, label or solution enters model requests.'
  name=AUDIT+'/'+rid.replace('-','_')+'.manifest.json';lifecycle.save(ROOT/name,m);manifests[rid]=name
 plan=dict(requirements=requirements,manifests=manifests,freeze_lock=freeze,evaluation_lock=smoke_plan['evaluation_lock'],evaluation_selection=smoke_plan['evaluation_selection'],
  model='gpt-oss-120b',endpoint=smoke_plan['endpoint'],label='EXPOSED_TWENTY_REQUIREMENT_DEVELOPMENT_COMPARISON_NOT_HELD_OUT',
  max_calls=220,max_reserved_output_tokens=3520000,max_dispatch_seconds=12000,local_safety_margin_tokens=8192,
  per_pair_limits=dict(candidates=3,technical_repairs=1,semantic_repairs=1,primary_reviews=4,primary_reviews_per_candidate=3,response_corrections_per_review=1,retrieval_rounds=2,physical_calls=11,output_tokens_per_call=16000,dispatch_seconds=600),
  all_original_and_counterpart_inputs_unchanged=True,official_delivery_policy_unchanged=True,
  smoke_dispatch_sha256=lifecycle.sha(group/'dispatch_closed.json'),smoke_summary_sha256=lifecycle.sha(group/'summary.json'),
  smoke_interpretation='HTTP/closure/capacity operational checks passed. Regulatory accuracy poor; no requirement passed all tests. New checker mechanisms were not directly exercised live. Reviewer format failures remain bounded model-protocol outcomes, not approval.',
  control_files={name:lifecycle.sha(ROOT/name) for name in list(manifests.values())+[freeze]})
 lifecycle.save(audit/'plan.json',plan);lifecycle.AUDIT=AUDIT;lifecycle.verify();print(json.dumps(plan,indent=2))

def evaluate(identifier):
 lifecycle.evaluate(identifier)
 # Preserve the common evaluator's generic reports. Give the full comparison its
 # explicit development label in additional report artifacts, without rescoring.
 out=ROOT/'outputs/experiments'/identifier;summary=lifecycle.load(out/'summary.json')
 destination=out/'DEVELOPMENT20_SUMMARY.json'
 if destination.exists():raise ValueError('DEVELOPMENT_REPORT_EXISTS_NO_OVERWRITE')
 summary['label']='EXPOSED_TWENTY_REQUIREMENT_DEVELOPMENT_COMPARISON_NOT_HELD_OUT'
 lifecycle.save(destination,summary)
 (out/'DEVELOPMENT20_REPORT.txt').write_text((out/'REPORT.txt').read_text().replace('GPT-OSS CHECKER SMOKE — DEVELOPMENT, NOT HELD OUT','GPT-OSS TWENTY-REQUIREMENT DEVELOPMENT COMPARISON — NOT HELD OUT',1))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','verify','launch','monitor','evaluate']);p.add_argument('--run-id',default='GPTOSS_CHECKER_DEVELOPMENT20_20261126_01');p.add_argument('--allow-model-calls',action='store_true');a=p.parse_args();identifier=lifecycle.run_id(a.run_id)
 if a.action=='prepare':prepare()
 else:
  lifecycle.AUDIT=AUDIT
  if a.action=='verify':lifecycle.verify();print('Full development comparison frozen; no model calls.')
  elif a.action=='launch':lifecycle.launch(identifier,a.allow_model_calls)
  elif a.action=='monitor':lifecycle.monitor(identifier)
  else:evaluate(identifier)
