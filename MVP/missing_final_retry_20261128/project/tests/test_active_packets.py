"""Generic active-state controls; no regulatory answer fixtures or live models."""
import copy,json,unittest
from unittest.mock import patch
import test_general_pipeline as base
import test_binary_reviewer as binary
import test_source_selector_review as source
from nltlv2.core import Candidate,finding,digest
from nltlv2.evidence import evidence_catalog,probe_summary
from nltlv2.requests import repair_request,assert_integrity
from nltlv2.active_packets import active_questions,prior_issues

class ActivePacketControls(unittest.TestCase):
 setUp=base.GeneralPipelineTests.setUp;tearDown=base.GeneralPipelineTests.tearDown;write=base.GeneralPipelineTests.write
 def config(self,n):
  cfg=source.SourceSelectorControls.config(self,n);cfg['packet_policy']='active_findings_v1';return cfg
 execute=binary.BinaryReviewControls.execute
 def test_eight_candidates_keep_current_feedback_without_history_growth(self):
  repairs=[];reviews=[]
  def checks(c,*a,**kw):return [finding(c,'TERM_KIND_ERROR','Synthetic current problem '+str(c.version),expected='Declared synthetic representation',suggestion='Correct only this current problem.',check_id='problem-'+str(c.version))]
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   if q['route'].endswith('repair'):
    b=q['payload'];repairs.append(copy.deepcopy(b));v=b['candidate_version']
    self.assertEqual(b['previous_candidate'],base.GOOD);self.assertNotIn('technical_findings',b['execution_probe'])
    self.assertEqual(b['packet_policy'],'active_findings_v1');self.assertNotIn('candidate_history',json.dumps(b))
    self.assertTrue(any(f['message']=='Synthetic current problem '+str(v) for f in b['current_findings']))
    self.assertFalse(any(f['message']=='Synthetic current problem '+str(v-1) for f in b['current_findings']))
    return base.wrap(base.GOOD)
   reviews.append(json.loads(q['user']));return source.reply(q,'REJECT' if q['route'].startswith('review_final') else 'REVISE',technical=True)
  with patch('nltlv2.iterative.check',side_effect=checks):r,t,out=self.execute(handle,8)
  self.assertEqual(r['candidate_attempts'],8,r);self.assertEqual(r['repair_calls'],7);self.assertEqual(r['status'],'REJECT',r)
  self.assertEqual(sum(x['route']=='review' for x in t.calls),7);self.assertEqual(t.calls[-1]['route'],'review_final_approval')
  sizes=[len(json.dumps(b)) for b in repairs];self.assertLess(max(sizes)-min(sizes),128,sizes)
  self.packet_proof=dict(candidate_limit=8,actual_candidates=r['candidate_attempts'],repair_packet_characters=sizes,review_packet_characters=[len(json.dumps(b)) for b in reviews],routes=[q['route'] for q in t.calls],final_status=r['status'],historical_candidates_saved=len(list(out.glob('candidate_*.ttl'))),model_calls=0)
  self.assertTrue(all('candidate_history' not in b['unresolved_history'] for b in reviews))
  self.assertEqual(len(json.loads((out/'history.json').read_text())),8)
  self.assertEqual(len(list(out.glob('technical_*.json'))),8)
  self.assertTrue(all(len(b['reviewer_diagnostics'])==1 for b in repairs))
  self.assertEqual((out/'candidate_01.ttl').read_bytes(),(out/'last_candidate.ttl').read_bytes())
 def context(self):
  self.config(2)
  from nltlv2.schema import Schema
  return Schema(self.p).context('NOVEL-RULE')
 def test_unrelated_catalog_expansion_does_not_enter_repair(self):
  context=self.context();c=Candidate(1,base.GOOD,'');f=finding(c,'PARSE_ERROR','Synthetic parse failure',expected='Valid syntax',suggestion='Correct supplied parser failure.')
  first=repair_request(self.p,context,c,[f],focused=True)
  expanded=copy.deepcopy(context);expanded['schema_terms'] += [dict(iri='urn:unrelated:'+str(i),localName='unrelated'+str(i),kind='DatatypeProperty') for i in range(100)]
  expanded['source_documents'].append(dict(file='retained/unrelated.txt',text='UNRELATED EVIDENCE '*1000,sha256='synthetic'))
  later=repair_request(self.p,expanded,c,[f],focused=True)
  self.assertEqual(first['payload']['evidence_catalog'],later['payload']['evidence_catalog'])
  self.assertNotIn('UNRELATED EVIDENCE',later['user']);self.assertNotIn('urn:unrelated',later['user'])
 def test_exact_referenced_source_and_schema_retained_and_raw_review_shared_once(self):
  ctx=self.context();c=Candidate(1,base.GOOD,'');catalog=evidence_catalog(ctx);entries=[next(e for e in catalog['entries'] if e['kind']==k) for k in ['SOURCE','SCHEMA_TEXT']]
  refs=[dict(evidence_id=e['evidence_id'],evidence_sha256=e['evidence_sha256'],kind=e['kind'],start=0,end=len(e['text']),text_sha256=digest(e['text']),text=e['text']) for e in entries]
  fs=[finding(c,'SOURCE_BACKED_LOGIC_ERROR','Synthetic correction '+str(i),expected='Synthetic obligation',evidence=json.dumps(dict(resolved_evidence=refs)),suggestion='Apply only supported correction.',confirmed=False,diagnostic='EXACT RAW REVIEW',assessment='MODEL_INTERPRETATION') for i in range(2)]
  q=repair_request(self.p,ctx,c,fs,focused=True);body=q['payload'];self.assertEqual(list(body['reviewer_diagnostics'].values()),['EXACT RAW REVIEW'])
  self.assertEqual(sum(e['kind']=='SOURCE' for e in body['evidence_catalog']['entries']),1)
  for e in entries:self.assertEqual(next(x for x in body['evidence_catalog']['entries'] if x['evidence_id']==e['evidence_id'])['text'],e['text'])
  assert_integrity(q,c,fs)
  body['reviewer_diagnostics'][digest('EXACT RAW REVIEW')]='ALTERED';q['user']=json.dumps(body)
  with self.assertRaisesRegex(ValueError,'DIAGNOSTIC_INTEGRITY'):assert_integrity(q,c,fs)
 def test_current_blocker_cannot_be_dropped(self):
  ctx=self.context();c=Candidate(1,base.GOOD,'');fs=[finding(c,'PARSE_ERROR',x,expected='Syntax',suggestion='Correct this error.') for x in ['First','Second']]
  q=repair_request(self.p,ctx,c,fs,focused=True);q['payload']['current_findings'].pop();q['user']=json.dumps(q['payload'])
  with self.assertRaisesRegex(ValueError,'FEEDBACK_NOT_IDENTICAL'):assert_integrity(q,c,fs)
 def test_resolved_history_is_excluded_and_unresolved_support_remains(self):
  ctx=self.context();catalog=evidence_catalog(ctx);e=next(x for x in catalog['entries'] if x['kind']=='SOURCE')
  prior=[dict(issue_id='unresolved',last_seen_version=1,last_seen_sha256='old',finding=dict(category='SOURCE_BACKED_LOGIC_ERROR',message='Still open',evidence=json.dumps(dict(resolved_evidence=[dict(evidence_sha256=e['evidence_sha256'],text=e['text'],start=0,end=len(e['text']))]))))]
  compact=prior_issues(prior,catalog);self.assertEqual(compact[0]['finding']['supporting_evidence'][0]['reference'],e['evidence_id']);self.assertNotIn('text',compact[0]['finding']['supporting_evidence'][0])
 def test_question_is_not_resolved_by_packet_compaction(self):
  q=dict(id='Q1',missing='Synthetic unresolved input',why='Material to correction',supporting_evidence=[],retrieval_attempts=[dict(round=i,status='NO_NEW_EVIDENCE') for i in range(8)])
  result=active_questions([q]);self.assertEqual(result[0]['missing'],q['missing']);self.assertEqual(result[0]['retrieval_summary']['attempts'],8);self.assertNotIn('retrieval_attempts',result[0]);self.assertEqual(len(q['retrieval_attempts']),8)
 def test_resolved_semantic_issue_leaves_next_repair_and_terminal_packet(self):
  def checks(c,*a,**kw):return [finding(c,'TERM_KIND_ERROR','New current synthetic technical error',expected='Declared datatype',suggestion='Correct only the current technical issue.')] if c.version==2 else []
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route'].endswith('repair'):
    b=q['payload']
    if b['candidate_version']==2:
     self.assertFalse(any(f['category']=='SOURCE_BACKED_LOGIC_ERROR' for f in b['current_findings']))
     self.assertEqual(b['previous_candidate'],base.GOOD)
    return base.wrap(base.GOOD)
   if q['route']=='review':return source.reply(q,regulatory=json.loads(q['user'])['candidate_version']==1,technical=json.loads(q['user'])['candidate_version']==2)
   self.assertEqual(json.loads(q['user'])['prior_issues'],[])
   return source.reply(q,'APPROVE')
  with patch('nltlv2.iterative.check',side_effect=checks):r,t,out=self.execute(handle,3)
  self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],3)
  self.assertTrue(r['history'][0]['review']['issues'])
  self.assertTrue(any(x['state']=='RESOLVED' for x in r['history'][1]['changes']['details']))
 def test_resolved_issue_stays_closed_until_current_evidence_reports_regression(self):
  from nltlv2.tracking import Tracker
  tracker=Tracker();cs=[Candidate(i,base.GOOD,'') for i in range(1,5)]
  def f(c):return finding(c,'SOURCE_BACKED_LOGIC_ERROR','Synthetic supported interpretation',expected='Represent source obligation',suggestion='Targeted correction.',confirmed=False,assessment='MODEL_INTERPRETATION',obligation_id='stable-issue')
  tracker.observe(cs[0],[f(cs[0])])
  tracker.observe(cs[1],[],review=dict(reconciliations=[dict(issue_id='stable-issue',state='RESOLVED')]))
  tracker.observe(cs[2],[],review=None)
  self.assertEqual(tracker.prior_semantic_issues(),[])
  changes,_=tracker.observe(cs[3],[f(cs[3])]);self.assertEqual(changes['regressed'],[f(cs[3]).key]);self.assertEqual(len(tracker.prior_semantic_issues()),1)
 def test_eight_uncertainty_iterations_keep_questions_then_terminal_human(self):
  # Use existing generic protocol helper for genuinely unresolved information.
  import test_iterative_workflow as old
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return old.reply(q,'HUMAN_REVIEW_REQUIRED' if q['route'].startswith('review_final') else 'REVISE',questions=True)
  r,t,out=self.execute(handle,8);self.assertEqual(r['candidate_attempts'],8,r);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED',r);self.assertTrue(r['context_questions'])
  bodies=[json.loads(q['user']) for q in t.calls if q['route']=='review'];self.assertTrue(all('context_questions' not in b['unresolved_history'] for b in bodies))
  self.assertTrue(json.loads(t.calls[-1]['user'])['prior_context_questions'])
