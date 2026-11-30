from pathlib import Path
import json,copy
W=Path(__file__).resolve().parent;p=W/'project/schema/representation_bindings.json';b=json.loads(p.read_text());changes=[]
for rid,owners,paths,basis in [
 ('IMO-035',{'polarWaterOperationalManualIcingAllowanceInformationPresent':'documentRecord','polarWaterOperationalManualIcingAllowanceValues':'documentRecord','stabilityCalculationIcingAllowanceValues':'documentRecord'},[dict(fromOwner='ship',toOwner='documentRecord',via='hasPolarWaterOperationalManualRecord'),dict(fromOwner='ship',toOwner='documentRecord',via='hasStabilityCalculationRecord')],'Polar Code 4.3.1.3 explicitly distinguishes the PWOM from the stability calculations. Existing hasPolarWaterOperationalManualRecord and hasStabilityCalculationRecord each have the locked documentRecord class range. These are separate named association roles, not one flattened ship record. No value equality, presence truth, cardinality or source answer is added.'),
 ('IMO-062',{'iceSnowMitigationCoverage':'evidenceArtifact'},[],'Polar Code 8.2.1.1 addresses accessibility/safety of each exposed route; the existing hasEscapeRouteIceSnowMitigationEvidence relation associates that route with an evidenceArtifact. Coverage is a recorded evidence claim on that existing artifact, while accessibleStatus/safeStatus remain route attributes. No truth value or sufficiency of evidence is assumed.')]:
  r=b['requirements'][rid];before=copy.deepcopy(r);r['owners'].update(owners)
  for edge in paths:
   if edge not in r['model_paths']:r['model_paths'].append(edge)
  changes.append(dict(requirement_id=rid,kind='QUALIFIED_DOCUMENT_OR_EVIDENCE_ROLE_DECLARATION',owners=owners,paths=paths,basis=basis,before=before,after=copy.deepcopy(r),finding_origin='Source and existing schema subject/association review; input-placement audit exposed the earlier proposed flat/route placement conflict. No generated candidate, expected label or validation score was consulted.'))
p.write_text(json.dumps(b,indent=2)+'\n')
p=W/'REPRESENTATION_CHANGE_LEDGER.json';l=json.loads(p.read_text());l['roles']['IMO-035']='Separate named documentRecord associations: hasPolarWaterOperationalManualRecord identifies this ship\'s PWOM record and its polarWaterOperationalManualIcingAllowance* attributes; hasStabilityCalculationRecord identifies its stability calculation record and stabilityCalculationIcingAllowanceValues. They share a class but have distinct association roles; no field values or compliance relationship are assumed.';l['roles']['IMO-062']='accessibleStatus/safeStatus and escapeRoute*Status describe the individual exposedEscapeRoute; hasEscapeRouteIceSnowMitigationEvidence links that route to its evidenceArtifact, whose iceSnowMitigationCoverage is a supplied evidence claim. No claim is assumed sufficient or true.';p.write_text(json.dumps(l,indent=2)+'\n')
(W/'DOCUMENT_EVIDENCE_ROLE_RESOLUTION.json').write_text(json.dumps(changes,indent=2)+'\n')
# Execute the unchanged readiness checks on just the two changed binding records;
# all other requirement records/source/code are invariant and retained.
s=(W/'assess_final.py').read_text();s=s.replace("  for rid,raw in sorted(s.requirements.items()):", "  for rid,raw in sorted(s.requirements.items()):\n   if rid not in ['IMO-035','IMO-062']:continue")
s=s.replace("W/'RESOLVED_READINESS_FINAL.json'", "W/'DOCUMENT_EVIDENCE_READINESS.json'")
(W/'assess_document_evidence.py').write_text(s)
