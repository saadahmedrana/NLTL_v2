"""Generic offline verification of expanded evaluation plumbing, never research scores."""
import pathlib,sys,json,hashlib,shutil,importlib.util,contextlib,io
from unittest.mock import patch
W=pathlib.Path(__file__).resolve().parent;R=W.parent.parent/'NLTLv2.0'
sys.path[:0]=[str(R/'src'),str(R/'tests'),str(R/'evaluation')]
import test_general_pipeline as base
from nltlv2.core import offline_network_guard
from nltlv2.admission import validate_declaration,definition_hash
from nltlv2.schema import Schema
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def run(mark_certified=False):
 test=base.GeneralPipelineTests();test.setUp()
 try:
  root=test.root;scope=base.software_admission(test);schema=Schema(test.p)
  def save(name,value):p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value))
  for name in ['evaluation/independent.py','evaluation/evaluate_iterative_shared_start.py','evaluation/exact_validation_cache.py','src/nltlv2/evidence.py','src/nltlv2/sparql_extensions.py','src/nltlv2/execution_policy.py']:
   f=root/name;f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,f)
  prefix='@prefix n:<https://w3id.org/nltl/vocab#>. <urn:probe:ship> a n:ship; n:bridgeWingsEnclosed '
  inputs={'P':prefix+'true .','F':prefix+'false .','REPAIRED':prefix+'true .','LEGACY_WRONG_LABEL':prefix+'false .'}
  for k,v in inputs.items():(root/'evaluation'/f'{k}.ttl').write_text(v)
  cs=[];bindings={};proof=[]
  for k,expected in [('P','PASS'),('F','FAIL'),('LEGACY_WRONG_LABEL','PASS')]:
   c=dict(case_id=k,requirement_id='NOVEL-RULE',expected=expected,fixture='evaluation/'+k+'.ttl',counterfactual='evaluation/REPAIRED.ttl' if k=='F' else None,gold_expectation_verified=mark_certified,counterpart_source_verified=False,evaluation_tier='OTHER_HISTORICAL_LABELS');cs.append(c)
   for kind in ['fixture','counterfactual']:
    if not c[kind]:continue
    f=c[kind];bf='evaluation/'+k+'.'+kind+'.binding.json';b=dict(format_version=1,scope_id=scope['admission_id'],scope_definition_sha256=definition_hash(scope),input_sha256=sha(root/f),admitted_nodes=['urn:probe:ship'],construction_provenance=dict(kind='SYNTHETIC_CONSTRUCTION_REVIEWED',references=['Generic software fixture construction; no research case or real model.']));save(bf,b);bindings.setdefault(k,{})[kind]=bf;proof.append(dict(file=f,binding_file=bf,sha256=sha(root/f),scope_definition_sha256=definition_hash(scope),scope_definition_matches=True,complete_rdfs_population_proof=True))
  save('evaluation/selection.json',dict(cases=cs));save('evaluation/bindings.json',dict(bindings=bindings,construction_proofs=proof));save('evaluation/lock.json',dict(files={c['fixture']:sha(root/c['fixture']) for c in cs}))
  B='outputs/experiments/GENERIC';b=root/B;b.mkdir(parents=True);inventory=[]
  for wf,versions in [('Single-shot',[1]),('NLTL',[1,2,3])]:
   for v in versions:
    f=b/'NOVEL-RULE'/wf/f'candidate_{v:02d}.ttl';f.parent.mkdir(parents=True,exist_ok=True);f.write_text(base.GOOD if v!=2 else 'invalid [ Turtle');inventory.append(dict(workflow=wf,requirement_id='NOVEL-RULE',version=v,shape=str(f.relative_to(root)),sha256=sha(f),selected=v==(1 if wf=='Single-shot' else 3)))
  save(B+'/manifest.frozen.json',dict(requirements=['NOVEL-RULE'],scope_files={'NOVEL-RULE':'data/admissions/software.json'},evaluation_lock='evaluation/lock.json',evaluation_selection='evaluation/selection.json',evaluation_bindings='evaluation/bindings.json'))
  save(B+'/freeze_lock.json',dict(files={}));save(B+'/candidate_inventory.json',inventory);save(B+'/selected_outputs.json',dict(workflows={wf:{'NOVEL-RULE':dict(version=1 if wf=='Single-shot' else 3,status='ACCEPTED',terminal_reason='ACCEPTED',final_review='GENERIC')} for wf in ['Single-shot','NLTL']}))
  save(B+'/dispatch_closed.json',dict(dispatch_closed=True,outstanding_provider_processes=0,selection_manifest_sha256=sha(b/'selected_outputs.json'),all_candidate_inventory_sha256=sha(b/'candidate_inventory.json'),all_candidate_sha256={x['shape']:x['sha256'] for x in inventory},errors=[]))
  spec=importlib.util.spec_from_file_location('expanded_generic_eval',W/'evaluate_expanded_saved.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  with offline_network_guard(),patch.object(sys,'argv',['generic','--project',str(root),'--run-id','GENERIC']),contextlib.redirect_stdout(io.StringIO()):
   if mark_certified:
    try:module.main()
    except AssertionError:return dict(unsupported_certified_oracle_is_rejected=True)
    raise AssertionError('Unsupported oracle cannot be promoted to certified truth')
   module.main()
  rows=json.loads((b/'evaluation/all_candidate_diagnostics.json').read_text());cache=json.loads((b/'evaluation/raw_validation_cache.json').read_text())
  assert len(rows)==12
  assert all(r['conforms'] is None for r in rows if r['version']==2)
  assert all(r['ordinary_agreement'] is False for r in rows if r['case_id']=='LEGACY_WRONG_LABEL' and r['version']!=2)
  assert all(r['strict_status']=='UNRESOLVED_ATTRIBUTION' for r in rows if r['case_id']=='F' and r['version']!=2)
  assert cache['hits']>=4
  assert json.loads((b/'evaluation/evaluation_complete.json').read_text())['model_calls']==0
  return dict(generic_evaluated_records=len(rows),historical_wrong_label_preserved=True,malformed_code_preserved_as_no_verdict=True,no_fabricated_strict_credit=True,exact_cache_hits=cache['hits'],scope_guard_retained=True,model_calls=0)
 finally:test.tearDown()

result=dict(exploratory=run(),certification_gate=run(True),research_validation_reruns=0,provider_calls=0)
(W/'ADAPTER_VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
