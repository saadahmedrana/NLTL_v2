import unittest,tempfile,pathlib,json,sys
import launch_with_progress as live
class ProgressControls(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.temp.name);self.base=self.root/'outputs/experiments/TEST_ONE';self.single=self.base/'ONE/Single-shot';self.nltl=self.base/'ONE/NLTL';self.single.mkdir(parents=True);self.nltl.mkdir();self.plan=dict(requirements=['ONE','TWO'],max_calls=22,per_pair_limits=dict(physical_calls=11))
 def tearDown(self):self.temp.cleanup()
 def write(self,p,x):p.write_text(json.dumps(x))
 def test_generation(self):self.assertEqual(live.phase(self.base,'ONE')[0],'generation')
 def test_check(self):
  (self.nltl/'candidate_01.ttl').write_text('synthetic');self.assertEqual(live.phase(self.base,'ONE')[0],'check')
 def test_review(self):
  self.write(self.nltl/'request_001.json',dict(route='review'));self.assertEqual(live.phase(self.base,'ONE'),('review','review'))
 def test_repair(self):
  self.write(self.nltl/'request_002.json',dict(route='syntax_repair'));self.assertEqual(live.phase(self.base,'ONE'),('repair','syntax_repair'))
 def test_completion_counts_and_reason(self):
  (self.base/'provider').mkdir();self.write(self.base/'provider/physical_calls.json',dict(started=3));self.write(self.base/'dispatch_closed.json',dict(dispatch_closed=True,outstanding_provider_processes=0));self.write(self.nltl/'run.json',dict(status='CAPACITY_STOP'))
  state=live.snapshot(self.root,'TEST',self.plan);self.assertEqual((state['completed'],state['total'],state['calls'],state['limit']),(1,2,3,22));self.assertIn('CAPACITY_STOP',live.reason(self.base,'ONE'))
 def test_existing_run_or_pair_refused(self):
  with self.assertRaisesRegex(ValueError,'REFUSING_EXISTING_RUN'):live.ensure_new(self.root,'TEST',self.plan)
 def test_exact_prepared_command_uses_unbuffered_mode(self):
  self.assertEqual(live.command(live.PROJECT,'TEST'),[sys.executable,'-u',str(live.PROJECT/'scripts/checker_development20.py'),'launch','--run-id','TEST','--allow-model-calls'])
 def test_partial_request_not_reported_as_new_generation(self):
  (self.nltl/'request_001.json').write_text('{');self.assertEqual(live.phase(self.base,'ONE')[0],'check')
