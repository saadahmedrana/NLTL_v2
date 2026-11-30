"""Readiness of the source/schema revision. No generated candidate or score is read."""
from pathlib import Path
import sys,json,hashlib,copy,collections,concurrent.futures,multiprocessing,importlib.metadata,platform
W=Path(__file__).resolve().parent;M=W.parent;R=W/'project';OLD=M/'source_resolution_20261127/project';sys.path[:0]=[str(R/'src'),str(R/'evaluation')]
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.schema import Schema,N
from nltlv2.admission import validate_declaration,definition_hash,validate_data_scope,iri
from nltlv2.evidence import literal_identity
from nltlv2.requests import initial_request
from nltlv2.token_budget import load_counter,preflight
from expanded_development import representation_graph
from rdflib import Graph,RDF,URIRef
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=load(OLD/'outputs/audits/20261127_SOURCE_RESOLVED_N8_V1/plan.json');template=load(OLD/base['manifests']['I2-005']);changes=load(W/'MAPPING_RESOLUTION_LEDGER.json');authority=load(M/'evaluation_audit/authoritative_run.json');fixture_root=Path(authority['current_fixture_revision']);fields=['requirement_id','case_id','rdf_path','expected','source_clause','source_oracle_rationale'];rows=[{k:r[k] for k in fields} for r in load(Path(authority['run_dir'])/'retained_rows.json') if r['condition']=='NO_SEMANTIC'];by=collections.defaultdict(list)
for c in rows:by[c['requirement_id']].append(c)
index=load(M/'BENCHMARK_VOCABULARY/FINAL_LOCK_R13/requirement_term_index.json');old_population=load(M/'expanded_n8_preparation_20261127/MIGRATION_ASSESSMENT.json');population={}
assert sha(OLD/'schema/Schema_for_NLTL.ttl')==sha(R/'schema/Schema_for_NLTL.ttl')
assert sha(OLD/'src/nltlv2/admission.py')==sha(R/'src/nltlv2/admission.py')
# Only the pure selected-node computation is reused. New scope IDs, descriptions,
# source approvals and definition hashes are checked/rebound independently.
for c in old_population['cases']:
 oldscope=old_population['prepared'][c['requirement_id']]['scope'];key=(c['fixture_sha256'],oldscope['focus_set']['owner_class'],str(Path(c['source_fixture']).resolve()));population[key]=c['binding']['admitted_nodes']

# Reuse completed first-pass pure class populations under identical ontology,
# guard, RDF packages and original parse base. Never reuse scope approval or scores.
first=load(W/'RESOLVED_READINESS_PASS1.json')
assert first['population_cache']['ontology_sha256']==sha(R/'schema/Schema_for_NLTL.ttl')
assert first['population_cache']['guard_sha256']==sha(R/'src/nltlv2/admission.py')
assert first['population_cache']['packages']=={n:importlib.metadata.version(n) for n in ['rdflib','owlrl']}
for c in first['cases']:
 owner=first['prepared'][c['requirement_id']]['scope']['focus_set']['owner_class']
 population[(c['fixture_sha256'],owner,str(Path(c['source_fixture']).resolve()))]=c['binding']['admitted_nodes']
# Additional pure class membership proofs from completed first pass; current
# metadata and full actual request budgets are rechecked independently.
second=load(W/'READINESS_PASS1.json')
assert second['population_cache']['ontology_sha256']==sha(R/'schema/Schema_for_NLTL.ttl')
assert second['population_cache']['guard_sha256']==sha(R/'src/nltlv2/admission.py')
assert second['population_cache']['packages']=={n:importlib.metadata.version(n) for n in ['rdflib','owlrl']}
for c in second['cases']:
 owner=second['prepared'][c['requirement_id']]['scope']['focus_set']['owner_class']
 population[(c['fixture_sha256'],owner,str(Path(c['source_fixture']).resolve()))]=c['binding']['admitted_nodes']
original_binding=load(OLD/'schema/representation_bindings.json')['requirements']

def connected_classes(binding,root):
 # Existing RDF associations can be joined in either direction in SPARQL.
 # This adds no inverse IRI, path, existence assertion or ownership inference.
 connected={root};changed=True
 while changed:
  changed=False
  for e in binding['model_paths']:
   for a,b in [(e['fromOwner'],e['toOwner']),(e['toOwner'],e['fromOwner'])]:
    if any(s.subtype(N[a],N[x]) or s.subtype(N[x],N[a]) for x in connected) and b not in connected:
     connected.add(b);changed=True
 return connected

