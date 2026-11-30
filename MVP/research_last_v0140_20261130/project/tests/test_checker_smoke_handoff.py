"""Offline handoff controls with fabricated software observations, no model calls."""
import unittest,pathlib,importlib.util,tempfile,json,hashlib,copy
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
def module(name,file):
 spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class SmokeHandoffControls(unittest.TestCase):
 def test_launch_requires_explicit_authorization_before_resources_or_provider(self):
  m=module('checker_smoke_control','checker_smoke.py')
  with patch.object(m,'verify',side_effect=AssertionError('must not touch provider')):
   with self.assertRaisesRegex(ValueError,'EXPLICIT_MODEL_AUTHORIZATION'):m.launch('software',False)
 def test_unclosed_group_cannot_be_evaluated(self):
  m=module('checker_smoke_control','checker_smoke.py')
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve();out=root/'outputs/experiments/software';out.mkdir(parents=True);(out/'plan.frozen.json').write_text('{}');(out/'dispatch_closed.json').write_text(json.dumps(dict(dispatch_closed=False,outstanding_provider_processes=None)))
   with patch.object(m,'ROOT',root):
    with self.assertRaisesRegex(ValueError,'ALL_DISPATCH_CLOSURE_REQUIRED'):m.closed('software')
 def test_unsafe_run_id_rejected(self):
  m=module('checker_smoke_control','checker_smoke.py')
  with self.assertRaisesRegex(ValueError,'INVALID_RUN_ID'):m.run_id('../old-run')
 def test_report_separates_negative_agreement_from_strict_and_counterpart(self):
  m=module('checker_summary_control','checker_smoke_report.py');cases=[dict(requirement_id='SOFTWARE',case_id='P',expected='PASS'),dict(requirement_id='SOFTWARE',case_id='F',expected='FAIL',counterfactual='software-only')]
  rows=[dict(requirement_id='SOFTWARE',case_id='P',conforms=True),dict(requirement_id='SOFTWARE',case_id='F',conforms=False,counterpart_conforms=False,strict_status='UNRELATED_OR_ADDITIONAL_FAILURE')]
  x=m.arm_summary(rows,cases,['SOFTWARE']);self.assertEqual(x['correct'],2);self.assertEqual(x['strict_statuses'],{'UNRELATED_OR_ADDITIONAL_FAILURE':1});self.assertEqual(x['requirements_all_tests_pass'],0);self.assertEqual(x['counterparts_accepted'],0);self.assertEqual(x['all_tests_correct'],2)
 def test_missing_unexecutable_output_keeps_fixed_denominators(self):
  m=module('checker_summary_control','checker_smoke_report.py');cases=[dict(requirement_id='SOFTWARE',case_id='F',expected='FAIL',counterfactual='software-only')];rows=[dict(requirement_id='SOFTWARE',case_id='F',conforms=None,counterpart_conforms=None,strict_status='NO_VERDICT')]
  x=m.arm_summary(rows,cases,['SOFTWARE']);self.assertEqual((x['original_cases'],x['all_tests'],x['correct'],x['execution_no_verdict']),(1,2,0,1));self.assertEqual(x['requirements_all_tests_pass'],0)
 def test_infrastructure_failure_stops_next_pair_and_retains_closure(self):
  m=module('checker_smoke_control','checker_smoke.py')
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve();(root/'outputs/experiments').mkdir(parents=True)
   plan=dict(requirements=['ONE','TWO'],manifests={'ONE':'software-one','TWO':'software-two'})
   def fake_call(command,**kwargs):
    identifier=command[command.index('--run-id')+1];base=root/'outputs/experiments'/identifier;base.mkdir()
    for name,value in [('selected_outputs.json',{}),('candidate_inventory.json',[])]: (base/name).write_text(json.dumps(value))
    receipt=dict(dispatch_closed=True,outstanding_provider_processes=0,selection_manifest_sha256=m.sha(base/'selected_outputs.json'),all_candidate_inventory_sha256=m.sha(base/'candidate_inventory.json'),all_candidate_sha256={},errors=[])
    (base/'dispatch_closed.json').write_text(json.dumps(receipt));d=base/'ONE/NLTL';d.mkdir(parents=True);(d/'run.json').write_text(json.dumps(dict(status='INFRASTRUCTURE_FAILURE')));return 0
   with patch.object(m,'ROOT',root),patch.object(m,'verify',return_value=plan),patch.object(m,'credential_path',return_value=None),patch.object(m.subprocess,'call',side_effect=fake_call) as dispatched:
    with self.assertRaises(SystemExit):m.launch('SOFTWARE',True)
    self.assertEqual(dispatched.call_count,1)
   closure=json.loads((root/'outputs/experiments/SOFTWARE/dispatch_closed.json').read_text());self.assertTrue(closure['dispatch_closed']);self.assertEqual(closure['not_run'],['SOFTWARE_TWO']);self.assertTrue(closure['errors']);self.assertFalse((root/'outputs/experiments/SOFTWARE_TWO').exists())

 def test_missing_credential_path_stops_before_run_creation(self):
  m=module('checker_smoke_control','checker_smoke.py')
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve()
   with patch.object(m,'ROOT',root),patch.object(m,'verify',return_value={}),patch.dict(m.os.environ,{},clear=True):
    with self.assertRaisesRegex(ValueError,'NLTL_ENV_FILE_REQUIRED_BEFORE_RUN_CREATION'):m.launch('SOFTWARE',True)
   self.assertFalse((root/'outputs').exists())
