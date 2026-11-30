"""Build a reviewable expansion bundle; existing production files stay untouched."""
from pathlib import Path
import json,sys,copy,hashlib,collections,shutil,datetime,concurrent.futures,multiprocessing
W=Path(__file__).resolve().parent;M=W.parent;OLD=M/'source_resolution_20261127/project';R=W/'project';STAGE=W/'stage';A='outputs/audits/20261127_SOURCE_RESOLVED2_N8_V1';BASE='outputs/audits/20261127_SOURCE_RESOLVED_N8_V1'
sys.path.insert(0,str(R/'src'));sys.path.insert(0,str(R/'evaluation'))
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.schema import Schema,N
from nltlv2.admission import validate_declaration,definition_hash,validate_data_scope
from nltlv2.evidence import literal_identity
from expanded_development import representation_graph
from rdflib import Graph,RDF,URIRef
from rdflib.compare import isomorphic
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2)+'\n')
assessment=load(W/'FINAL_READINESS.json');assert assessment['included_count']>20
retired={x['requirement_id']:x['retired_from_active_context'] for x in load(W/'CONTROLLED_REPRESENTATION_RECOVERY.json')}
retired['I2-026']=['iceStrengthenedArea','rotationalRestraint','supportFixity']
def legacy_predicates(file,rid):
 if rid not in retired:return []
 with literal_identity():g=Graph().parse(file)
 return [prop for prop in retired[rid] if any(g.triples((None,N[prop],None)))]
if STAGE.exists():raise ValueError('STAGE_EXISTS_NO_OVERWRITE')
original=load(OLD/BASE/'plan.json');oldselection=load(OLD/original['evaluation_selection']);oldcases={c['case_id']:c for c in oldselection['cases'] if c.get('evaluation_tier')=='EXISTING_REVIEWED20_SUBSET'};template=load(OLD/original['manifests']['I2-005']);authority=load(M/'evaluation_audit/authoritative_run.json')
# Reuse frozen source-reviewed population proofs only at the exact hash/definition.
oldbindings=load(OLD/template['evaluation_bindings']);prior={};population={}
assert sha(R/'schema/Schema_for_NLTL.ttl')==sha(OLD/'schema/Schema_for_NLTL.ttl')
assert sha(R/'src/nltlv2/admission.py')==sha(OLD/'src/nltlv2/admission.py')
assert sha(R/'requirements-lock.txt')==sha(OLD/'requirements-lock.txt')
import importlib.metadata
assert assessment['population_cache']['packages']=={n:importlib.metadata.version(n) for n in ['rdflib','owlrl']}
for p in oldbindings['construction_proofs']:
 if p.get('complete_rdfs_population_proof') and p.get('scope_definition_matches'):
  binding=load(OLD/p['binding_file']);prior[(p['sha256'],p['scope_definition_sha256'],str(Path(p['original_file']).resolve()))]=binding
  owner=load(OLD/load(OLD/original['manifests'][p['requirement_id']])['scope_files'][p['requirement_id']])['focus_set']['owner_class']
  population[(p['sha256'],owner,str(Path(p['original_file']).resolve()))]=binding['admitted_nodes']
  copied=OLD/p['file']
  assert sha(copied)==p['sha256']
  with literal_identity():original_graph=Graph().parse(p['original_file']);copied_graph=Graph().parse(copied)
  assert isomorphic(original_graph,copied_graph),'PREVIOUS_PARSE_BASE_CHANGED'
  population[(p['sha256'],owner,str(copied.resolve()))]=binding['admitted_nodes']
# Reuse exact completed input-population proofs; the only subsequent
# executable change is source-citation recognition, which cannot affect RDFS.
# Source/ontology bytes, target classes, scope definitions, guard and packages
# remain identical. No candidate behavior or expected labels are cached here.
prior_stage=W/'stage_before_reference_fix'
for entry in load(prior_stage/A/'evaluation_bindings_manifest.json')['construction_proofs']:
 binding=load(prior_stage/entry['binding_file'])
 assert entry['complete_rdfs_population_proof'] and entry['scope_definition_matches']
 assert sha(Path(entry['original_file']))==entry['sha256']==binding['input_sha256']
 prior[(entry['sha256'],entry['scope_definition_sha256'],str(Path(entry['original_file']).resolve()))]=binding
