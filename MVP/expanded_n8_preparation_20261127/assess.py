"""Offline migration readiness; no generated code or workflow scores are inspected."""
from pathlib import Path
import json,sys,hashlib,collections,copy,concurrent.futures,multiprocessing
R=Path('/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0');W=Path(__file__).resolve().parent;M=W.parent
sys.path.insert(0,str(R/'src'));sys.path.insert(0,str(R/'evaluation'))
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.schema import Schema,N
from nltlv2.admission import validate_declaration,definition_hash,validate_data_scope
from nltlv2.requests import initial_request
from nltlv2.token_budget import load_counter,preflight
from nltlv2.evidence import literal_identity
from expanded_development import representation_graph
from rdflib import Graph,RDF,URIRef
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
BASE='outputs/audits/20261127_ITERATIVE_PLAIN_FEEDBACK_DEVELOPMENT20_N5_V1';old=load(R/BASE/'plan.json');template=load(R/old['manifests']['I2-005']);index=load(M/'BENCHMARK_VOCABULARY/FINAL_LOCK_R13/requirement_term_index.json');authority=load(M/'evaluation_audit/authoritative_run.json');fixture_root=Path(authority['current_fixture_revision'])
# Strip every prior candidate, verdict, review and score BEFORE selection code receives data.
fields=['requirement_id','case_id','rdf_path','expected','source_clause','source_oracle_rationale']
rows=[{k:x[k] for k in fields} for x in load(Path(authority['run_dir'])/'retained_rows.json') if x['condition']=='NO_SEMANTIC'];assert len(rows)==2160
by=collections.defaultdict(list)
for x in rows:by[x['requirement_id']].append(x)
reviewed=load(R/old['evaluation_selection']);reviewed_by={c['case_id']:c for c in reviewed['cases']}
known={
 'IMO-001':'Unresolved design-intent representation explicitly retained in existing readiness.',
 'TRF-017':'Recorded source/contract operand gap: additional propulsion power is not mapped.',
 'I2-024':'Recorded endpoint/longitudinal-transverse operand scope remains unresolved.',
 'TRF-030':'Recorded multi-case population and coupled load/length representation requires review.',
 'TRF-130':'Previously withdrawn repair and unresolved MCR/aggregate binding; not silently restored.'}

# Reuse existing reviewed scope/population proofs only for identical bytes,
# scope definitions and the unchanged frozen ontology. New cases use the actual
# current admission guard, in isolated deterministic worker processes.
old_bindings=load(R/template['evaluation_bindings'])
prior={}
for proof in old_bindings['construction_proofs']:
 if proof.get('scope_definition_matches') and proof.get('complete_rdfs_population_proof'):
  binding=load(R/proof['binding_file']);prior[(proof['sha256'],proof['scope_definition_sha256'])]=binding

def check_case(args):
 c,root,scope,decl=args;file=fixture_root/c['rdf_path']
 if not file.is_file():return None,dict(case_id=c['case_id'],reason='FIXTURE_UNAVAILABLE')
 h=sha(file);key=(h,definition_hash(scope))
 if key in prior:
  binding=copy.deepcopy(prior[key]);return dict(**c,source_fixture=str(file),fixture_sha256=h,binding=binding,population_proof='EXISTING_IDENTICAL_INPUT_SCOPE_PROOF'),None
 with literal_identity():g=Graph().parse(file)
 nodes=sorted({str(n) for n in representation_graph(g,s.graph).subjects(RDF.type,URIRef(str(N[root])))})
 binding=dict(format_version=1,scope_id=scope['admission_id'],scope_definition_sha256=definition_hash(scope),input_sha256=h,admitted_nodes=nodes,construction_provenance=dict(kind='SYNTHETIC_CONSTRUCTION_REVIEWED',references=['Retained synthetic construction reviewed offline: existing explicit owner root, complete RDFS class population computed independently of labels; exact original fixture bytes unchanged.']))
 boundary=validate_data_scope(g,s.graph,decl['context'],binding,h)
 if not boundary['valid']:return None,dict(case_id=c['case_id'],reason='DATA_SCOPE_BINDING_INVALID',details=boundary)
 return dict(**c,source_fixture=str(file),fixture_sha256=h,binding=binding,population_proof='CURRENT_UNCHANGED_FULL_RDFS_SCOPE_GUARD'),None

