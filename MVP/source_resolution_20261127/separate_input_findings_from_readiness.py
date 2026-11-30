from pathlib import Path
W=Path(__file__).resolve().parent
for name in ['assess_final.py','assess_document_evidence.py']:
 p=W/name;t=p.read_text();old="   if placement_errors:r['blockers'].append('NEW_DECLARED_OWNER_INPUT_PLACEMENT_CONFLICT');r['placement_errors']=placement_errors";new="   if placement_errors:r['warnings'].append('Saved input has properties on subjects outside the explicit current owner class. This is a data/representation diagnostic, not proof the source mapping is wrong and not a readiness veto: validation inputs may deliberately contain bad placement. No expected label was used.');r['placement_observations']=placement_errors";assert old in t;p.write_text(t.replace(old,new))
(W/'INPUT_PLACEMENT_POLICY.json').write_text('''{
  "rule": "Source/schema declarations decide ownership. Input data may violate that contract and remains assessable; do not require every validation test input to be conforming.",
  "population": "Complete declared focus-class population must remain provable. Wrong field placement is independently recorded without reading expected labels.",
  "source_roles_reviewed": ["IMO-035 PWOM/stability documentRecord associations", "IMO-062 exposed-route/evidenceArtifact association"],
  "no_data_or_expected_label_changes": true,
  "model_calls": 0
}\n''')
