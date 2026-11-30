"""Research output selection remains independent of approval and evaluation."""
import unittest
from nltlv2.core import offline_network_guard
from nltlv2.runner import Runner
from nltlv2.hosted_pilot import run_pair
import test_plain_feedback as plain
import test_general_pipeline as generic

class ResearchLastControls(unittest.TestCase):
 def setUp(self):
  self.controls=plain.PlainFeedbackControls()
  self.controls.setUp()
 def tearDown(self):self.controls.tearDown()
 def config(self,n):
  config=self.controls.config(n)
  config.update(delivery_policy='research_last_candidate',pipeline_version='0.14.0')
  return config
 def test_rejected_last_candidate_is_selected_with_rejection_retained(self):
  config=self.config(1)
  out=self.controls.root/'outputs/research';out.mkdir()
  transport=generic.LocalTransport(lambda request,index:generic.wrap(generic.GOOD) if request['route']=='generation' else plain.reply('REJECT','Specific synthetic source defect remains.'))
  with offline_network_guard():result=Runner(self.controls.p,config,transport,out).run('NOVEL-RULE')
  self.assertEqual(result['evaluation_candidate'],1)
  self.assertIsNone(result['accepted_version'])
  self.assertEqual(result['final_approval']['status'],'REJECT')
  self.assertFalse(result['delivery']['approved'])
  self.assertEqual((out/'nltl_result.ttl').read_text(),generic.GOOD)
  self.assertEqual(result['version'],'0.14.0')
 def test_invalid_review_preserves_last_result_without_acceptance(self):
  config=self.config(8)
  out=self.controls.root/'outputs/invalid';out.mkdir()
  transport=generic.LocalTransport(lambda request,index:generic.wrap(generic.GOOD) if request['route']=='generation' else 'invalid response')
  with offline_network_guard():result=Runner(self.controls.p,config,transport,out).run('NOVEL-RULE')
  self.assertEqual(result['status'],'REVIEWER_FORMAT_FAILURE')
  self.assertEqual(result['evaluation_candidate'],1)
  self.assertEqual(result['repair_calls'],0)
  self.assertFalse(result['delivery']['approved'])
 def test_pair_selects_actual_last_and_preserves_shared_initial(self):
  config=self.config(2)
  out=self.controls.root/'outputs/pair';out.mkdir()
  def answer(request,index):
   if request['route']=='generation':return generic.wrap(generic.BAD_EXTRA)
   if request['route'].endswith('repair'):return generic.wrap(generic.GOOD)
   return plain.reply('REVISE','Remove the unsupported synthetic maximum count.') if request['route']=='review' else plain.reply('HUMAN_REVIEW_REQUIRED','Synthetic source question remains unresolved.')
  transport=generic.LocalTransport(answer)
  with offline_network_guard():result=run_pair(self.controls.p,config,transport,out,'NOVEL-RULE')
  self.assertTrue(result['shared_start_equal'])
  self.assertEqual(result['nltl']['evaluation_candidate'],2)
  self.assertEqual(result['nltl']['final_approval']['status'],'HUMAN_REVIEW_REQUIRED')
  self.assertEqual(sum(q['route']=='generation' for q in transport.calls),1)
