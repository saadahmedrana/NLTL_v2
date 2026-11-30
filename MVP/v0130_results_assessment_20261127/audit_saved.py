from pathlib import Path
import json, hashlib, collections
root=Path('/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0'); base=root/'outputs/experiments'; group=base/'GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01'
load=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]; calls=[]; rows=[]
for rid in ['I2-066','I2-019','I2-005','I2-048','TRF-010']:
 pair=base/(group.name+'_'+rid.replace('-','_')); n=pair/rid/'NLTL'; s=pair/rid/'Single-shot'; shared=load(n/'shared_start.json'); c=load(n/'context.json'); context={k:v for k,v in c.items() if k!='examples'}
 checks += [(rid,'shared_candidate_bytes',(n/'candidate_01.ttl').read_bytes()==(s/'candidate_01.ttl').read_bytes()),(rid,'shared_raw_response',shared['response']==load(s/'response_001.json')),(rid,'shared_request',shared['request']==load(s/'request_001.json'))]
 candidates=sorted(n.glob('candidate_*.ttl')); reviews=[]; revisions=0
 for f in candidates:
  v=int(f.stem.split('_')[1]); meta=load(f.with_suffix('.json'));checks.append((rid,f.name+'_hash',sha(f)==meta['sha256']))
  if v>1: checks.append((rid,f.name+'_parent',meta['parent_sha256']==sha(n/f'candidate_{v-1:02d}.ttl')))
  checks.append((rid,f.name+'_saved_check',load(n/f'technical_{v:02d}.json')['candidate_sha256']==sha(f)))
 for f in sorted(n.glob('request_*.json')):
  if f.stem.endswith(('_sizes','_integrity')):continue
  q=load(f); route=q['route'];u=json.loads(q['user']);seq=int(f.stem.split('_')[1]);resp=load(n/f'response_{seq:03d}.json');physical=resp['physical_call'];httpq=load(pair/f'provider/call_{physical:03d}_request.json')
  textparts=[part['text'] for item in httpq['payload']['input'] for part in item.get('content',[]) if part.get('type')=='input_text'];checks.append((rid,f.name+'_actual_provider_payload',q['user'] in textparts and q['system'] in textparts))
  if route=='review':
   v=u['candidate_version'];checks += [(rid,f.name+'_full_code',u['full_candidate']==(n/f'candidate_{v:02d}.ttl').read_text()),(rid,f.name+'_diagnostics',u['technical_diagnostics']==[{k:f[k] for k in ['category','message','location','diagnostic','expected','confirmed','assessment','blocking']} for f in load(n/f'technical_{v:02d}.json')['findings']]),(rid,f.name+'_context',u['context']==c)]
  if route=='targeted_repair':
   revisions+=1;v=u['candidate_version']; valid=[load(x)['review']['feedback'] for x in n.glob('review_validated_*.json') if int(x.stem.split('_')[-1])<seq];checks += [(rid,f.name+'_latest_code',u['previous_candidate']==(n/f'candidate_{v:02d}.ttl').read_text()),(rid,f.name+'_exact_feedback',u['reviewer_feedback'] in valid),(rid,f.name+'_diagnostics',u['technical_diagnostics']==[{k:f[k] for k in ['category','message','location','diagnostic','expected','confirmed','assessment','blocking']} for f in load(n/f'technical_{v:02d}.json')['findings']]),(rid,f.name+'_context',u['context']==context),(rid,f.name+'_concerns_present','unresolved_material_context' in u)]
 for f in pair.glob('provider/call_*_response.json'):
  x=load(f);q=load(f.with_name(f.name.replace('_response','_request')));t=x['token_budget'];usage=x['usage'];calls.append(dict(requirement=rid,call=x['physical_call'],route=q['route'],status=x['status'],model=x['returned_model'],identity=x['identity_status'],finish=x['finish_reason'],seconds=x['elapsed_seconds'],input=usage['input_tokens'],output=usage['output_tokens'],total=usage['total_tokens'],reasoning=usage.get('output_tokens_details',{}).get('reasoning_tokens',0),cached=usage.get('input_tokens_details',{}).get('cached_tokens',0),budget=t['budgeted_total_with_safety_margin'],framing_delta=t.get('actual_input_minus_content_tokens'),truncated=t['material_context_truncated']))
 e=load(pair/'evaluation/evaluation_complete.json');checks +=[(rid,'offline_evaluation_zero_calls',e['model_calls']==0),(rid,'evaluation_bound_to_closed_dispatch',e['dispatch_closed_sha256']==sha(pair/'dispatch_closed.json'))]
 rows.append(dict(requirement=rid,candidates=len(candidates),revisions=revisions,evaluation_seconds=e['elapsed_seconds']))
result=dict(group=str(group),checks=checks,failed_checks=[x for x in checks if not x[2]],requirements=rows,calls=calls,totals={k:sum(x[k] for x in calls) for k in ['input','output','total','reasoning','cached','seconds']},routes=dict(collections.Counter(x['route'] for x in calls)),max_request_budget=max(x['budget'] for x in calls),framing_delta_range=[min(x['framing_delta'] for x in calls),max(x['framing_delta'] for x in calls)])
Path(__file__).with_name('SAVED_PACKET_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['checks','calls']},indent=2));print('checks',len(checks))
