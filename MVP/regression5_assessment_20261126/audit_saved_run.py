"""Read-only saved-artifact integrity assessment. No validation or provider calls."""
from pathlib import Path
import json,hashlib,collections
H=Path(__file__).resolve().parent;R=H.parent.parent/'NLTLv2.0';B=R/'outputs/experiments';G='GPTOSS_PIPELINE_REGRESSION5_N5_20261126_01';group=B/G
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
closure=read(group/'dispatch_closed.json');plan=read(group/'plan.frozen.json');summary=read(group/'summary.json');ids=read(group/'pair_ids.json')
assert closure['dispatch_closed'] and closure['outstanding_provider_processes']==0 and not closure['not_run'] and not closure['errors'];assert sha(group/'plan.frozen.json')==closure['plan_sha256'];assert summary['closure_sha256']==sha(group/'dispatch_closed.json')
proof=[];totals=collections.Counter()
for rid,identifier in ids.items():
 base=B/identifier;p=base/rid/'NLTL';single=base/rid/'Single-shot';run=read(p/'run.json');shared=read(p/'shared_start.json');close=read(base/'dispatch_closed.json')
 assert sha(base/'dispatch_closed.json')==closure['pair_receipts'][identifier]
 assert shared['response']==read(single/'response_001.json');assert shared['request']==read(single/'request_001.json')
 assert (p/'candidate_01.ttl').read_bytes()==(single/'candidate_01.ttl').read_bytes()
 assert run['effective_max_candidates']==5
 inv=read(base/'candidate_inventory.json');evaluated=read(base/'evaluation/all_candidate_diagnostics.json');done=read(base/'evaluation/evaluation_complete.json')
 assert done['dispatch_closed_sha256']==sha(base/'dispatch_closed.json') and done['status']=='COMPLETE' and done['model_calls']==0
 for item in inv:
  assert sha(R/item['shape'])==item['sha256']
  rows=[x for x in evaluated if x['workflow']==item['workflow'] and x['version']==item['version']]
  assert len(rows)==summary['arms']['Single-shot']['per_requirement'][rid]['original_cases']
  assert all(x['sha256']==item['sha256'] for x in rows)
 history=run['history'];requests=[];sizes=[]
 for i,h in enumerate(history,1):
  assert sha(p/f'candidate_{i:02d}.ttl')==h['sha256']
  if i>1:assert h['parent_sha256']==history[i-2]['sha256'] and (p/f'diff_{i-1:02d}_{i:02d}.patch').exists()
  assert (p/f'technical_{i:02d}.json').exists()
 for f in sorted(p.glob('request_[0-9][0-9][0-9].json')):
  request=read(f);body=json.loads(request['user']);route=request['route'];version=body['candidate_version'];c=p/f'candidate_{version:02d}.ttl'
  if route.endswith('repair'):
   assert body['previous_candidate']==c.read_text() and body['candidate_sha256']==sha(c)
   assert all(x['version']==version and x['candidate_sha256']==sha(c) for x in body['current_findings'])
   integrity=read(p/(f.stem+'_integrity.json'));assert integrity['previous_code_full'] and integrity['feedback_same_version']
   sizes.append(dict(parent=version,characters=len(request['user']),active_findings=len(body['current_findings']),evidence_entries=len(body['evidence_catalog']['entries'])))
  else:
   assert body['full_candidate']==c.read_text() and body['candidate_sha256']==sha(c)
   assert body['execution_probe']['technical_findings']==read(p/f'technical_{version:02d}.json')['findings']
  requests.append(dict(route=route,candidate=version,role=body.get('role')))
 responses=[read(f) for f in (base/'provider').glob('call_*_response.json')]
 assert all(x['status']=='completed' and x['returned_model']=='gpt-oss-120b' and not x['token_budget']['material_context_truncated'] for x in responses)
 assert all(not read(f)['exceeds_known_token_limit'] for f in (base/'provider').glob('attempt_*_token_budget.json'))
 totals['physical_calls']+=len(responses);totals['NLTL_candidates']+=len(history);totals['Single_shot_candidates']+=1;totals['repair_calls']+=run['repair_calls'];totals['evaluation_seconds']+=done['elapsed_seconds']
 proof.append(dict(requirement=rid,status=run['status'],candidates=len(history),all_candidates_saved_and_evaluated=True,shared_initial_exact=True,full_code_feedback_and_technical_logs_verified=True,parent_chain_verified=True,routes=requests,repair_packet_sizes=sizes,evaluation_seconds=done['elapsed_seconds']))
result=dict(group=G,dispatch_seconds=closure['elapsed_seconds'],totals=dict(totals),requirements=proof,analysis_model_calls=0,analysis_validation_reruns=0,summary_sha256=sha(group/'summary.json'),terminal_approver_exercised=any(x.get('role')=='final_approval' for p in proof for x in p['routes']))
(H/'verified_artifact_trace.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(totals=dict(totals),all_integrity_assertions_passed=True,terminal_approver_exercised=result['terminal_approver_exercised']),indent=2))
