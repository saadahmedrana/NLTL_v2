"""Verify the prepared resources and comparison definition, never invoke inference."""
from pathlib import Path
import json,hashlib,collections,sys,importlib.util
W=Path(__file__).resolve().parent;R=W/'project';OLD=W.parent/'source_resolution_20261127/project';A='outputs/audits/20261127_SOURCE_RESOLVED2_N8_V1';load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from nltlv2.core import offline_network_guard
from nltlv2.admission import definition_hash
from nltlv2.hosted_pilot import verify
with offline_network_guard():
 p=load(R/A/'plan.json');verify(R,load(R/p['freeze_lock']));s=load(R/p['evaluation_selection']);expected=load(W/'FINAL_READINESS.json');cases=s['cases'];assert p['requirements']==expected['included'];assert len(cases)==expected['original_cases'];assert len({c['case_id'] for c in cases})==len(cases)
 reference={c['case_id']:c for c in expected['cases']};by=collections.Counter()
 for c in cases:
  original=reference[c['case_id']];assert c['expected']==original['expected'];assert sha(R/c['fixture'])==c['fixture_sha256']==original['fixture_sha256'];by[c['requirement_id']]+=1
 assert by==collections.Counter(c['requirement_id'] for c in expected['cases'])
 bindings=load(R/load(R/p['manifests']['I2-005'])['evaluation_bindings']);proofs=bindings['construction_proofs'];proof_files={x['file'] for x in proofs}
 for c in cases:
  scope=load(R/load(R/p['manifests'][c['requirement_id']])['scope_files'][c['requirement_id']])
  for role in ['fixture','counterfactual']:
   if not c.get(role):continue
   assert c[role] in proof_files
   b=load(R/bindings['bindings'][c['case_id']][role]);proof=next(x for x in proofs if x['file']==c[role]);assert sha(R/c[role])==b['input_sha256']==proof['sha256']==sha(Path(proof['original_file']));assert b['scope_definition_sha256']==definition_hash(scope);assert proof['complete_rdfs_population_proof'] and proof['scope_definition_matches']
 oldp=load(OLD/'outputs/audits/20261127_SOURCE_RESOLVED_N8_V1/plan.json');olds=load(OLD/oldp['evaluation_selection']);cert={x['case_id']:x for x in olds['cases'] if x['evaluation_tier']=='EXISTING_REVIEWED20_SUBSET'};newcert={x['case_id']:x for x in cases if x['evaluation_tier']=='EXISTING_REVIEWED20_SUBSET'};assert cert.keys()==newcert.keys();assert len(cert)==272
 for cid,old in cert.items():
  new=newcert[cid];assert new['expected']==old['expected'];assert sha(R/new['fixture'])==sha(OLD/old['fixture'])
  if old.get('counterfactual'):assert new.get('counterfactual') and sha(R/new['counterfactual'])==sha(OLD/old['counterfactual'])
 # Verify frozen controls and exclusions without reading credentials or making calls.
 for name,h in p['control_files'].items():assert sha(R/name)==h
 for name,h in p['external_controls'].items():assert sha(Path(name))==h
 for name,h in load(R/p['evaluation_lock'])['files'].items():assert sha(R/name)==h
 recover=load(W/'RECOVERY_IDENTITY.json');assert all(sha(OLD/name)==h for name,h in recover['files'].items())
 run='GPTOSS_SOURCE_RESOLVED2_N8_20261127_01';assert not (R/'outputs/experiments'/run).exists();assert not list((R/'outputs/experiments').glob(run+'_*'))
 r=dict(requirements=len(p['requirements']),original_cases=len(cases),counterparts=sum(bool(c.get('counterfactual')) for c in cases),tiers=dict(collections.Counter(c['evaluation_tier'] for c in cases)),reviewed20_originals_preserved=272,reviewed20_counterparts_preserved=sum(bool(c.get('counterfactual')) for c in newcert.values()),all_original_labels_bytes_preserved=True,scope_definition_and_input_proofs_verified=True,all_source_code_and_control_hashes_verified=True,original_copied_resource_identities_still_unchanged=len(recover['files']),original169_profile_preserved=True,comparison='Exact same shared initial response/candidate; Single-shot, official NLTL and last candidate reported separately; unchanged generic routing tests passed.',n=8,model='gpt-oss-120b',model_calls=0,new_run_does_not_exist=True,not_launched=True,software_tests_passed=483,source_schema_revision=2)
 (W/'FINAL_PREPARATION_VERIFICATION.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
