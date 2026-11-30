"""Binary ordinary review, terminal-only approver. Generic scripted sources only."""
import json,pathlib,unittest
from unittest.mock import patch
import test_general_pipeline as base
import test_iterative_workflow as previous
from nltlv2.core import offline_network_guard,finding
from nltlv2.runner import Runner
from nltlv2.hosted_pilot import run_pair

class BinaryReviewControls(unittest.TestCase):
 setUp=base.GeneralPipelineTests.setUp
 tearDown=base.GeneralPipelineTests.tearDown
 write=base.GeneralPipelineTests.write
 def config(self,n):
  cfg=previous.IterativeControls.config(self,n);cfg['review_routing']='binary_until_final'
  project=pathlib.Path(__file__).resolve().parents[1]
  for name in ['iterative_reviewer','iterative_repair']:(self.root/f'prompts/{name}.txt').write_text((project/f'prompts/{name}.txt').read_text())
  return cfg
 def execute(self,handler,n=2):
  cfg=self.config(n);out=self.root/'outputs/binary';out.mkdir();t=base.LocalTransport(handler)
  with offline_network_guard():r=Runner(self.p,cfg,t,out).run('NOVEL-RULE')
  return r,t,out
 def test_early_approve_has_no_final_call_and_no_human_handoff(self):
  def handle(q,i):return base.wrap(base.GOOD) if q['route']=='generation' else previous.reply(q)
  r,t,out=self.execute(handle,10);self.assertEqual(r['status'],'ACCEPTED',r);self.assertTrue(r['early_reviewer_acceptance']);self.assertIsNone(r['final_approval']);self.assertEqual([q['route'] for q in t.calls],['generation','review'])
  b=json.loads(t.calls[-1]['user']);self.assertEqual(b['expected_response_schema']['properties']['assessment']['enum'],['APPROVE','REVISE']);self.assertEqual(t.calls[-1]['system'],(self.root/'prompts/iterative_reviewer.txt').read_text())
 def test_revision_reaches_same_generator_then_terminal_approver_only(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route']=='review':return previous.reply(q,'REVISE',True)
   if q['route'].endswith('repair'):
    self.assertEqual(q['payload']['previous_candidate'],base.BAD_EXTRA);self.assertTrue(q['payload']['current_findings']);self.assertEqual(q['model'],'SCRIPTED-OFFLINE');self.assertTrue(q['payload']['feedback_policy']);return base.wrap(base.GOOD)
   self.assertEqual(q['route'],'review_final_approval');self.assertEqual(json.loads(q['user'])['full_candidate'],base.GOOD);return previous.reply(q)
  r,t,out=self.execute(handle);self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],2);self.assertEqual([q['route'] for q in t.calls],['generation','review','targeted_repair','review_final_approval'])
 def test_uncertainty_uses_all_candidates_then_final_human(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return previous.reply(q,'HUMAN_REVIEW_REQUIRED' if q['route'].startswith('review_final') else 'REVISE',questions=True)
  r,t,out=self.execute(handle,10);self.assertEqual(r['candidate_attempts'],10,r);self.assertEqual(r['repair_calls'],9);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED');self.assertEqual(r['final_approval']['candidate_version'],10);self.assertEqual(sum(q['route']=='review' for q in t.calls),9);self.assertEqual(sum(q['route']=='review_final_approval' for q in t.calls),1)
  self.assertTrue(all(h.get('review',{}).get('assessment')=='REVISE' for h in r['history'][:-1]));self.assertEqual(r['delivery']['status'],'NO_VERDICT');self.assertEqual((out/'last_candidate.ttl').read_text(),base.GOOD);self.assertTrue(r['context_questions'])
 def test_ordinary_human_response_is_corrected_not_accepted(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   if q['route']=='review':return previous.reply(q,'HUMAN_REVIEW_REQUIRED',questions=True)
   return previous.reply(q,'HUMAN_REVIEW_REQUIRED' if q['route'].startswith('review_final') else 'REVISE',questions=True)
  r,t,out=self.execute(handle);self.assertEqual(r['candidate_attempts'],2,r);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED');self.assertEqual(r['history'][0]['review']['assessment'],'REVISE');self.assertEqual(sum(q['route']=='review_format_retry' for q in t.calls),1)
 def test_invalid_review_cannot_authorize_revision_or_early_human(self):
  def handle(q,i):return base.wrap(base.GOOD) if q['route']=='generation' else '{}'
  r,t,out=self.execute(handle,10);self.assertEqual(r['candidate_attempts'],1);self.assertEqual(r['repair_calls'],0);self.assertIsNone(r['final_approval']);self.assertNotEqual(r['status'],'HUMAN_REVIEW_REQUIRED');self.assertEqual(r['delivery']['status'],'NO_VERDICT');self.assertTrue((out/'last_candidate.ttl').exists());self.assertFalse(any(q['route'].startswith('review_final') for q in t.calls))
 def test_terminal_rejection_keeps_last_code_no_further_feedback(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.BAD_EXTRA)
   return previous.reply(q,'REJECT' if q['route'].startswith('review_final') else 'REVISE',True,prior='STILL_PRESENT')
  r,t,out=self.execute(handle);self.assertEqual(r['status'],'REJECT');self.assertEqual(r['last_candidate']['version'],2);self.assertEqual(r['candidate_attempts'],2);self.assertEqual(r['repair_calls'],1);self.assertEqual(t.calls[-1]['route'],'review_final_approval');self.assertEqual((out/'last_candidate.ttl').read_text(),base.BAD_EXTRA)
 def test_n_one_is_generation_and_final_assessment_only(self):
  def handle(q,i):return base.wrap(base.GOOD) if q['route']=='generation' else previous.reply(q)
  r,t,out=self.execute(handle,1);self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual([q['route'] for q in t.calls],['generation','review_final_approval']);self.assertFalse(r['early_reviewer_acceptance'])
 def test_mixed_technical_and_semantic_feedback_is_preserved(self):
  def checks(c,*a,**kw):return [finding(c,'TERM_KIND_ERROR','Synthetic technical issue',expected='Declared encoding',suggestion='Use declared encoding.')] if c.version==1 else []
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route']=='review':return previous.reply(q,'REVISE',True)
   if q['route'].endswith('repair'):
    self.assertEqual({f['category'] for f in q['payload']['current_findings']},{'TERM_KIND_ERROR','SOURCE_BACKED_LOGIC_ERROR'});return base.wrap(base.GOOD)
   return previous.reply(q)
  with patch('nltlv2.iterative.check',side_effect=checks):r,t,out=self.execute(handle)
  self.assertEqual(r['status'],'ACCEPTED',r)
 def test_retrieval_alias_changes_do_not_corrupt_feedback(self):
  def resolve(resolver,ctx,requests,rid):
   import copy
   resolver.rounds+=1;updated=copy.deepcopy(ctx);updated['schema_terms'].append(dict(iri='urn:synthetic:retrieved',localName='syntheticRetrieved',kind='DatatypeProperty'))
   event=dict(round=resolver.rounds,status='EVIDENCE_ADDED',novel=True,requests=requests,entries=[]);resolver.events.append(event);return updated,event
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route']=='review':return previous.reply(q,'REVISE',True,questions=True)
   if q['route'].endswith('repair'):
    self.assertTrue(q['payload']['evidence_identity_map']);return base.wrap(base.GOOD)
   return previous.reply(q,'HUMAN_REVIEW_REQUIRED',questions=True)
  from nltlv2.context_resolution import Resolver
  with patch.object(Resolver,'resolve',new=resolve):r,t,out=self.execute(handle)
  self.assertEqual(r['candidate_attempts'],2,r);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED');self.assertEqual(r['repair_calls'],1)
 def test_shared_initial_remains_exact(self):
  cfg=self.config(2);out=self.root/'outputs/pair';out.mkdir();t=base.LocalTransport(lambda q,i:base.wrap(base.GOOD) if q['route']=='generation' else previous.reply(q))
  with offline_network_guard():r=run_pair(self.p,cfg,t,out,'NOVEL-RULE')
  self.assertTrue(r['shared_start_equal']);self.assertTrue(r['initial_request_equal']);self.assertEqual(sum(q['route']=='generation' for q in t.calls),1)
 def test_failed_proposal_gets_bounded_correction_then_valid_feedback(self):
  state={'first':True}
  def routing(*args,**kw):
   if state['first']:
    state['first']=False;return dict(correctable=[],blocking=[dict(code='UNRESOLVED_PROPOSAL_MAPPING',path='$.issues[0].operands[0].property',reason='Synthetic unsupported proposal metadata')])
   return dict(correctable=[],blocking=[],route='VALID')
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route'] in ['review','review_format_retry']:return previous.reply(q,'REVISE',True)
   if q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return previous.reply(q)
  with patch('nltlv2.runner.review_proposal_routing',side_effect=routing):r,t,out=self.execute(handle)
  self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],2);self.assertEqual(sum(q['route']=='review_format_retry' for q in t.calls),1);self.assertEqual(r['repair_calls'],1)
 def test_uncertainty_feedback_is_not_a_confirmed_defect(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   if q['route']=='review':return previous.reply(q,'REVISE',questions=True)
   if q['route'].endswith('repair'):
    fs=q['payload']['current_findings'];self.assertTrue(fs);self.assertTrue(all(f['category']=='UNRESOLVED_CONTEXT' and f['confirmed'] is False for f in fs));self.assertEqual(q['payload']['previous_candidate'],base.GOOD);return base.wrap(base.GOOD)
   return previous.reply(q,'HUMAN_REVIEW_REQUIRED',questions=True)
  r,t,out=self.execute(handle);self.assertEqual(r['candidate_attempts'],2,r);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED')