cache_load=load(W.parent/'all_ready_n8_preparation_20261127/READINESS_INVENTORY.json');inventory={x['requirement_id']:x for x in cache_load['rows']}
results=[];prepared={};case_records=[];binding_proofs=[];progress=0
with offline_network_guard():
 p=GenerationProject(R);s=Schema(p);counter=load_counter(R,template['token_limits']);pool=concurrent.futures.ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('fork'))
 for rid,record in sorted(s.requirements.items()):
  blockers=[];warnings=[];inv=inventory[rid];root=inv['declared_owner_root'];base_ready=rid in old['requirements'];cs=by.get(rid,[])
  if not cs:blockers.append('NO_RETAINED_FULL_BENCHMARK_CASES')
  if not root:blockers.append('NO_DECLARED_REPRESENTATION_ROOT')
  if rid in known:blockers.append('RECORDED_MATERIAL_REPRESENTATION_BLOCKER')
  contract=index['dependencyContracts'].get(rid,{});active=set()
  for key in ['operandTerms','resultTerms','relationshipTerms','applicabilityTerms','evidenceTerms','timeTerms','comparisonTerms','directConstraintTerms']:active.update(contract.get(key,[]))
  unbound=set(inv['unresolved_ownership'])&active
  if unbound and not base_ready:blockers.append('UNBOUND_DECLARED_ACTIVE_MODEL_TERMS')
  if inv['unresolved_ownership']:warnings.append('Unbound indexed concepts retained explicitly: '+', '.join(inv['unresolved_ownership']))
  if inv['unresolved_source_context']:warnings.append('Source cross-reference questions retained for bounded reviewer resolution; no missing context is filled.')
  result=dict(requirement_id=rid,old_full_benchmark=bool(cs),previously_ready20=base_ready,root=root,unbound_active_terms=sorted(unbound),blockers=blockers,warnings=warnings,known_blocker=known.get(rid),case_count=len(cs))
  if blockers:results.append(result);continue
  ctx=s.context(rid)
  if base_ready:
   m=load(R/old['manifests'][rid]);scope_file=m['scope_files'][rid];scope=load(R/scope_file)
  else:
   catalog=s.catalog[record['source']];scope_file='data/admissions/expanded_n8_20261127_'+rid.lower().replace('-','_')+'.json'
   scope=dict(format_version=2,admission_id='SYNTHETIC_EXPANDED_RESEARCH_'+rid.replace('-','_')+'_20261127',interpretation='A',population_description='Synthetic design/engineering records supplied as the complete declared RDF-class population in each input, using only the existing representation owner root. External legal eligibility, edition applicability and authenticity of supplied upstream engineering references are research assumptions, not inferred RDF facts or independent real-vessel certification. No recorded condition, measured value, calculation, lookup or compliance claim is assumed correct. Represented source obligations, exceptions, missing values, units, datatypes, ownership paths, activation and logic remain to assess. Finite represented inventories are not a physical survey; no existence requirement is invented. Existing missing mappings and source-reference questions remain explicit and may prevent approval.',focus_set=dict(mode='COMPLETE_CLASS_POPULATION_PER_INPUT',owner_class=str(N[root])),eligibility_assertion='ASSUMED_EXTERNAL_RESEARCH_ELIGIBILITY',provenance=dict(declarant='User-authorized synthetic research experiment preparation',reference='User instruction 2026-11-27: prepare them for running, as many as possible, following disclosure of missing scopes/mappings.',basis='Research boundary follows the existing declared representation root. This is experiment authorization and source-edition pinning, not a newly certified regulatory mapping or evaluation answer.'),source_editions=[dict(document_id=catalog['document_id'],edition=catalog['edition'],file=catalog['file'],sha256=catalog['sha256'],selection_provenance='Retained catalog edition selected for the requested synthetic research comparison; no determination of legally governing edition.')],approval=dict(status='APPROVED',approved_by='User instruction authorizing expanded experiment preparation, 2026-11-27',reference='Same synthetic external-eligibility experimental interpretation as existing study; no factual real-vessel attestation.'))
  decl=validate_declaration(scope,s,rid)
  if not decl['valid']:result['blockers'].append('ADMISSION_DECLARATION_INVALID');result['admission_errors']=decl['errors'];results.append(result);continue
  ctx['admission']=decl['context'];ctx['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.'
  request=initial_request(p,ctx,{k:template['config'][k] for k in ['model','generation_max_tokens','review_max_tokens']});budget=preflight(dict(input=[dict(content=[dict(type='input_text',text=request[k])]) for k in ['system','user']],max_output_tokens=16000),template['token_limits'],counter)
  result['initial_budget']=budget
  if budget['exceeds_known_token_limit']:result['blockers'].append('INITIAL_CONTEXT_CAPACITY');results.append(result);continue
  temp=[];bad=[]
  print('Checking '+rid+' ('+str(len(cs))+' retained inputs)',flush=True)
  for ready,error in pool.map(check_case,[(c,root,scope,decl) for c in cs]):
   if error:bad.append(error)
   else:temp.append(ready)
  if bad:
   result['blockers'].append('RETAINED_INPUT_POPULATION_NOT_READY');result['input_blockers']=bad;results.append(result);continue
  prepared[rid]=dict(scope_file=scope_file,scope=scope,base_ready=base_ready,initial_budget=budget,readiness=result)
  case_records.extend(temp);result['included']=True;results.append(result);progress+=1
  if progress%10==0:print('Readiness: '+str(progress)+' requirements pass source/scope/capacity/population checks',flush=True)
 output=dict(indexed=313,old_full_requirements=len(by),old_full_cases=len(rows),included=list(prepared),included_count=len(prepared),original_cases=len(case_records),exclusion_counts=dict(collections.Counter(b for x in results for b in x['blockers'])),readiness=results,prepared=prepared,cases=case_records,reviewed20_selection=old['evaluation_selection'],selection_basis='Existing explicit active term/owner bindings, retained source, approved synthetic research boundary, all retained inputs scope-bindable, initial capacity. Never historical generated correctness.',legacy_label_policy='Retain historical labels and all original cases of each newly included requirement unchanged. Separate certified reviewed20 subset from legacy exploratory agreement. Screened labels are not promoted to regulatory truth.',model_calls=0)
 pool.shutdown()
 (W/'MIGRATION_ASSESSMENT.json').write_text(json.dumps(output,indent=2)+'\n');print(json.dumps({k:v for k,v in output.items() if k not in ['readiness','prepared','cases']},indent=2))
