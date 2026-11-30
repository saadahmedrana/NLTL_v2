"""Frozen-code verification with generic scripted controls; no live inference."""
from pathlib import Path
import copy,hashlib,json,shutil,unittest
from unittest.mock import patch
import test_plain_feedback as plain
import test_general_pipeline as base
from nltlv2.core import finding,offline_network_guard
from nltlv2.hosted_pilot import run_pair
H=Path(__file__).resolve().parent
case=plain.PlainFeedbackControls();case.setUp();proof={}
try:
 def checks(c,*a,**kw):
  return [finding(c,'TERM_KIND_ERROR','Synthetic assessable problem '+str(c.version),expected='Supplied synthetic representation',suggestion='Apply only the supplied synthetic correction.')] if c.version<5 else []
 def handler(q,i):
  if q['route']=='generation':return base.wrap(base.GOOD+'\n# candidate 1\n')
  if q['route']=='review':
   b=json.loads(q['user']);assert b['technical_diagnostics'];assert b['full_candidate'].endswith('# candidate '+str(b['candidate_version'])+'\n')
   return plain.reply('REVISE','Apply the supplied synthetic correction for candidate '+str(b['candidate_version'])+' and preserve unaffected code.')
  if q['route'].endswith('repair'):
   p=q['payload'];v=p['candidate_version'];assert p['previous_candidate']==base.GOOD+'\n# candidate '+str(v)+'\n'
   assert p['reviewer_feedback']=='Apply the supplied synthetic correction for candidate '+str(v)+' and preserve unaffected code.'
   assert p['technical_diagnostics'] and 'unresolved_material_context' in p
   assert {'source_documents','schema_terms','ontology_evidence','admission','scope'}<=set(p['context'])
   return base.wrap(base.GOOD+'\n# candidate '+str(v+1)+'\n')
  assert q['route']=='review_final_approval';assert json.loads(q['user'])['candidate_version']==5
  return plain.reply('APPROVE','No supported material concern remains in the supplied synthetic scope.')
 with patch('nltlv2.iterative.check',side_effect=checks):result,transport,out=case.execute(handler,5)
 assert result['status']=='ACCEPTED' and result['candidate_attempts']==5 and result['repair_calls']==4
 assert len(list(out.glob('candidate_*.ttl')))==5 and len(list(out.glob('technical_*.json')))==5 and len(list(out.glob('diff_*.patch')))==4
 routes=[q['route'] for q in transport.calls];assert routes.count('review')==4 and routes[-1]=='review_final_approval'
 dest=H/'n5_scripted_proof';shutil.copytree(out,dest)
 proof['n5_loop']=dict(status=result['status'],candidates=5,revisions=4,routes=routes,all_candidates_saved=True,assessable_errors_reach_reviewer=True,complete_code_exact_feedback_diagnostics_concerns_verified=True,final_only_at_cap=True,no_post_cap_repair=True)
finally:case.tearDown()
case=plain.PlainFeedbackControls();case.setUp()
try:
 cfg=case.config(5);out=case.root/'outputs/pair';out.mkdir();transport=base.LocalTransport(lambda q,i:base.wrap(base.GOOD) if q['route']=='generation' else plain.reply('ACCEPT','No material concern within supplied synthetic scope.'))
 with offline_network_guard():result=run_pair(case.p,cfg,transport,out,'NOVEL-RULE')
 assert result['shared_start_equal'] and result['shared_raw_equal'] and result['initial_request_equal'] and result['physical_initial_generations']==1
 assert [q['route'] for q in transport.calls]==['generation','review'] and result['nltl']['early_reviewer_acceptance']
 proof['shared_start_and_early_stop']=dict(exact_candidate_bytes=True,exact_raw_response=True,exact_initial_request=True,physical_initial_generations=1,early_stop_candidates=1,no_terminal_call_after_early_acceptance=True)
finally:case.tearDown()
# Existing controls cover malformed responses, missing context and all final decisions.
selected=['test_changed_feedback_or_truncated_parent_fails_integrity','test_missing_information_is_retrieved_bounded_and_preserved_until_final','test_material_concern_needs_explicit_disposition_not_omission','test_final_approval_cannot_override_unresolved_material_context','test_technical_blocker_cannot_be_overridden_by_accept','test_final_rejection_has_no_post_cap_repair','test_malformed_final_is_unavailable_not_semantic_rejection','test_missing_information_cannot_become_final_rejection']
suite=unittest.TestSuite(plain.PlainFeedbackControls(name) for name in selected);r=unittest.TextTestRunner(verbosity=1).run(suite)
if not r.wasSuccessful():raise SystemExit(1)
proof.update(additional_controls=selected,real_model_calls=0,validation_on_research_cases=0)
(H/'routing_verification.json').write_text(json.dumps(proof,indent=2)+'\n');print('All requested frozen-routing controls passed; no model calls.')
