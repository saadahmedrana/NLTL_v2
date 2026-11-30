from pathlib import Path
import tempfile,json,importlib.util
W=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('expanded_report_control',W/'expanded_n8.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as temp:
 root=Path(temp);m.ROOT=root;out=root/'outputs/experiments/GROUP';out.mkdir(parents=True)
 def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x))
 cases=[dict(requirement_id='SYNTHETIC',case_id='REVIEWED',expected='PASS',evaluation_tier='EXISTING_REVIEWED20_SUBSET'),dict(requirement_id='SYNTHETIC',case_id='LEGACY',expected='FAIL',evaluation_tier='OTHER_HISTORICAL_LABELS')]
 save(root/'selection.json',dict(cases=cases));save(out/'pair_ids.json',{'SYNTHETIC':'PAIR'});save(out/'dispatch_closed.json',dict(dispatch_closed=True,elapsed_seconds=1.0))
 pair=root/'outputs/experiments/PAIR';rows=[]
 for wf,versions in [('Single-shot',[1]),('NLTL',[1,2])]:
  for v in versions:
   for c in cases:rows.append(dict(requirement_id='SYNTHETIC',case_id=c['case_id'],expected=c['expected'],workflow=wf,version=v,conforms=True if c['case_id']=='REVIEWED' or v==1 else False))
 save(pair/'evaluation/all_candidate_diagnostics.json',rows);save(pair/'SYNTHETIC/NLTL/run.json',dict(evaluation_candidate=2,last_candidate=dict(version=2)))
 m.tier_report(out,dict(requirements=['SYNTHETIC'],evaluation_selection='selection.json'));x=json.loads((out/'EVALUATION_TIERS.json').read_text())['tiers']
 assert x['EXISTING_REVIEWED20_SUBSET']['original_cases']==1
 assert x['OTHER_HISTORICAL_LABELS']['original_cases']==1
 assert x['ALL_RETAINED_LABELS_EXPLORATORY']['arms']['Single-shot']['correct']==1
 assert x['ALL_RETAINED_LABELS_EXPLORATORY']['arms']['Last NLTL diagnostic']['correct']==2
 assert x['OTHER_HISTORICAL_LABELS']['arms']['Single-shot']['confusion']['FAIL']['PASS']==1
 (W/'TIER_REPORT_VERIFICATION.json').write_text(json.dumps(dict(separate_tiers=True,fixed_denominators=True,confusion_counts=True,shared_initial_and_last_reported=True,model_calls=0,research_evaluations=0),indent=2)+'\n')
print('Generic tier-report controls passed; no research evaluation or model call.')