def check_case(args):
 c,root,scope,decl=args;file=fixture_root/c['rdf_path'];h=sha(file);key=(h,str(N[root]),str(file.resolve()))
 if key in population:
  nodes=population[key];assert nodes and len(nodes)==len(set(nodes)) and all(iri(n) for n in nodes)
  method='EXACT_DATA_ONTOLOGY_CLASS_MEMBERSHIP_REUSED_SCOPE_METADATA_REBOUND'
 else:
  with literal_identity():g=Graph().parse(file)
  nodes=sorted({str(n) for n in representation_graph(g,s.graph).subjects(RDF.type,URIRef(str(N[root])))})
  method='CURRENT_FULL_RDFS_ADMISSION_GUARD'
 binding=dict(format_version=1,scope_id=scope['admission_id'],scope_definition_sha256=definition_hash(scope),input_sha256=h,admitted_nodes=nodes,construction_provenance=dict(kind='SYNTHETIC_CONSTRUCTION_REVIEWED',references=['Retained original data unchanged. Complete RDFS class membership checked independently of expected labels; exact data/ontology/class proofs reused only where invariant, with new approved scope metadata rebound.']))
 if method=='CURRENT_FULL_RDFS_ADMISSION_GUARD':
  boundary=validate_data_scope(g,s.graph,decl['context'],binding,h)
  if not boundary['valid']:return None,dict(case_id=c['case_id'],reason='INPUT_POPULATION_UNRESOLVED',details=boundary)
 return dict(**c,source_fixture=str(file),fixture_sha256=h,binding=binding,population_proof=method),None

