"""Verified diagnostic references, not model-authored technical citations/ranges."""
import json,unittest
from unittest.mock import patch
import test_general_pipeline as base
import test_iterative_workflow as old
import test_binary_reviewer as binary
from nltlv2.core import finding

def response(q,assessment='REVISE',*,technical=True,regulatory=False,invalid=None,questions=False):
 raw=json.loads(old.reply(q,assessment,questions=questions));b=json.loads(q['user'])
 if technical:
  options=b['technical_finding_options'];raw['issues']=[dict(kind='TECHNICAL',finding=o['id'],description='Observed technical finding: '+o['message'],**({'suggestion':'Correct the exact reported diagnostic and preserve unaffected obligations.'} if q['route'] not in ['review_final_approval','review_final_approval_retry'] else {})) for o in options]
 if regulatory:
  source=next(e['evidence_id'] for e in b['evidence_catalog']['entries'] if e['kind']=='SOURCE');raw['issues']=[dict(kind='REGULATORY',description='The synthetic source obligation is not fully represented.',evidence=[source],location=dict(start=1,end=len(b['full_candidate'].splitlines()),unit='lines'),**({'suggestion':'Represent the supplied synthetic source without adding restrictions.'} if not q['route'].startswith('review_final') else {}))]
 if invalid=='finding':raw['issues'][0]['finding']='F99999'
 if invalid=='evidence':raw['issues'][0]['evidence']=['copied diagnostic sentence']
 if invalid=='location':raw['issues'][0]['location']=dict(start=1,end=1,unit='characters')
 return json.dumps(raw)

class DiagnosticInterfaceControls(unittest.TestCase):
 setUp=base.GeneralPipelineTests.setUp;tearDown=base.GeneralPipelineTests.tearDown;write=base.GeneralPipelineTests.write
 def config(self,n):
  cfg=binary.BinaryReviewControls.config(self,n);cfg['review_interface']='diagnostic_refs_v1';return cfg
 execute=binary.BinaryReviewControls.execute
 def test_confirmed_technical_error_has_no_model_authored_location_or_evidence(self):
  bad=base.GOOD.replace('a sh:NodeShape;','a ;')
  def handle(q,i):
   if q['route']=='generation':return base.wrap(bad)
   if q['route'].endswith('repair'):
    self.assertEqual(q['payload']['previous_candidate'],bad);self.assertTrue(any(f['assessment']=='CORROBORATED_MODEL_CLAIM' for f in q['payload']['current_findings']));return base.wrap(base.GOOD)
   if q['route']=='review':
    self.assertTrue(json.loads(q['user'])['technical_finding_options']);return response(q)
   return response(q,'APPROVE',technical=False)
  r,t,out=self.execute(handle);self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],2);self.assertEqual(r['repair_calls'],1)
 def test_unknown_finding_is_not_accepted_and_correction_is_bounded(self):
  bad=base.GOOD.replace('a sh:NodeShape;','a ;')
  def handle(q,i):return base.wrap(bad) if q['route']=='generation' else response(q,invalid='finding')
  r,t,out=self.execute(handle);self.assertEqual(r['repair_calls'],0);self.assertEqual(r['status'],'REVIEWER_FORMAT_FAILURE');self.assertEqual(len(t.calls),3)
 def test_regulatory_issue_keeps_source_evidence_and_line_location(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route']=='review':return response(q,technical=False,regulatory=True)
   if q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return response(q,'APPROVE',technical=False)
  r,t,out=self.execute(handle);self.assertEqual(r['status'],'ACCEPTED',r)
 def test_diagnostic_sentence_cannot_replace_source_id(self):
  def handle(q,i):return base.wrap(base.BAD_EXTRA) if q['route']=='generation' else response(q,technical=False,regulatory=True,invalid='evidence')
  r,t,out=self.execute(handle);self.assertEqual(r['repair_calls'],0);self.assertEqual(r['status'],'REVIEWER_FORMAT_FAILURE')
 def test_character_ranges_are_rejected_for_regulatory_issues(self):
  def handle(q,i):return base.wrap(base.BAD_EXTRA) if q['route']=='generation' else response(q,technical=False,regulatory=True,invalid='location')
  r,t,out=self.execute(handle);self.assertEqual(r['repair_calls'],0);self.assertEqual(r['status'],'REVIEWER_FORMAT_FAILURE')
 def test_final_technical_rejection_uses_known_error_without_suggestions(self):
  bad=base.GOOD.replace('a sh:NodeShape;','a ;')
  def handle(q,i):return base.wrap(bad) if q['route']=='generation' else response(q,'REJECT')
  r,t,out=self.execute(handle,1);self.assertEqual(r['status'],'REJECT',r);self.assertEqual(r['candidate_attempts'],1);self.assertEqual(r['final_approval']['assessment'],'REJECT');self.assertEqual(t.calls[-1]['route'],'review_final_approval')
 def test_warning_is_not_a_confirmed_technical_error_reference(self):
  def checks(c,*a,**k):return [finding(c,'UNRESOLVED_CONTEXT','Synthetic unsupported analysis',confirmed=False,expected='Resolve evidence',suggestion='Keep uncertainty explicit.')]
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   self.assertEqual(json.loads(q['user'])['technical_finding_options'],[]);return response(q,'HUMAN_REVIEW_REQUIRED' if q['route'].startswith('review_final') else 'REVISE',technical=False,questions=True)
  with patch('nltlv2.iterative.check',side_effect=checks):r,t,out=self.execute(handle,1)
  self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED')
 def test_three_candidates_recheck_each_and_last_is_decision_only(self):
  codes=[base.GOOD+'\n# synthetic candidate '+str(i)+'\n' for i in [1,2,3]]
  def checks(c,*a,**kw):return [finding(c,'SHACL_STRUCTURE_ERROR' if c.version==1 else 'TERM_KIND_ERROR','Synthetic attributable technical error '+str(c.version),expected='Declared syntax and representation',suggestion='Correct exactly this supplied diagnostic.')] if c.version<3 else []
  def handle(q,i):
   if q['route']=='generation':return base.wrap(codes[0])
   if q['route'].endswith('repair'):
    self.assertEqual(q['payload']['previous_candidate'],codes[q['payload']['candidate_version']-1]);return base.wrap(codes[q['payload']['candidate_version']])
   if q['route']=='review':return response(q)
   return response(q,'APPROVE',technical=False)
  with patch('nltlv2.iterative.check',side_effect=checks):r,t,out=self.execute(handle,3)
  self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],3);self.assertEqual(r['repair_calls'],2);self.assertEqual(sum(q['route']=='review' for q in t.calls),2);self.assertEqual(t.calls[-1]['route'],'review_final_approval')
