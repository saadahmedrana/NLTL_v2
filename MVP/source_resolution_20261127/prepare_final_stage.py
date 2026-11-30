"""Retain exact completed first-pass population proofs, then build final cohort."""
from pathlib import Path
import json,hashlib,shutil
W=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();first=W/'stage';cache=W/'stage_pass1';manifest=W/'INSTALL_MANIFEST.json'
assert manifest.exists(),'FIRST_STAGING_PASS_NOT_CLOSED'
assert not cache.exists(),'PASS1_ALREADY_RETAINED'
for name,h in json.loads(manifest.read_text())['files'].items():assert sha(first/name)==h
shutil.copyfile(W/'build_stage.py',W/'build_stage_pass1.py');shutil.copyfile(manifest,W/'INSTALL_MANIFEST_PASS1.json');first.rename(cache)
p=W/'build_stage.py';s=p.read_text();s=s.replace("prior[(p['sha256'],p['scope_definition_sha256'])]=binding", "prior[(p['sha256'],p['scope_definition_sha256'],str(Path(p['original_file']).resolve()))]=binding")
s=s.replace("key=(h,definition_hash(scope))", "key=(h,definition_hash(scope),str(file.resolve()))")
needle="# Projection excludes saved model outputs, decisions and validation scores."
insert="""# Exact pure preparation proof reuse: same input bytes and original parse
# base, same class and scope definition, unchanged ontology/guard/packages.
# These are input-population proofs, never SHACL conformance/label results.
previous_stage=W/'stage_pass1';previous_proofs=load(previous_stage/A/'evaluation_bindings_manifest.json')['construction_proofs']
for entry in previous_proofs:
 binding=load(previous_stage/entry['binding_file'])
 assert entry['complete_rdfs_population_proof'] and entry['scope_definition_matches']
 assert sha(Path(entry['original_file']))==entry['sha256']==binding['input_sha256']
 prior[(entry['sha256'],entry['scope_definition_sha256'],str(Path(entry['original_file']).resolve()))]=binding
"""
assert needle in s;s=s.replace(needle,insert+needle)
s=s.replace("'INPUT_PLACEMENT_POLICY.json']", "'INPUT_PLACEMENT_POLICY.json','I2046_OWNER_RESOLUTION.json','verify_installed_profile.py','monitor.zsh']")
p.write_text(s)
(W/'FIRST_STAGE_REUSE_RECORD.json').write_text(json.dumps(dict(proofs=len(json.loads((cache/'outputs/audits/20261127_SOURCE_RESOLVED_N8_V1/evaluation_bindings_manifest.json').read_text())['construction_proofs']),first_manifest_sha256=sha(W/'INSTALL_MANIFEST_PASS1.json'),first_executed_builder_sha256=sha(W/'build_stage_pass1.py'),cache_key=['input_sha256','scope_definition_sha256','original_parse_base'],environment='Identical ontology bytes, admission guard, Python and pinned RDFS packages; new scope declarations independently validated.',conformance_or_expected_labels_reused=False,model_calls=0),indent=2)+'\n')
print('Retained '+str(len(previous_proofs))+' exact first-pass input population proofs; final builder prepared.')