# Projection excludes saved model outputs, decisions and validation scores.
raw=load(Path(authority['current_case_records']));record_fields=['independent_repaired_valid','repaired_fixture','state','blockers'];records={cid:{k:r.get(k) for k in record_fields} for cid,r in raw.items()};del raw
screens=load(M/'evaluation_audit/reduced_benchmark_assessments/20261111T091619777906Z/screened_cases.json');screens={x['case_id']:{k:x.get(k) for k in ['review_status','repair','source_scope_issues','source_evidence_blocker']} for x in screens}
latest_case_review={x['case_id']:x for x in load(R/'evaluation/selections/case_inventory.json')};review_status={cid:x['review_status'] for cid,x in latest_case_review.items()}
project=GenerationProject(R);schema=Schema(project)

def check_counter(task):
 rid,cid,file,scope=task;file=Path(file);decl=validate_declaration(scope,schema,rid);h=sha(file);key=(h,definition_hash(scope),str(file.resolve()))
 if key in prior:return cid,copy.deepcopy(prior[key]),None
 owner=URIRef(scope['focus_set']['owner_class']);population_key=(h,str(owner),str(file.resolve()))
 if population_key in population:nodes=population[population_key];reused=True
 else:
  with literal_identity():g=Graph().parse(file)
  nodes=sorted({str(n) for n in representation_graph(g,schema.graph).subjects(RDF.type,owner)});reused=False
 binding=dict(format_version=1,scope_id=scope['admission_id'],scope_definition_sha256=definition_hash(scope),input_sha256=h,admitted_nodes=nodes,construction_provenance=dict(kind='SYNTHETIC_CONSTRUCTION_REVIEWED',references=['Existing saved counterpart bytes and explicit existing owner root; complete RDFS population checked with unchanged admission guard, independently of expected labels or workflow performance.']))
 check=dict(valid=True) if reused else validate_data_scope(g,schema.graph,decl['context'],binding,h)
 return cid,binding,None if check['valid'] else check

def copy_fixture(src,dest):
 dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest);assert sha(Path(src))==sha(dest)
 with literal_identity():before=Graph().parse(src);after=Graph().parse(dest)
 if not isomorphic(before,after):raise ValueError('RELATIVE_IRI_BASE_CHANGE '+str(src))

