"""Generic launcher/report controls; never starts a provider transport."""
import importlib.util,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
SCRIPTS=pathlib.Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
import iterative_smoke as launch
import iterative_report as reporting
class HandoffControls(unittest.TestCase):
 def test_existing_pair_refused_before_group_creation(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve();(root/'outputs/experiments/GROUP_ONE').mkdir(parents=True)
   with patch.object(launch,'ROOT',root),patch.object(launch,'verify',return_value=dict(requirements=['ONE'])),patch.object(launch,'credential_path',return_value=None),patch.object(launch,'tee_child') as child:
    with self.assertRaisesRegex(ValueError,'RUN_ALREADY_EXISTS_NO_OVERWRITE'):launch.launch('GROUP',True)
    child.assert_not_called();self.assertFalse((root/'outputs/experiments/GROUP').exists())
 def test_evaluation_does_not_dispatch_or_run_before_closure(self):
  with patch.object(launch,'verify',return_value={}),patch.object(launch.lifecycle,'closed',side_effect=ValueError('ALL_DISPATCH_CLOSURE_REQUIRED')),patch.object(launch.subprocess,'run') as run:
   with self.assertRaisesRegex(ValueError,'CLOSURE'):launch.evaluate('GENERIC')
   run.assert_not_called()
 def test_terminal_progress_and_child_logs_are_preserved(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve();seen=[]
   with patch.object(launch,'announce',side_effect=lambda out,text:seen.append(text)):
    code=launch.tee_child([sys.executable,'-u','-c','print("generic child control")'],root/'generic.log',root/'pair','GENERIC',0,2,launch.time.monotonic())
   self.assertEqual(code,0);self.assertIn('generic child control',(root/'generic.log').read_text());self.assertTrue(any('candidate 1/10' in x and 'calls 0/72' in x and 'completed 0/2' in x for x in seen))
 def test_early_stop_does_not_fabricate_checkpoints(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve();out=root/'group';out.mkdir();base=root/'outputs/experiments/PAIR';(base/'evaluation').mkdir(parents=True);(base/'GENERIC/NLTL').mkdir(parents=True)
   def save(p,obj):p.write_text(json.dumps(obj))
   cases=[dict(requirement_id='GENERIC',case_id='VALID',expected='PASS'),dict(requirement_id='GENERIC',case_id='INVALID',expected='FAIL',counterfactual='synthetic')]
   save(root/'selection.json',{'cases':cases});save(out/'pair_ids.json',{'GENERIC':'PAIR'});save(out/'dispatch_closed.json',{'dispatch_closed':True})
   rows=[]
   for wf in ['Single-shot','NLTL']:
    for c in cases:rows.append(dict(workflow=wf,requirement_id='GENERIC',version=1,sha256='generic',case_id=c['case_id'],expected=c['expected'],conforms=c['expected']=='PASS',ordinary_agreement=True,strict_status='UNRESOLVED_ATTRIBUTION' if c['expected']=='FAIL' else None,**({'counterpart_conforms':True} if c['expected']=='FAIL' else {})))
   save(base/'evaluation/all_candidate_diagnostics.json',rows);save(base/'evaluation/evaluation_complete.json',{})
   save(base/'GENERIC/NLTL/run.json',dict(status='ACCEPTED',stop_reason='NO_FURTHER_ACTIONABLE_CORRECTION',candidate_attempts=1,evaluation_candidate=1,last_candidate={'version':1},history=[dict(version=1,status='NO_FURTHER_ACTIONABLE_CORRECTION',technical={'qualifies':True})]))
   with patch('builtins.print'):reporting.report(root,out,dict(evaluation_selection='selection.json',requirements=['GENERIC']),dict(errors=[]))
   summary=json.loads((out/'summary.json').read_text());self.assertEqual(summary['checkpoints']['3']['not_reached'],['GENERIC']);self.assertIsNone(summary['checkpoints']['3']['candidate']);self.assertEqual(len(summary['trajectories']['GENERIC']),1);self.assertEqual(summary['arms']['Single-shot']['confusion']['FAIL']['FAIL'],1)
