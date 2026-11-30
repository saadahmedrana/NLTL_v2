"""Saved-row selection only: final human verdict must not hide last-code accuracy."""
import json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import iterative_report
class LastCandidateReporting(unittest.TestCase):
 def test_unapproved_last_candidate_is_evaluated_and_reported(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve();out=root/'group';out.mkdir();base=root/'outputs/experiments/PAIR';(base/'evaluation').mkdir(parents=True);(base/'GENERIC/NLTL').mkdir(parents=True)
   def save(p,x):p.write_text(json.dumps(x))
   cases=[dict(requirement_id='GENERIC',case_id='VALID',expected='PASS'),dict(requirement_id='GENERIC',case_id='INVALID',expected='FAIL',counterfactual='synthetic')]
   save(root/'selection.json',{'cases':cases});save(out/'pair_ids.json',{'GENERIC':'PAIR'});save(out/'dispatch_closed.json',{'dispatch_closed':True})
   rows=[]
   for wf,v in [('Single-shot',1),('NLTL',1),('NLTL',2)]:
    for c in cases:
     value=(c['expected']=='PASS') if v==2 else (c['expected']=='FAIL')
     row=dict(workflow=wf,requirement_id='GENERIC',version=v,sha256='generic'+str(v),case_id=c['case_id'],expected=c['expected'],conforms=value,ordinary_agreement=value==(c['expected']=='PASS'))
     if c['expected']=='FAIL':row.update(counterpart_conforms=v==2,strict_status='UNRESOLVED_ATTRIBUTION' if v==2 else 'MISSED_INTENDED_DEFECT')
     rows.append(row)
   save(base/'evaluation/all_candidate_diagnostics.json',rows);save(base/'evaluation/evaluation_complete.json',{})
   save(base/'GENERIC/NLTL/run.json',dict(status='HUMAN_REVIEW_REQUIRED',stop_reason='FINAL_CANDIDATE_REACHED',candidate_attempts=2,effective_max_candidates=2,evaluation_candidate=None,last_candidate={'version':2},history=[dict(version=v,status='CORRECTION_READY' if v==1 else 'FINAL_CANDIDATE_REACHED',technical={'qualifies':True}) for v in [1,2]],final_approval={'status':'HUMAN_REVIEW_REQUIRED'}))
   plan=dict(review_routing='binary_until_final',evaluation_selection='selection.json',requirements=['GENERIC'])
   with patch('builtins.print'):iterative_report.report(root,out,plan,dict(errors=[]))
   x=json.loads((out/'summary.json').read_text());self.assertEqual(x['arms']['Last NLTL diagnostic']['all_tests_correct'],3);self.assertEqual(x['arms']['Official NLTL']['execution_no_verdict'],2);self.assertEqual(x['primary_accuracy_comparison']['nltl'],'Last NLTL diagnostic');self.assertEqual(x['checkpoints']['2']['reached'],['GENERIC']);self.assertIsNone(x['checkpoints']['3']['candidate'])

 def test_progress_does_not_call_early_acceptance_unavailable(self):
  import iterative_smoke
  self.assertEqual(iterative_smoke.final_progress_status({'early_reviewer_acceptance':True}),'NOT_REQUIRED_EARLY_REVIEWER_APPROVAL')
  self.assertEqual(iterative_smoke.final_progress_status({'final_approval':{'status':'HUMAN_REVIEW_REQUIRED'}}),'HUMAN_REVIEW_REQUIRED')
  self.assertEqual(iterative_smoke.final_progress_status({}),'NOT_REACHED')
