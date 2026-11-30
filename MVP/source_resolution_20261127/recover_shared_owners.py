"""Recover vetted reuse of already explicit canonical property owners."""
from pathlib import Path
import json,hashlib,collections
W=Path(__file__).resolve().parent;R=W/'project';p=R/'schema/representation_bindings.json';x=json.loads(p.read_text());old=json.loads((W.parent.parent/'NLTLv2.0/schema/representation_bindings.json').read_text());owners=collections.defaultdict(set);refs=collections.defaultdict(list)
for rid,b in old['requirements'].items():
 for prop,owner in b['owners'].items():owners[prop].add(owner);refs[prop].append(rid)
(W/'PRE_SHARED_OWNER_RECOVERY_BINDINGS_SHA.json').write_text(json.dumps(dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),note='First readiness pass used this metadata; final pass recomputes readiness after these declarations.'),indent=2)+'\n')
changes=[]
for rid in ['IMO-032','TRF-079','TRF-080','TRF-103','TRF-111']:
 b=x['requirements'][rid];before=json.loads(json.dumps(b));added={}
 for prop in b['terms']:
  if prop in b['owners'] or len(owners[prop])!=1:continue
  owner=next(iter(owners[prop]))
  if owner!='ship':continue
  b['owners'][prop]=owner;added[prop]=dict(owner=owner,existing_explicit_requirement_bindings=refs[prop])
 if added:changes.append(dict(requirement_id=rid,kind='VETTED_REUSE_OF_EXISTING_CANONICAL_OWNER',owners_added=added,before=before,after=b,basis='The same canonical ship classification/design-load/count variables already have positive explicit ship ownership in related requirements. Source roles reviewed; no broad-domain exclusivity, thresholds, formula, scalar conversion or missing datum is inferred.'))
p.write_text(json.dumps(x,indent=2)+'\n');(W/'SHARED_OWNER_RECOVERY.json').write_text(json.dumps(changes,indent=2)+'\n');print('Canonical positive owner declarations recovered in',len(changes),'requirements.')
