"""Generic scripted controls for two-field feedback; no regulatory gold/model calls."""
import copy,json,pathlib,unittest
from unittest.mock import patch
import test_general_pipeline as base
import test_binary_reviewer as binary
from nltlv2.core import finding,offline_network_guard
from nltlv2.runner import Runner
from nltlv2.hosted_pilot import run_pair
from nltlv2.requests import assert_integrity

def reply(decision='REVISE',feedback='Apply the supplied correction and preserve unaffected code.'):
 return json.dumps(dict(decision=decision,feedback=feedback))
class PlainFeedbackControls(unittest.TestCase):
 setUp=base.GeneralPipelineTests.setUp;tearDown=base.GeneralPipelineTests.tearDown;write=base.GeneralPipelineTests.write
 def config(self,n):
  cfg=binary.BinaryReviewControls.config(self,n);cfg.update(review_interface='plain_feedback_v1',packet_policy='revision_context_v1')
  root=pathlib.Path(__file__).resolve().parents[1]
  for name in ['plain_reviewer','plain_revision']:(self.root/f'prompts/{name}.txt').write_text((root/f'prompts/{name}.txt').read_text())
  return cfg
 execute=binary.BinaryReviewControls.execute
 def test_revision_contains_full_context_exact_code_and_feedback_without_id_arrays(self):
  feedback='Remove only the unsupported synthetic maximum count; preserve the boolean obligation.'
  def handle(q,i):
   if q['route']=='generation':
    self.assertEqual(json.loads(q['user'])['context']['examples'],[]);return base.wrap(base.BAD_EXTRA)
   if q['route']=='review':
    b=json.loads(q['user']);self.assertEqual(set(b['expected_response_schema']['properties']),{'decision','feedback'})
    self.assertNotIn('finding_aliases',b);self.assertNotIn('evidence_catalog',b);return reply(feedback=feedback)
   if q['route'].endswith('repair'):
    b=q['payload'];self.assertEqual(b['previous_candidate'],base.BAD_EXTRA);self.assertEqual(b['reviewer_feedback'],feedback)
    self.assertTrue({'source_documents','schema_terms','ontology_evidence','termOwners','modelPaths','quantityEncoding','admission'}<=set(b['context']))
    self.assertNotIn('examples',b['context']);self.assertNotIn('current_findings',b);self.assertNotIn('reviewer_diagnostics',b);self.assertNotIn('evidence_catalog',b)
    self.assertEqual(q['system'],(self.root/'prompts/plain_revision.txt').read_text());self.assertNotEqual(q['system'],(self.root/'prompts/generator.txt').read_text());return base.wrap(base.GOOD)
   self.assertEqual(json.loads(q['user'])['expected_response_schema']['properties']['decision']['enum'],['APPROVE','REJECT','HUMAN_REVIEW_REQUIRED']);return reply('APPROVE','No supported material defect remains in the supplied synthetic scope.')
  r,t,out=self.execute(handle,2);self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['repair_calls'],1);self.assertEqual(r['version'],'0.13.0');self.assertTrue(json.loads((out/'request_003_integrity.json').read_text())['reviewer_feedback_exact'])
 def test_exact_shared_initial_response_only_one_generation(self):
  cfg=self.config(5);out=self.root/'outputs/pair';out.mkdir();t=base.LocalTransport(lambda q,i:base.wrap(base.GOOD) if q['route']=='generation' else reply('ACCEPT','No material concern identified.'))
  with offline_network_guard():r=run_pair(self.p,cfg,t,out,'NOVEL-RULE')
  a=out/'Single-shot';b=out/'NLTL';self.assertEqual((a/'candidate_01.ttl').read_bytes(),(b/'candidate_01.ttl').read_bytes());self.assertEqual(sum(q['route']=='generation' for q in t.calls),1);self.assertEqual(r['nltl']['status'],'ACCEPTED')
 def test_invalid_review_corrected_on_same_candidate_without_code_call(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   if q['route']=='review':return '{bad JSON'
   self.assertEqual(q['route'],'review_format_retry');self.assertEqual(json.loads(q['user'])['candidate_version'],1);return reply('ACCEPT','No material concern.')
  r,t,out=self.execute(handle,5);self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['repair_calls'],0);self.assertEqual(r['candidate_attempts'],1);self.assertEqual(len(t.calls),3)
 def test_empty_feedback_cannot_authorize_revision(self):
  r,t,out=self.execute(lambda q,i:base.wrap(base.GOOD) if q['route']=='generation' else reply('REVISE',''),5)
  self.assertEqual(r['status'],'REVIEWER_FORMAT_FAILURE');self.assertEqual(r['repair_calls'],0);self.assertTrue((out/'last_candidate.ttl').exists())
 def test_extra_legacy_fields_rejected_without_manufacturing_findings(self):
  r,t,out=self.execute(lambda q,i:base.wrap(base.GOOD) if q['route']=='generation' else json.dumps(dict(decision='REVISE',feedback='Synthetic correction.',issues=[])),5)
  self.assertEqual(r['status'],'REVIEWER_FORMAT_FAILURE');self.assertEqual(r['repair_calls'],0);self.assertFalse((out/'latest_plain_review.json').exists())
 def test_technical_blocker_cannot_be_overridden_by_accept(self):
  bad=base.GOOD.replace('a sh:NodeShape;','a ;')
  r,t,out=self.execute(lambda q,i:base.wrap(bad) if q['route']=='generation' else reply('ACCEPT','Looks fine.'),5)
  self.assertEqual(r['status'],'REVIEWER_FORMAT_FAILURE');self.assertIsNone(r['accepted_version']);self.assertEqual(r['repair_calls'],0)
 def test_technical_error_log_reaches_reviewer_and_generator(self):
  bad=base.GOOD.replace('a sh:NodeShape;','a ;')
  def handle(q,i):
   if q['route']=='generation':return base.wrap(bad)
   if q['route']=='review':
    self.assertTrue(json.loads(q['user'])['technical_diagnostics']);return reply(feedback='Correct the exact supplied syntax/structure error only.')
   if q['route'].endswith('repair'):
    self.assertTrue(q['payload']['technical_diagnostics']);self.assertEqual(q['payload']['previous_candidate'],bad);return base.wrap(base.GOOD)
   return reply('APPROVE','The technical repair is complete; no material concern in the synthetic scope.')
  r,t,out=self.execute(handle,2);self.assertEqual(r['status'],'ACCEPTED',r)
 def test_changed_feedback_or_truncated_parent_fails_integrity(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   if q['route']=='review':return reply()
   if q['route'].endswith('repair'):
    for field,value,error in [('previous_candidate','short','TRUNCATED_PREVIOUS'),('reviewer_feedback','different','FEEDBACK_NOT_IDENTICAL')]:
     broken=copy.deepcopy(q);broken['payload'][field]=value;broken['user']=json.dumps(broken['payload'])
     with self.assertRaisesRegex(ValueError,error):assert_integrity(broken,latest,self.findings)
    return base.wrap(base.GOOD)
   return reply('APPROVE','No material concern.')
  # Capture actual current findings/parent at transport boundary.
  from nltlv2.core import Candidate
  cfg=self.config(2);out=self.root/'outputs/integrity';out.mkdir()
  class Capture(base.LocalTransport):
   def dispatch(transport,q,c=None,fs=None):
    nonlocal latest
    if c is not None:latest=c
    self.findings=fs
    return super().dispatch(q,c,fs)
  latest=None;t=Capture(handle)
  with offline_network_guard():r=Runner(self.p,cfg,t,out).run('NOVEL-RULE')
  self.assertEqual(r['status'],'ACCEPTED',r)
 def test_n_one_has_terminal_assessment_only(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   self.assertEqual(q['route'],'review_final_approval');return reply('APPROVE','No material concern within scope.')
  r,t,out=self.execute(handle,1);self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],1);self.assertEqual(r['repair_calls'],0)
 def test_final_rejection_has_no_post_cap_repair(self):
  r,t,out=self.execute(lambda q,i:base.wrap(base.BAD_EXTRA) if q['route']=='generation' else reply('REJECT','Line 2 adds an unsupported maximum count; the supplied synthetic source states no maximum.'),1)
  self.assertEqual(r['status'],'REJECT',r);self.assertEqual(r['repair_calls'],0);self.assertEqual(t.calls[-1]['route'],'review_final_approval');self.assertTrue((out/'last_candidate.ttl').exists())
 def test_malformed_final_is_unavailable_not_semantic_rejection(self):
  r,t,out=self.execute(lambda q,i:base.wrap(base.GOOD) if q['route']=='generation' else '{}',1)
  self.assertEqual(r['status'],'APPROVAL_UNAVAILABLE',r);self.assertEqual(r['repair_calls'],0);self.assertEqual(len(t.calls),3)
 def test_missing_information_is_retrieved_bounded_and_preserved_until_final(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return reply('HUMAN_REVIEW_REQUIRED' if q['route'].startswith('review_final') else 'REVISE','MISSING INFORMATION: An external synthetic parameter is not supplied; preserve current code without guessing.')
  r,t,out=self.execute(handle,3);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED',r);self.assertEqual(r['candidate_attempts'],3);self.assertEqual(r['repair_calls'],2)
  ledger=json.loads((out/'plain_material_context.json').read_text());self.assertTrue(any(q['status']=='STILL_UNRESOLVED' for q in ledger));self.assertLessEqual(len(json.loads((out/'retrieval_ledger.json').read_text())),2)
 def test_material_concern_needs_explicit_disposition_not_omission(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   if json.loads(q['user'])['candidate_version']==1:return reply('REVISE','MISSING INFORMATION: Synthetic parameter requires explanation.')
   return reply('ACCEPT','Looks fine now.')
  r,t,out=self.execute(handle,3);self.assertEqual(r['status'],'REVIEWER_FORMAT_FAILURE',r);self.assertEqual(r['candidate_attempts'],2);self.assertEqual(r['repair_calls'],1)
  self.assertTrue(any(q['status']=='STILL_UNRESOLVED' for q in json.loads((out/'plain_material_context.json').read_text())))
 def test_supported_material_disposition_is_recorded_as_model_judgment(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return reply('REVISE','Missing information: Is the synthetic boolean source complete?') if json.loads(q['user'])['candidate_version']==1 else reply('ACCEPT','Resolved information: The supplied synthetic source explicitly defines the complete boolean obligation and current code implements it.')
  r,t,out=self.execute(handle,3);self.assertEqual(r['status'],'ACCEPTED',r);ledger=json.loads((out/'plain_material_context.json').read_text());self.assertEqual(ledger[0]['status'],'MODEL_DISPOSITION_RECORDED');self.assertFalse(ledger[0]['disposition']['claim_level_citations_mechanically_verified'])
 def test_eight_candidates_use_same_revision_prompt_without_history_growth(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return reply('APPROVE' if q['route'].startswith('review_final') else 'REVISE','Review the current synthetic obligation; preserve unaffected code.')
  r,t,out=self.execute(handle,8);self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],8);self.assertEqual(r['repair_calls'],7)
  repairs=[q for q in t.calls if q['route'].endswith('repair')];self.assertEqual(len(set(q['system'] for q in repairs)),1);sizes=[len(q['user']) for q in repairs];self.assertLessEqual(max(sizes)-min(sizes),4,sizes)
  self.assertEqual(len(list(out.glob('candidate_*.ttl'))),8);self.assertFalse(any('candidate_history' in json.loads(q['user']) for q in repairs))
  self.packet_proof=dict(candidates=8,repair_characters=sizes,routes=[q['route'] for q in t.calls],same_revision_prompt=True,model_calls=0)

 def test_ten_candidate_cap_and_final_prompt_are_preserved(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   if q['route'].startswith('review_final'):
    self.assertEqual(q['system'],(self.root/'prompts/final_approver.txt').read_text());return reply('APPROVE','No supported material concern remains in the synthetic supplied scope.')
   return reply('REVISE','Synthetic current correction; preserve unaffected code.')
  r,t,out=self.execute(handle,10);self.assertEqual(r['candidate_attempts'],10,r);self.assertEqual(r['repair_calls'],9);self.assertEqual(t.calls[-1]['route'],'review_final_approval');self.assertLessEqual(len(t.calls),36)
 def test_closing_old_context_does_not_discard_new_missing_information(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   if json.loads(q['user'])['candidate_version']==1:return reply('REVISE','MISSING INFORMATION: First synthetic concern.')
   return reply('HUMAN_REVIEW_REQUIRED','RESOLVED INFORMATION: First synthetic concern is explained by supplied material.\nMISSING INFORMATION: A different synthetic material concern remains.')
  r,t,out=self.execute(handle,2);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED',r);ledger=json.loads((out/'plain_material_context.json').read_text());self.assertEqual([x['status'] for x in ledger],['MODEL_DISPOSITION_RECORDED','STILL_UNRESOLVED'])
 def test_final_approval_cannot_override_unresolved_material_context(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return reply('REVISE','MISSING INFORMATION: Synthetic material question.') if q['route']=='review' else reply('APPROVE','Execution succeeded.')
  r,t,out=self.execute(handle,2);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED',r);self.assertIsNone(r['accepted_version'])

 def test_missing_information_cannot_become_final_rejection(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   return reply('REJECT' if q['route']=='review_final_approval' else 'HUMAN_REVIEW_REQUIRED','MISSING INFORMATION: A synthetic material parameter is not supplied; human must check the declaration.')
  r,t,out=self.execute(handle,1);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED',r);self.assertEqual(r['repair_calls'],0);self.assertEqual(t.calls[-1]['route'],'review_final_approval_retry')
