"""Restore the existing R9 controlled-property representation, not IRI equivalence."""
from pathlib import Path
import json
W=Path(__file__).resolve().parent;p=W/'project/schema/representation_bindings.json';x=json.loads(p.read_text());changes=[]
for rid,retired in {'IMO-004':['iceOrigin','iceType'],'IMO-006':['iceType'],'IMO-007':['iceCondition'],'IMO-008':['iceType']}.items():
 b=x['requirements'][rid];before=json.loads(json.dumps(b))
 for prop in retired:b['terms'].remove(prop);b['owners'].pop(prop,None)
 changes.append(dict(requirement_id=rid,kind='RECOVER_EXISTING_CONTROLLED_REPRESENTATION',retired_from_active_context=retired,before=before,after=b,basis='BENCHMARK_VOCABULARY/STAGE2/build_dev_r9_foundation.py lines 260-268 and 617-620 explicitly introduce controlled iceOriginType/iceTypeClassification/iceConditionClassification for these requirements. Legacy fields are xsd:string and are NOT equivalent IRIs or silently converted to controlled values. Ontology and old source/fixtures/labels remain unchanged.'))
p.write_text(json.dumps(x,indent=2)+'\n');(W/'CONTROLLED_REPRESENTATION_RECOVERY.json').write_text(json.dumps(changes,indent=2)+'\n');print('Recovered active controlled-field selection for four requirements; no IRI equivalence or literal conversion added.')
