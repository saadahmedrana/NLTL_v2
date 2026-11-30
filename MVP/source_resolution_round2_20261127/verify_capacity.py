"""Preflight actual request builders without model calls or historical responses."""
from pathlib import Path
from types import SimpleNamespace
import json,sys,copy,hashlib,tempfile,collections
W=Path(__file__).resolve().parent;R=W/'project';OLD=W.parent.parent/'NLTLv2.0';sys.path.insert(0,str(R/'src'))
from nltlv2.core import GenerationProject,Candidate,offline_network_guard
from nltlv2.schema import Schema
from nltlv2.admission import validate_declaration
from nltlv2.token_budget import load_counter,preflight
from nltlv2.plain_feedback import review,repair_request
load=lambda p:json.loads(p.read_text());a=load(W/'RESOLVED_READINESS_FINAL.json');plan=load(OLD/'outputs/audits/20261127_EXPANDED_READY_N8_V1/plan.json');m=load(OLD/plan['manifests']['I2-005']);p=GenerationProject(R);s=Schema(p);counter=load_counter(R,m['token_limits'])
class Captured(BaseException):pass
checks={};excluded=[]
with offline_network_guard(),tempfile.TemporaryDirectory(prefix='capacity_',dir=W/'tmp') as folder:
 for rid,prep in a['prepared'].items():
  ctx=s.context(rid);ctx['admission']=validate_declaration(prep['scope'],s,rid)['context'];ctx['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.'
  c=Candidate(2,'','');parent=Candidate(1,'','');requests={}
  r=SimpleNamespace(cfg=m['config'],p=p,execution_summaries={2:{}},analysis_availability={},latest_plain_review=None,plain_material_context=[],sequence=0,output=Path(folder))
  def dispatch(request,candidate):requests[request['route']]=request;raise Captured()
  r.dispatch=dispatch
  for role in ['correction_review','final_approval']:
   r.review_role=role
   try:review(r,c,ctx,parent,dict(status='COMPARED'),None,[])
   except Captured:pass
  r.latest_plain_review=dict(candidate_version=2,candidate_sha256=c.sha256,decision='REVISE',feedback='')
  requests['revision']=repair_request(r,ctx,c,[])
  budgets={}
  for name,q in requests.items():
   b=preflight(dict(input=[dict(content=[dict(type='input_text',text=q[k])]) for k in ['system','user']],max_output_tokens=16000),m['token_limits'],counter)
   b.update(two_complete_output_reserves=32000,planned_total_with_code_or_feedback_reserves=b['budgeted_total_with_safety_margin']+32000,reserve_basis='Actual current builders with empty candidate/feedback placeholders plus two 16000-token output reserves. Not a proof of arbitrary future code JSON expansion, retrieved evidence or unresolved-history size. Every complete actual request is independently preflighted before dispatch; no truncation.')
   budgets[name]=b
  prep['multi_route_capacity']=budgets;checks[rid]=budgets
  if any(b['planned_total_with_code_or_feedback_reserves']>b['model_context_tokens'] for b in budgets.values()):excluded.append(rid)
 for rid in excluded:
  a['included'].remove(rid);del a['prepared'][rid]
  for row in a['readiness']:
   if row['requirement_id']==rid:row.update(included=False);row['blockers'].append('MULTI_ROUTE_CAPACITY_RESERVE')
 a['cases']=[c for c in a['cases'] if c['requirement_id'] not in excluded];a.update(included_count=len(a['included']),original_cases=len(a['cases']),exclusion_counts=dict(collections.Counter(b for r in a['readiness'] for b in r['blockers'])))
 (W/'FINAL_READINESS.json').write_text(json.dumps(a,indent=2)+'\n');(W/'MULTI_ROUTE_PREFLIGHT.json').write_text(json.dumps(dict(requirements=checks,excluded=excluded,actual_builders=True,historical_responses_read=False,model_calls=0),indent=2)+'\n')
 print(json.dumps(dict(ready=a['included_count'],cases=a['original_cases'],capacity_excluded=excluded,maximum_planned_total=max(b['planned_total_with_code_or_feedback_reserves'] for rid in a['included'] for b in checks[rid].values()),model_context_tokens=131072,output_tokens=16000,model_calls=0),indent=2))
