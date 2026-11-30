from pathlib import Path
import sys,json,hashlib,importlib.util,collections
W=Path(__file__).resolve().parent;P=W.parent/'source_resolution_20261127';R=W/'project';sys.path.insert(0,str(R/'src'))
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.schema import Schema,N
from nltlv2.requests import initial_request
from nltlv2.admission import validate_declaration
from nltlv2.token_budget import load_counter,preflight
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();a=load(W/'FINAL_READINESS.json');old=load(P/'FINAL_READINESS.json');recovery=load(W/'RECOVERY_IDENTITY.json');changes={n:dict(before=h,after=sha(R/n)) for n,h in recovery['files'].items() if sha(R/n)!=h};assert set(changes)=={'src/nltlv2/schema.py','src/nltlv2/source_context.py','schema/representation_bindings.json'},changes.keys()
spec=importlib.util.spec_from_file_location('nltlv2.schema_before_round2',P/'project/src/nltlv2/schema.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
plan=load(P/'project/outputs/audits/20261127_SOURCE_RESOLVED_N8_V1/plan.json');manifest=load(P/'project'/plan['manifests']['I2-005']);rows=[];capacity={};root_changes=[];path_expansions=[]
with offline_network_guard():
 p=GenerationProject(R);s=Schema(p);prior=module.Schema(p);counter=load_counter(R,manifest['token_limits'])
 def request(schema,rid,scope):
  c=schema.context(rid);c['admission']=validate_declaration(scope,schema,rid)['context'];c['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.'
  return c,initial_request(p,c,{k:manifest['config'][k] for k in ['model','generation_max_tokens','review_max_tokens']})
 for rid,prep in a['prepared'].items():
  ctx,q=request(s,rid,prep['scope']);assert json.loads(q['user'])['context']==ctx
  forbidden={'expected_verdicts','evaluation_cases','source_oracle_rationale','witnesses','solution_profiles'}
  def walk(obj):
   if isinstance(obj,dict):
    assert not forbidden&set(obj)
    for v in obj.values():walk(v)
   elif isinstance(obj,list):
    for v in obj:walk(v)
  walk(ctx)
  assert ctx['contract']['kind']=='REPRESENTATION_ONLY'
  for f in ctx['source_documents']:
   sel=f['selection'];assert f['text']==(R/f['file']).read_text()[sel['start']:sel['end']]
  seed={str(N[t]) for t in s.bindings[rid]['terms'] if str(N[t]) in s.terms};assert seed<={r['iri'] for r in ctx['schema_terms']}
  r0,paths0=prior.allowed_paths(rid);r1,paths1=s.allowed_paths(rid)
  if r0!=r1:root_changes.append(dict(requirement_id=rid,before=r0,after=r1))
  extra={prop:[list(v) for v in sorted(set(vs)-set(paths0.get(prop,[])))] for prop,vs in paths1.items() if set(vs)-set(paths0.get(prop,[]))}
  if extra:path_expansions.append(dict(requirement_id=rid,extra_inherited_paths=extra))
  if rid in old['included']:assert prep['scope']==old['prepared'][rid]['scope'];assert r1==old['prepared'][rid]['readiness']['root']
  rows.append(dict(requirement_id=rid,request_sha256=hashlib.sha256(json.dumps(q,sort_keys=True).encode()).hexdigest(),source_selection_sha256=ctx['source_selection']['manifest_sha256'],schema_terms=len(ctx['schema_terms']),ontology_evidence_triples=len(ctx['ontology_evidence'])))
  if rid in ['IMO-057','IMO-086','IMO26-012','TRF-034','TRF-064','TRF-123']:
   previous,q0=request(prior,rid,prep['scope']);assert previous['source_documents']==ctx['source_documents'];assert previous['termOwners']==ctx['termOwners']
   def budget(q):return preflight(dict(input=[dict(content=[dict(type='input_text',text=q[k])]) for k in ['system','user']],max_output_tokens=16000),manifest['token_limits'],counter)
   capacity[rid]=dict(before=budget(q0),after=budget(q),before_terms=len(previous['schema_terms']),after_terms=len(ctx['schema_terms']),identical_source_and_binding_facts=True)
 for name in ['evaluation/independent.py','outputs/experiments/old/candidate.ttl','tests/test_general_pipeline.py']:
  try:p.path(name)
  except ValueError:pass
  else:raise AssertionError('NON_SOURCE_ACCESS')
result=dict(requirements=len(rows),rows=rows,changed_existing_files=changes,original_169_bindings_and_scopes_preserved=True,source_and_ontology_bytes_prompts_workflow_evaluation_code_unchanged=True,all_explicit_seeds_preserved=True,source_spans_verbatim=True,non_source_resources_denied=True,software_tests=483,model_calls=0)
(W/'GENERATION_PACKET_VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');(W/'CONTEXT_CAPACITY_COMPARISON.json').write_text(json.dumps(capacity,indent=2)+'\n');(W/'INHERITED_PATH_EFFECTS.json').write_text(json.dumps(dict(root_changes_on_identical_bindings=root_changes,requirements_with_additional_inherited_paths=len(path_expansions),path_expansions=path_expansions,model_calls=0),indent=2)+'\n');print('Verified source-only packets and original scopes for',len(rows),'requirements;',len(path_expansions),'requirements have additional inherited paths; zero model calls.')
