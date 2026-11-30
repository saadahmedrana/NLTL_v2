"""Read-only audit of saved model experiments; never generates or validates shapes."""
import pathlib,json,hashlib
H=pathlib.Path(__file__).resolve().parent
ROOT=H.parent.parent/'NLTLv2.0'
OUT=ROOT/'outputs/experiments'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(name):
 group=OUT/name;pair=OUT/(name+'_I2_041');base=pair/'I2-041';p=base/'NLTL';single=base/'Single-shot'
 run=load(p/'run.json');shared=load(p/'shared_start.json');initial=load(single/'response_001.json')
 assert (p/'candidate_01.ttl').read_bytes()==(single/'candidate_01.ttl').read_bytes()
 assert shared['response']==initial
 rows=[]
 for req in sorted(p.glob('request_[0-9][0-9][0-9].json')):
  r=load(req);b=json.loads(r['user']);original=b.get('original_request',b);route=r['route'];n=int(req.stem.split('_')[1]);response=p/f'response_{n:03d}.json'
  if route.endswith('repair'):
   version=b['candidate_version'];assert b['previous_candidate']==(p/f'candidate_{version:02d}.ttl').read_text()
   assert b['candidate_sha256']==sha(p/f'candidate_{version:02d}.ttl')
   assert all(f['version']==version and f['candidate_sha256']==b['candidate_sha256'] for f in b['current_findings'])
   assert load(p/f'request_{n:03d}_integrity.json')['previous_code_full']
   role='generator_revision'
  else:
   version=original['candidate_version'];assert original['full_candidate']==(p/f'candidate_{version:02d}.ttl').read_text()
   assert original['candidate_sha256']==sha(p/f'candidate_{version:02d}.ttl')
   technical=load(p/f'technical_{version:02d}.json')
   assert original['analysis_availability']==technical['analysis_availability']
   assert original['execution_probe']['technical_findings']==technical['findings']
   role=original['role']
  rows.append(dict(request=str(req),sha256=sha(req),route=route,role=role,candidate=version,response_saved=response.exists()))
 history=run['history']
 for i,h in enumerate(history):
  assert h['sha256']==sha(p/f'candidate_{i+1:02d}.ttl')
  if i:assert h['parent_sha256']==history[i-1]['sha256']
 responses=[load(x) for x in (pair/'provider').glob('call_*_response.json')]
 assert all(x['returned_model']=='gpt-oss-120b' and x['status']=='completed' and not x['token_budget']['material_context_truncated'] for x in responses)
 final=[x for x in rows if x['role']=='final_approval'];assert all(x['candidate']==run['effective_max_candidates'] for x in final)
 assert all(x['candidate']<run['effective_max_candidates'] for x in rows if x['role']=='correction_review')
 if final:assert not any(x['role']=='generator_revision' for x in rows[rows.index(final[0])+1:])
 return dict(run=name,closed=load(group/'dispatch_closed.json')['dispatch_closed'],status=run['status'],final_approval=load(p/'final_approval.json')['status'] if (p/'final_approval.json').exists() else None,final_reason=load(p/'final_approval.json').get('reason') if (p/'final_approval.json').exists() else None,max_candidates=run['effective_max_candidates'],actual_candidates=len(history),total_physical_calls=len(responses),elapsed_seconds=load(group/'dispatch_closed.json')['elapsed_seconds'],single_shot_exact_shared_candidate_and_response=True,source_request_packets_verified=True,full_previous_code_and_current_feedback_verified=True,technical_logs_exactly_delivered=True,parent_hash_chain_verified=True,no_revision_after_final=True,no_material_truncation=True,provider_input_accounting_delta=sorted(set(x['token_budget']['actual_input_minus_content_tokens'] for x in responses)),requests=rows,trajectory=[dict(version=h['version'],sha256=h['sha256'],technical_qualifies=h['technical']['qualifies'],findings=[dict(category=f['category'],diagnostic=f['diagnostic']) for f in h['technical']['findings']]) for h in history],benchmark_evaluation_performed=False)
results=[audit(n) for n in ['GPTOSS_OPERATIONAL_I2041_N3_20261126_02','GPTOSS_OPERATIONAL_I2041_N2_20261126_03']]
(H/'operational_artifact_proof.json').write_text(json.dumps(results,indent=2)+'\n')
for r in results:print(r['run'],r['actual_candidates'],'candidates',r['total_physical_calls'],'calls',r['final_approval'],'packet-integrity assertions passed')
