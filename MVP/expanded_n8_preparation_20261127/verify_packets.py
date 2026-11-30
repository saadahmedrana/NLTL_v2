"""Offline shared-start and source-capability checks for all prepared initial packets."""
import pathlib,sys,json,hashlib
W=pathlib.Path(__file__).resolve().parent;R=W.parent.parent/'NLTLv2.0';sys.path.insert(0,str(R/'src'))
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.schema import Schema
from nltlv2.admission import load_admission
from nltlv2.requests import initial_request
from nltlv2.token_budget import load_counter,preflight
load=lambda p:json.loads(p.read_text());a='outputs/audits/20261127_EXPANDED_READY_N8_V1';plan=load(R/a/'plan.json');selection=load(R/plan['evaluation_selection']);bindings=load(R/load(R/next(iter(plan['manifests'].values())))['evaluation_bindings']);rows=[]
forbidden={'case_id','fixture','counterfactual','expected_verdicts','gold_expectation_verified','evaluation_tier','solution_profile','normalized','admitted_nodes','source_oracle'}
def check_keys(value):
 if isinstance(value,dict):
  assert not (set(value)&forbidden),set(value)&forbidden
  for x in value.values():check_keys(x)
 elif isinstance(value,list):
  for x in value:check_keys(x)
with offline_network_guard():
 p=GenerationProject(R);schemas=[Schema(p),Schema(p)]
 for rid,name in plan['manifests'].items():
  m=load(R/name);settings={k:m['config'][k] for k in ['model','generation_max_tokens','review_max_tokens']};requests=[]
  for schema in schemas:
   decl=load_admission(p,dict(m['config'],admission_file=m['scope_files'][rid]),schema,rid);assert decl['valid'];ctx=schema.context(rid);ctx['admission']=decl['context'];ctx['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.';q=initial_request(p,ctx,settings);check_keys(json.loads(q['user']));requests.append(q)
  assert requests[0]==requests[1],('INITIAL_REQUEST_NOT_SHARED_DETERMINISTIC',rid)
  q=requests[0];text=q['system']+q['user'];nodes=set()
  for c in selection['cases']:
   if c['requirement_id']==rid:
    for file in bindings['bindings'][c['case_id']].values():nodes.update(load(R/file)['admitted_nodes'])
  assert not [n for n in nodes if n not in schemas[0].canonical and n in text],('EVALUATION_ONLY_INPUT_IDENTITY_IN_GENERATION',rid)
  counter=load_counter(R,m['token_limits']);budget=preflight(dict(input=[dict(content=[dict(type='input_text',text=q[k])]) for k in ['system','user']],max_output_tokens=16000),m['token_limits'],counter);assert not budget['exceeds_known_token_limit'];assert budget['material_context_truncated'] is False
  rows.append(dict(requirement_id=rid,independent_contexts_produce_identical_initial_request=True,no_evaluation_fields_or_noncanonical_input_ids=True,request_sha256=hashlib.sha256(json.dumps(q,sort_keys=True).encode()).hexdigest(),budget=budget))
result=dict(requirements_verified=len(rows),model_calls=0,rows=rows,qualification='Actual response sharing is enforced by existing run_pair code and generic controls; no new live response was generated during preparation.')
(W/'PACKET_VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');print('Verified '+str(len(rows))+' complete initial packets: shared-start consistency, source-only inputs, context capacity; zero model calls.')
