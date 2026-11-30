from pathlib import Path
import json,hashlib,shutil
W=Path(__file__).resolve().parent;S=W/'stage';C=W/'stage_before_reference_fix';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();manifest=json.loads((W/'INSTALL_MANIFEST.json').read_text());assert not C.exists()
for name,h in manifest['files'].items():assert sha(S/name)==h
shutil.copyfile(W/'INSTALL_MANIFEST.json',W/'INSTALL_MANIFEST_BEFORE_REFERENCE_FIX.json');shutil.copyfile(W/'build_stage.py',W/'build_stage_before_reference_fix.py');S.rename(C)
p=W/'build_stage.py';t=p.read_text();needle='# Projection excludes saved model outputs, decisions and validation scores.'
extra="""# Reuse exact completed input-population proofs; the only subsequent
# executable change is source-citation recognition, which cannot affect RDFS.
# Source/ontology bytes, target classes, scope definitions, guard and packages
# remain identical. No candidate behavior or expected labels are cached here.
prior_stage=W/'stage_before_reference_fix'
for entry in load(prior_stage/A/'evaluation_bindings_manifest.json')['construction_proofs']:
 binding=load(prior_stage/entry['binding_file'])
 assert entry['complete_rdfs_population_proof'] and entry['scope_definition_matches']
 assert sha(Path(entry['original_file']))==entry['sha256']==binding['input_sha256']
 prior[(entry['sha256'],entry['scope_definition_sha256'],str(Path(entry['original_file']).resolve()))]=binding
"""
assert needle in t;t=t.replace(needle,extra+needle).replace("'REFERENCE_INPUT_PRESENCE.json']", "'REFERENCE_INPUT_PRESENCE.json', 'EQUATION_REFERENCE_FIX.json', 'REFERENCE_FIX_EFFECTS.json']");p.write_text(t)
(W/'REFERENCE_REBUILD_REUSE_RECORD.json').write_text(json.dumps(dict(previous_install_manifest_sha256=sha(W/'INSTALL_MANIFEST_BEFORE_REFERENCE_FIX.json'),previous_builder_sha256=sha(W/'build_stage_before_reference_fix.py'),key=['input_sha256','scope_definition_sha256','original_parse_base'],scope='Pure already-executed RDFS population proofs, not conformance or expected labels',model_calls=0),indent=2)+'\n')