with offline_network_guard():
 project=GenerationProject(R);s=Schema(project);counter=load_counter(R,template['token_limits']);results=[];ready={};cases=[]
 with concurrent.futures.ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as pool:
  for rid,raw in sorted(s.requirements.items()):
   if rid not in ['IMO-052','IMO-099','TRF-040']:continue
   b=s.bindings[rid];root,paths=s.allowed_paths(rid);cs=by.get(rid,[]);blockers=[];notes=[];active=set()
   for k in ['operandTerms','resultTerms','relationshipTerms','applicabilityTerms','evidenceTerms','timeTerms','comparisonTerms','directConstraintTerms']:active.update(index['dependencyContracts'].get(rid,{}).get(k,[]))
   ctx=s.context(rid);unbound=set(ctx['unresolvedOwnership'])&active
   # Retired inactive fields stay in the global ontology, but are not active
   # representation requirements merely because an old contract indexed them.
   unbound &= set(b['terms'])
   if not cs:blockers.append('NO_RETAINED_FULL_BENCHMARK_CASES')
   if not root:blockers.append('NO_UNAMBIGUOUS_DECLARED_ROOT')
   if unbound:blockers.append('ACTIVE_VARIABLE_OWNER_UNRESOLVED')
   connected=connected_classes(b,root) if root else set()
   unreachable=sorted(p for p in active if p in b['owners'] and not any(s.subtype(N[b['owners'][p]],N[x]) or s.subtype(N[x],N[b['owners'][p]]) for x in connected))
   reverse_join=sorted(p for p in active if p in b['owners'] and str(N[p]) in paths and not paths[str(N[p])] and p not in unreachable)
   if unreachable:blockers.append('ACTIVE_OWNER_PATH_UNRESOLVED')
   # These source concerns have not been resolved by graph plumbing or a PDF
   # download. Preserve them explicitly instead of assigning missing facts.
   if rid in ['TRF-017','TRF-058','TRF-130']:blockers.append('MATERIAL_REFERENCE_OR_APPLICABILITY_NOT_RESOLVED')
   if rid in ['I2-067','IMO-031','IMO-048','IMO-087','IMO26-013','IMO-108','TRF-087']:blockers.append('SOURCE_SUBJECT_ASSOCIATION_OR_OPERANDS_NOT_REPRESENTED')
   r=dict(association_join_diagnostics=dict(declared_association_reverse_join_may_be_needed=reverse_join,not_a_guarantee_of_correct_generated_query=True),warnings=[],requirement_id=rid,old_full_benchmark=bool(cs),root=root,unbound_active_terms=sorted(unbound),unreachable_active_terms=unreachable,blockers=blockers,case_count=len(cs),source_questions=ctx['unresolvedSourceContext'],unbound_indexed_terms=ctx['unresolvedOwnership'])
   if blockers:results.append(r);continue
   role=changes['roles'].get(rid,'')
   if rid in base['requirements']:
    oldscope=load(OLD/load(OLD/base['manifests'][rid])['scope_files'][rid]);scope=copy.deepcopy(oldscope)
    if scope['focus_set']['owner_class']!=str(N[root]):r['blockers'].append('PREVIOUS_SCOPE_ROOT_CHANGED_REQUIRES_REVIEW');results.append(r);continue
   else:
    catalog=s.catalog[raw['source']]
    scope=dict(format_version=2,admission_id='RESOLVED_RESEARCH_'+rid.replace('-','_')+'_20261127',interpretation='A',population_description='Synthetic design/operating records under the explicit current source/schema representation. The admitted class population is complete per input. External legal eligibility, edition applicability and authenticity of supplied engineering references are research assumptions, not independently certified facts. No source condition, count, computed value, applicability or compliance assertion is assumed true. All represented obligations and explicit uncertainty remain to assess. Physical inventory completeness and real-vessel certification are outside this finite research population.',focus_set=dict(mode='COMPLETE_CLASS_POPULATION_PER_INPUT',owner_class=str(N[root])),eligibility_assertion='ASSUMED_EXTERNAL_RESEARCH_ELIGIBILITY',provenance=dict(declarant='User-authorized source/schema resolution and expanded research preparation',reference='User instruction 2026-11-27: use PDFs and earlier NLTL sources to resolve as many readiness gaps as possible.',basis='Explicit source-reviewed representation declarations and existing positive owner/range relationship evidence; no fallback owner, evaluation label, old model solution or generated score determines mapping.'),source_editions=[dict(document_id=catalog['document_id'],edition=catalog['edition'],file=catalog['file'],sha256=catalog['sha256'],selection_provenance='Retained indexed edition for the requested synthetic research comparison, not determination of governing law for a real vessel.')],approval=dict(status='APPROVED',approved_by='User instruction authorizing source/schema resolution and experiment preparation',reference='2026-11-27 expanded synthetic research preparation; no real-vessel attestation.'))
   if rid not in base['requirements']:scope['admission_id']+='-SOURCE-REVISION-2'
   if role:scope['population_description']+=' Representation clarification: '+role
   decl=validate_declaration(scope,s,rid)
   if not decl['valid']:r['blockers'].append('ADMISSION_INVALID');r['admission_errors']=decl['errors'];results.append(r);continue
   ctx['admission']=decl['context'];ctx['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.'
   q=initial_request(project,ctx,{k:template['config'][k] for k in ['model','generation_max_tokens','review_max_tokens']});budget=preflight(dict(input=[dict(content=[dict(type='input_text',text=q[k])]) for k in ['system','user']],max_output_tokens=16000),template['token_limits'],counter);r['initial_budget']=budget
   # Same token-based later-code allowance as the preserved 73 profile. Actual
   # complete requests, including new findings/retrieval, are checked every call.
   if budget['exceeds_known_token_limit'] or budget['budgeted_total_with_safety_margin']+32000>131072:r['blockers'].append('MODEL_CAPACITY_WITH_LATER_CODE_RESERVE');results.append(r);continue
   # Source-defined data placement check, never using expected labels/verdicts.
   temp=[];bad=[];present_unbound=set();placement_errors=[];added_owners={p:o for p,o in b['owners'].items() if p not in original_binding[rid]['owners']}
   print('Checking '+rid+' ('+str(len(cs))+' unchanged originals)',flush=True)
   for item,error in pool.map(check_case,[(c,root,scope,decl) for c in cs]):
    if error:bad.append(error);continue
    with literal_identity():g=Graph().parse(item['source_fixture'])
    expanded=None
    for p,o in added_owners.items():
     subjects={str(n) for n in g.subjects(N[p],None)}
     if not subjects:continue
     if o==root:owned=set(item['binding']['admitted_nodes'])
     else:
      if expanded is None:expanded=representation_graph(g,s.graph)
      owned={str(n) for n in expanded.subjects(RDF.type,N[o])}
     if subjects-owned:placement_errors.append(dict(case_id=item['case_id'],property=p,declared_owner=o,subjects_outside_owner=sorted(subjects-owned)))
    for pred in set(g.predicates()):
     local=str(pred).removeprefix(str(N));term=s.terms.get(str(pred),{})
     if str(pred).startswith(str(N)) and local in b['terms'] and 'Property' in term.get('kind','') and local not in b['owners']:present_unbound.add(local)
    temp.append(item)
   if present_unbound:r['blockers'].append('REPRESENTED_PROPERTY_OWNER_UNRESOLVED');r['present_unbound']=sorted(present_unbound)
   if placement_errors:r['warnings'].append('Saved input has properties on subjects outside the explicit current owner class. This is a data/representation diagnostic, not proof the source mapping is wrong and not a readiness veto: validation inputs may deliberately contain bad placement. No expected label was used.');r['placement_observations']=placement_errors
   if bad:r['blockers'].append('INPUT_POPULATION_UNRESOLVED');r['input_errors']=bad
   if r['blockers']:results.append(r);continue
   r['included']=True;ready[rid]=dict(scope_file='data/admissions/resolved2_n8_20261127_'+rid.lower().replace('-','_')+'.json',scope=scope,base_ready=rid in base['requirements'],initial_budget=budget,readiness=r);cases+=temp;results.append(r)
   if len(ready)%10==0:print('Source-resolved ready: '+str(len(ready)),flush=True)
 result=dict(indexed=313,old_full_requirements=268,old_full_cases=2160,included=list(ready),included_count=len(ready),original_cases=len(cases),readiness=results,prepared=ready,cases=cases,original73_preserved=True,model_calls=0,ontology_unchanged=True,evaluation_labels_unchanged=True,exclusion_counts=dict(collections.Counter(b for r in results for b in r['blockers'])),population_cache=dict(scope='Class membership only. New scope metadata is not cached.',ontology_sha256=sha(R/'schema/Schema_for_NLTL.ttl'),guard_sha256=sha(R/'src/nltlv2/admission.py'),packages={n:importlib.metadata.version(n) for n in ['rdflib','owlrl']},python=platform.python_version(),source_proof_sha256=sha(M/'expanded_n8_preparation_20261127/MIGRATION_ASSESSMENT.json'),first_pass_proof_sha256=sha(W/'RESOLVED_READINESS_PASS1.json')))
 (W/'READINESS_LAST3.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['readiness','prepared','cases','included']},indent=2))
