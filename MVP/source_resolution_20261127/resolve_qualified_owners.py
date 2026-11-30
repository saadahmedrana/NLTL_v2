"""Source-subject bindings for existing qualified records; no rule answers."""
from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent;p=W/'project/schema/representation_bindings.json';x=json.loads(p.read_text());changes=[]
fixes={
 'IMO-016':({'approvedTranslationPresent':'polarShipCertificate','certificateLanguage':'polarShipCertificate'},'Polar Code 1.3.5 addresses the language/form and translation of the certificate itself. The existing hasPolarShipCertificate relationship supplies the association; no language set or obligation is encoded in metadata.'),
 'IMO-062':({'accessibleStatus':'exposedEscapeRoute','iceSnowMitigationCoverage':'exposedEscapeRoute','safeStatus':'exposedEscapeRoute'},'Polar Code 8.2.1.1 predicates accessibility/safety/icing consideration of each exposed escape route. The qualified route class and declared route association already exist. No truth value or coverage result is assumed.'),
 'I2-060':({'memberInstability':'structuralMember','structuralStiffening':'structuralMember'},'UR I2.16.2 addresses instability/stiffening of the member in way of cut-outs. Existing hasStructuralMember and hasCutout relationships preserve this association. No necessity or stability result is assumed.')}
for rid,(owners,basis) in fixes.items():
 b=x['requirements'][rid];before=json.loads(json.dumps(b))
 for prop,owner in owners.items():
  assert prop in b['terms'];assert prop not in b['owners'];b['owners'][prop]=owner
 changes.append(dict(requirement_id=rid,kind='SOURCE_SUBJECT_QUALIFIED_ATTRIBUTE_BINDING',owners_added=owners,before=before,after=b,basis=basis))
b=x['requirements']['I2-026'];before=json.loads(json.dumps(b));retired=['iceStrengthenedArea','rotationalRestraint','supportFixity']
for prop in retired:
 assert prop not in b['owners'];b['terms'].remove(prop)
changes.append(dict(requirement_id='I2-026',kind='RECOVER_EXPLICIT_QUALIFIED_SUPPORT_MODEL',retired_from_active_context=retired,before=before,after=b,basis='The existing schemaVersion=2 model declares terminatesWithinIceStrengthenedArea, demonstratedRotationalRestraint/significantRotationalRestraintEvidence and controlled frameSupportCondition on qualified member/support records. Legacy flat aliases are not made equivalent, coerced or assigned guessed owners; ontology and old inputs remain unchanged. Source UR I2.5.3 remains fully supplied.'))
p.write_text(json.dumps(x,indent=2)+'\n');(W/'QUALIFIED_OWNER_RESOLUTION.json').write_text(json.dumps(changes,indent=2)+'\n');print('Qualified source-subject resolutions:',len(changes))