with offline_network_guard():
 cases=[];bindings={};proofs=[];limits={};tasks=[];counterpaths={};notes=[];counter_source={}
 for x in assessment['cases']:
  rid=x['requirement_id'];cid=x['case_id'];prep=assessment['prepared'][rid];scope=prep['scope'];dst='evaluation/fixtures/source_resolved2_n8_20261127/'+rid+'/'+cid+'.ttl';copy_fixture(x['source_fixture'],STAGE/dst)
  bf=A+'/evaluation_bindings/'+rid+'/'+cid+'.fixture.json';save(STAGE/bf,x['binding']);bindings[cid]={'fixture':bf};proofs.append(dict(requirement_id=rid,file=dst,sha256=x['fixture_sha256'],original_file=x['source_fixture'],original_sha256=x['fixture_sha256'],binding_file=bf,scope_definition_sha256=definition_hash(scope),scope_definition_matches=True,complete_rdfs_population_proof=True,population_proof=x['population_proof']))
  previous=oldcases.get(cid);additional_reviewed=rid=='I2-042' and review_status.get(cid) in ['SOURCE_AND_SCHEMA_VERIFIED_POSITIVE','SOURCE_AND_SCHEMA_VERIFIED_NEGATIVE_WITH_REPAIR']
  tier='EXISTING_REVIEWED20_SUBSET' if previous else 'ADDITIONAL_SOURCE_REVIEWED' if additional_reviewed else 'OTHER_HISTORICAL_LABELS'
  case=dict(requirement_id=rid,case_id=cid,expected=x['expected'],fixture=dst,fixture_sha256=x['fixture_sha256'],counterfactual=None,source_clause=x['source_clause'],gold_expectation_verified=bool(previous or additional_reviewed),counterpart_source_verified=False,evaluation_tier=tier,source_review=copy.deepcopy(previous['source_review']) if previous else dict(verification='Existing source-reviewed case' if additional_reviewed else 'Historical frozen expected label, not newly source-certified. No model output used in inclusion.',review_status=review_status.get(cid,'NOT_IN_REVIEWED_157_SUBSET'),recorded_source_or_representation_blockers=latest_case_review.get(cid,{}).get('freeze_blockers',[]),source_scope_issues=screens.get(cid,{}).get('source_scope_issues'),source_evidence_blocker=screens.get(cid,{}).get('source_evidence_blocker')),held_out=False)
  case['representation_transition_check']=dict(retired_legacy_predicates_present=legacy_predicates(x['source_fixture'],rid),values_or_aliases_coerced=False)
  cases.append(case)
  if x['expected']!='FAIL':continue
  file=None;verified=False
  if previous and previous.get('counterfactual'):file=str(OLD/previous['counterfactual']);verified=True
  else:
   rec=records.get(cid,{});screen=screens.get(cid,{})
   if rec.get('independent_repaired_valid') is True and rec.get('state') in ['COMPLETED','COMPLETED_PRIOR50'] and rec.get('repaired_fixture'):file=rec['repaired_fixture']
   elif review_status.get(cid)=='SOURCE_AND_SCHEMA_VERIFIED_NEGATIVE_WITH_REPAIR' and (screen.get('repair') or {}).get('path'):file=screen['repair']['path'];verified=additional_reviewed
  if file and Path(file).is_file():tasks.append((rid,cid,file,scope));counterpaths[cid]=file;counter_source[cid]=verified
  else:notes.append(dict(case_id=cid,counterpart='NO_EXISTING_NON_WITHDRAWN_VALIDATED_SAVED_COUNTERPART',original_retained=True))
 print('Staged '+str(len(cases))+' unchanged originals; checking '+str(len(tasks))+' saved counterparts.',flush=True)
 with concurrent.futures.ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as pool:
  for index,(cid,binding,error) in enumerate(pool.map(check_counter,tasks),1):
   if error:notes.append(dict(case_id=cid,counterpart='EXISTING_COUNTERPART_POPULATION_UNRESOLVED',details=error,original_retained=True));continue
   case=next(c for c in cases if c['case_id']==cid);rid=case['requirement_id'];dst='evaluation/fixtures/source_resolved2_n8_20261127/'+rid+'/'+cid+'.counterpart.ttl';copy_fixture(counterpaths[cid],STAGE/dst);bf=A+'/evaluation_bindings/'+rid+'/'+cid+'.counterfactual.json';save(STAGE/bf,binding);bindings[cid]['counterfactual']=bf;case.update(counterfactual=dst,counterpart_source_verified=counter_source[cid]);case['representation_transition_check']['counterpart_retired_legacy_predicates_present']=legacy_predicates(counterpaths[cid],rid);proofs.append(dict(requirement_id=rid,file=dst,sha256=sha(STAGE/dst),original_file=counterpaths[cid],original_sha256=sha(Path(counterpaths[cid])),binding_file=bf,scope_definition_sha256=binding['scope_definition_sha256'],scope_definition_matches=True,complete_rdfs_population_proof=True))
   if index%25==0:print('Saved counterpart population checks '+str(index)+'/'+str(len(tasks)),flush=True)
 for rid,prep in assessment['prepared'].items():
  limits[rid]=copy.deepcopy(oldselection.get('coverage_limitations',{}).get(rid,[]))+['All retained originals included. Historical labels outside the reviewed subset remain exploratory; agreement does not certify regulatory correctness. Existing source/representation questions remain explicit. No new oracle, tolerance, source answer, fixture repair or acceptance criterion was invented.']
  limits[rid]+=prep['readiness']['warnings']
 save(STAGE/(A+'/evaluation_selection.frozen.json'),dict(requirements=assessment['included'],cases=cases,coverage_limitations=limits,held_out=False,label='EXPANDED_EXPOSED_DEVELOPMENT_WITH_SEPARATE_SOURCE_REVIEW_TIERS',strict_attribution='Verified intended detection requires existing certified source/counterpart and exact query attribution. Other historical-label results remain diagnostic, not verified regulatory error detection.'))
 save(STAGE/(A+'/evaluation_bindings_manifest.json'),dict(bindings=bindings,construction_proofs=proofs));save(STAGE/(A+'/counterpart_readiness.json'),notes)
 save(STAGE/(A+'/readiness_inventory.json'),{k:v for k,v in assessment.items() if k not in ['prepared','cases']})
 # Scope files are the only additions to the source resource area. Never edit old scopes.
 for rid,prep in assessment['prepared'].items():
  save(STAGE/prep['scope_file'],prep['scope'])
 freeze=copy.deepcopy(load(OLD/original['freeze_lock']));freeze.update(snapshot_id='V0130_SOURCE_SCHEMA_REVISION2_N8_20261127',historical_results_unchanged=True,model_calls=0,source_schema_revision=2)
 # Pin actual source/schema revision; do not reuse old hashes for changed files.
 freeze['files']={name:sha(R/name) for name in freeze['files']}
 for folder,pattern in [('src/nltlv2','*.py'),('tests','*.py'),('prompts','*.txt'),('evaluation','*.py')]:
  for f in (R/folder).glob(pattern):freeze['files'][str(f.relative_to(R))]=sha(f)
 freeze['files']['data/requirements/originals/UR_I2_Rev4_2019.pdf']=sha(R/'data/requirements/originals/UR_I2_Rev4_2019.pdf')
 for rid,prep in assessment['prepared'].items():
  freeze['files'][prep['scope_file']]=sha(STAGE/prep['scope_file'])
 save(STAGE/(A+'/dispatch.freeze.json'),freeze)
 eval_lock=copy.deepcopy(load(OLD/original['evaluation_lock']));eval_lock['files']={name:sha(R/name) for name in eval_lock['files']}
 for f in (STAGE/'evaluation').rglob('*.ttl'):eval_lock['files'][str(f.relative_to(STAGE))]=sha(f)
 for name in ['evaluation_selection.frozen.json','evaluation_bindings_manifest.json','counterpart_readiness.json']:
  for f in [STAGE/A/name]:eval_lock['files'][str(f.relative_to(STAGE))]=sha(f)
 for f in (STAGE/A/'evaluation_bindings').rglob('*.json'):eval_lock['files'][str(f.relative_to(STAGE))]=sha(f)
 save(STAGE/(A+'/evaluation_resources.lock.json'),eval_lock)
 manifests={}
 for rid,prep in assessment['prepared'].items():
  m=copy.deepcopy(template)
  m.update(label='HOSTED_GPT_OSS_SHARED_START_DEVELOPMENT',requirements=[rid],scope_files={rid:prep['scope_file']},freeze_lock=A+'/dispatch.freeze.json',evaluation_lock=A+'/evaluation_resources.lock.json',evaluation_selection=A+'/evaluation_selection.frozen.json',evaluation_bindings=A+'/evaluation_bindings_manifest.json',readiness_blockers={},scopes_pending=[],dispatch_ready=True,comparison_label='EXPANDED_ALL_READY_N8_EXPOSED_DEVELOPMENT',label_note='Synthetic research scope; existing source/schema, n<=8 shared start. Expanded historical-label diagnostic and reviewed subset reported separately.',selection_reason='Source/schema revision 2: explicit source-subject declarations, inherited path inference and bounded evidence selection; input population/source/context readiness checked without model scores. No missing component or regulatory fact invented.')
  m['config'].update(maximum_candidate_attempts=8,admission_file=prep['scope_file']);name=A+'/'+rid.replace('-','_')+'.manifest.json';manifests[rid]=name;save(STAGE/name,m)
 plan=copy.deepcopy(original);plan.update(requirements=assessment['included'],manifests=manifests,freeze_lock=A+'/dispatch.freeze.json',evaluation_lock=A+'/evaluation_resources.lock.json',evaluation_selection=A+'/evaluation_selection.frozen.json',configured_max_candidates=8,max_candidates=8,label='EXPANDED_ALL_READY_N8_EXPOSED_DEVELOPMENT_NOT_HELD_OUT',prepared_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),readiness={r:assessment['prepared'][r]['readiness'] for r in assessment['included']},packet_policy='revision_context_v1',shared_initial_response=True,external_controls={str(W/n):sha(W/n) for n in ['expanded_n8.py', 'evaluate_expanded_saved.py', 'assess_final.py', 'verify_capacity.py', 'build_stage.py', 'launch.zsh', 'evaluate.zsh', 'monitor.zsh', 'verify_adapter.py', 'verify_tier_report.py', 'FINAL_READINESS.json', 'MAPPING_RESOLUTION_LEDGER.json', 'SCHEMA_SELECTION_CHANGE.json', 'INHERITED_PATH_FIX.json', 'ROUND2_REPORT.txt', 'ROUND2_SUMMARY.json', 'FINAL_MAPPING_DIFF.json', 'ALL_99_DISPOSITIONS.json', 'GENERATION_PACKET_VERIFICATION.json', 'verify_installed_profile.py', 'UNRESOLVED_POPULATION_AUDIT.json', 'CONTEXT_CAPACITY_COMPARISON.json', 'INHERITED_PATH_EFFECTS.json', 'REFERENCE_INPUT_PRESENCE.json', 'EQUATION_REFERENCE_FIX.json', 'REFERENCE_FIX_EFFECTS.json', 'CITATION_REGRESSION_AUDIT.json', 'CLEARANCE_RECORD_RESOLUTION.json']},expansion_basis='Readiness migration of the retained 268-requirement/2160-case experiment; excluded requirements have explicit mapping, input, source or capacity blockers.',next_stage='Inspect all saved candidates, actual feedback and separate source-reviewed/historical diagnostic results. No automatic accuracy-seeking rerun. Isolated source/schema revision 2; prior 169 profile and historical results unchanged.')
 plan['per_requirement_limits'].update(code_candidates=8,code_revisions=7,primary_reviews=7,final_approval=1,physical_calls=36)
 plan['budget_derivation']='At n=8: 8 code calls + 7 ordinary reviews*2 + 1 terminal approval*2 = 24 maximum lifecycle calls including bounded response corrections. Existing 36-call/7080-second transport ceiling per isolated requirement remains. 16000 output reserved per request. Early supported acceptance or explicit failure stops earlier. No unbounded retry.'
 save(STAGE/(A+'/capacity_preflight.json'),{r:dict(initial=assessment['prepared'][r]['initial_budget'],multi_route=assessment['prepared'][r].get('multi_route_capacity')) for r in assessment['included']})
 names=list(manifests.values())+[plan['freeze_lock'],plan['evaluation_lock'],A+'/capacity_preflight.json',A+'/readiness_inventory.json']
 plan['control_files']={n:sha(STAGE/n) for n in names};save(STAGE/(A+'/plan.json'),plan)
 install={str(f.relative_to(STAGE)):sha(f) for f in STAGE.rglob('*') if f.is_file()}
 save(W/'INSTALL_MANIFEST.json',dict(files=install,existing_paths_must_not_be_overwritten=True,workflow_and_prompts_unchanged=True,source_selection_software_and_representation_metadata_revision=2,models_called=0))
 print(json.dumps(dict(requirements=len(manifests),originals=len(cases),counterparts=sum(bool(c['counterfactual']) for c in cases),tiers=dict(collections.Counter(c['evaluation_tier'] for c in cases)),new_scope_files=sum(not x['base_ready'] for x in assessment['prepared'].values()),staged_files=len(install),model_calls=0),indent=2))
