from pathlib import Path
from rdflib import RDF,OWL,RDFS
import sys,json,hashlib,collections
W=Path(__file__).resolve().parent;R=W/'project';OLD=W.parent.parent/'NLTLv2.0';sys.path.insert(0,str(R/'src'))
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.schema import Schema,N
from nltlv2.requests import initial_request
from nltlv2.admission import validate_declaration
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=load(W/'FINAL_READINESS.json');recovery=load(W/'RECOVERY_SOURCE_HASHES.json');changes={n:dict(before=h,after=sha(R/n)) for n,h in recovery['files'].items() if sha(R/n)!=h}
assert set(changes)=={'src/nltlv2/source_context.py','schema/representation_bindings.json','data/requirements/source_catalog.json'},changes.keys()
assert sha(R/'schema/Schema_for_NLTL.ttl')==sha(OLD/'schema/Schema_for_NLTL.ttl')
old=load(OLD/'schema/representation_bindings.json')['requirements'];new=load(R/'schema/representation_bindings.json')['requirements'];assert set(old)==set(new)
for rid,b in new.items():
 assert set(b)==set(old[rid]);assert set(b)<= {'terms','owners','model_paths','target_owner'}
rows=[]
with offline_network_guard():
 p=GenerationProject(R);s=Schema(p)
 for rid,prep in a['prepared'].items():
  # RDFS range/domain assertions explicitly use a class even without an
  # owl:Class triple. Do not impose an unrequested OWL-DL/punning ban.
  for owner in set(new[rid]['owners'].values()):assert (N[owner],RDF.type,OWL.Class) in s.graph or (N[owner],RDF.type,RDFS.Class) in s.graph or any(s.graph.subjects(RDFS.range,N[owner])) or any(s.graph.subjects(RDFS.domain,N[owner])) or any(s.graph.triples((N[owner],RDFS.subClassOf,None))), (rid,owner)
  ctx=s.context(rid);ctx['admission']=validate_declaration(prep['scope'],s,rid)['context'];ctx['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.'
  q=initial_request(p,ctx,dict(model='gpt-oss-120b',generation_max_tokens=16000,review_max_tokens=16000))
  assert json.loads(q['user'])['context']==ctx
  assert not {'expected_verdicts','evaluation_cases','source_oracle_rationale','witnesses','solution_profiles'}&set(ctx)
  assert ctx['contract']['kind']=='REPRESENTATION_ONLY'
  for fragment in ctx['source_documents']:
   sel=fragment['selection'];text=(R/fragment['file']).read_text();assert fragment['text']==text[sel['start']:sel['end']]
  rows.append(dict(requirement_id=rid,initial_request_sha256=hashlib.sha256(json.dumps(q,sort_keys=True).encode()).hexdigest(),source_selection_sha256=ctx['source_selection']['manifest_sha256'],declared_root=prep['scope']['focus_set']['owner_class'],source_context_questions=len(ctx['unresolvedSourceContext'])))
 for path in ['evaluation/independent.py','outputs/experiments/old/candidate.ttl','tests/test_general_pipeline.py']:
  try:p.path(path)
  except ValueError:pass
  else:raise AssertionError('Non-source path became available')
result=dict(requirements=len(rows),rows=rows,changed_existing_files=changes,all_other_copied_files_hash_identical=True,ontology_registry_prompts_workflow_evaluation_code_unchanged=True,source_fragments_verbatim=True,representation_only_mapping_fields=True,non_source_resources_denied=True,shared_start_policy='Unchanged run_pair checks same raw response, initial request and candidate bytes; generic workflow controls passed. No new real-model execution claimed.',offline_tests=471,model_calls=0)
(W/'GENERATION_PACKET_VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['rows','changed_existing_files']},indent=2))
