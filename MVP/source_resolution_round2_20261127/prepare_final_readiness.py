from pathlib import Path
import json,shutil
W=Path(__file__).resolve().parent;P=W.parent/'source_resolution_20261127';old=W/'RESOLVED_READINESS_FINAL.json';first=W/'READINESS_PASS1.json';assert old.exists() and not first.exists();shutil.copyfile(old,first);shutil.copyfile(W/'assess.py',W/'assess_pass1.py')
s=(W/'assess.py').read_text();needle="original_binding=load(OLD/'schema/representation_bindings.json')['requirements']";extra="""# Additional pure class membership proofs from completed first pass; current
# metadata and full actual request budgets are rechecked independently.
second=load(W/'READINESS_PASS1.json')
assert second['population_cache']['ontology_sha256']==sha(R/'schema/Schema_for_NLTL.ttl')
assert second['population_cache']['guard_sha256']==sha(R/'src/nltlv2/admission.py')
assert second['population_cache']['packages']=={n:importlib.metadata.version(n) for n in ['rdflib','owlrl']}
for c in second['cases']:
 owner=second['prepared'][c['requirement_id']]['scope']['focus_set']['owner_class']
 population[(c['fixture_sha256'],owner,str(Path(c['source_fixture']).resolve()))]=c['binding']['admitted_nodes']
""";assert needle in s;s=s.replace(needle,extra+needle)
# Source/range gaps not resolved by an arbitrary root assignment remain explicit.
needle="   if rid in ['TRF-017','TRF-058','TRF-130']:blockers.append('MATERIAL_REFERENCE_OR_APPLICABILITY_NOT_RESOLVED')"
s=s.replace(needle,needle+"\n   if rid in ['I2-067','IMO-031','IMO-048','IMO-087','IMO26-013','IMO-108','TRF-087']:blockers.append('SOURCE_SUBJECT_ASSOCIATION_OR_OPERANDS_NOT_REPRESENTED')")
(W/'assess_final.py').write_text(s)
# Final declaration: keep known material reference questions blocked. No facts
# are added merely to increase the cohort; the actual n<=8 reviewer is unchanged.
p=W/'MAPPING_RESOLUTION_LEDGER.json';l=json.loads(p.read_text());l['unresolved_reference_policy']='Known material source/reference/context blockers are not waived to increase the run count. Full iteration and last-candidate evaluation behavior are unchanged. No aggregate semantics, missing selectors, tolerance or physical facts are inferred from absent data.';p.write_text(json.dumps(l,indent=2)+'\n')
