from pathlib import Path
import json,copy
W=Path(__file__).resolve().parent;code=(W/'resolve_mappings.py').read_text();exec(compile(code[:code.index("shared('I2-008'")],str(W/'resolve_mappings.py'),'exec'))
edge('TRF-040','hasComponent','ship')
notes.setdefault('TRF-040',[]).append('The existing ship-to-shipComponent association reaches mainFrame through its declared class ancestry; no frame identity, spacing or physical inventory completeness is invented.')
r=bs['IMO-099'];assert r['owners']['communicationDeviceAvailability']=='survivalCraftCommunicationDevice';r['owners']['communicationDeviceAvailability']='equipmentItem'
for p in ['hasSurvivalCraft','survivalCraftHasLocationSignalDevice','survivalCraftHasOnSceneCommunicationDevice','survivalCraftHasShipToShoreDistressAlertDevice']:edge('IMO-099',p)
root('IMO-099','survivalCraft','Source population is the supplied survival craft with their role-specific communication device links; device availability belongs to those linked equipment records. Do not manufacture craft/device records in validation inputs.')
notes.setdefault('IMO-099',[]).append('Use existing role-specific survival-craft device links and equipmentItem class ancestry. The isolated survivalCraftCommunicationDevice class has no usable ancestry/association in this model; no false subclass or generic-to-GNSS/device identity equivalence is asserted.')
changes=[dict(requirement_id=rid,basis=notes.get(rid,[]),before=before[rid],after=b) for rid,b in bs.items() if b!=before[rid]]
path.write_text(json.dumps(data,indent=2)+'\n');p=W/'MAPPING_RESOLUTION_LEDGER.json';l=json.loads(p.read_text());l['changes']+=changes
for rid,ns in notes.items():l['roles'][rid]=l['roles'].get(rid,'')+' '+' '.join(ns)
p.write_text(json.dumps(l,indent=2)+'\n');(W/'FINAL_SUBJECT_ASSOCIATIONS.json').write_text(json.dumps(changes,indent=2)+'\n')
s=(W/'assess_final.py').read_text().replace("  for rid,raw in sorted(s.requirements.items()):", "  for rid,raw in sorted(s.requirements.items()):\n   if rid not in ['IMO-052','IMO-099','TRF-040']:continue").replace("W/'RESOLVED_READINESS_FINAL.json'", "W/'READINESS_LAST3.json'");(W/'assess_last3.py').write_text(s)
