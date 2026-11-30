from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent;p=W/'project/schema/representation_bindings.json';b=json.loads(p.read_text());r=b['requirements']['IMO-016'];before=dict(r['owners'])
for key in ['approvedTranslationPresent','certificateLanguage']:
 assert r['owners'][key]=='polarShipCertificate';r['owners'][key]='polarShipCertificateForm'
assert any(e==dict(fromOwner='ship',toOwner='polarShipCertificateForm',via='hasPolarShipCertificate') for e in r['model_paths'])
p.write_text(json.dumps(b,indent=2)+'\n')
f=W/'QUALIFIED_OWNER_RESOLUTION.json';ledger=json.loads(f.read_text())
for x in ledger:
 if x['requirement_id']=='IMO-016':
  x['owners_added']={key:'polarShipCertificateForm' for key in ['approvedTranslationPresent','certificateLanguage']};x['after']=r;x['basis']='Polar Code 1.3.5 addresses language/form and translation of the certificate. The existing hasPolarShipCertificate property has the declared polarShipCertificateForm class range; this existing document-evidence node is the explicit serialization record. No new certificate class, language set or obligation is invented.'
f.write_text(json.dumps(ledger,indent=2)+'\n')
(W/'PREPARATION_CORRECTION_RECORD.json').write_text(json.dumps(dict(requirement_id='IMO-016',stage='UNFROZEN_PREPARATION',finding='Initial preparation used an owner name outside the existing relationship range. Corrected to the actual declared polarShipCertificateForm node before freeze; validated independently against input subjects.',before=before,after=r['owners'],model_calls=0,production_or_historical_results_changed=False),indent=2)+'\n')
