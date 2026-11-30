"""Generic scripted routing controls. No regulatory answer profiles or network."""
import copy,json,pathlib,unittest
from unittest.mock import patch
import test_general_pipeline as base
from nltlv2.core import finding,digest,offline_network_guard
from nltlv2.runner import Runner
from nltlv2.hosted_pilot import run_pair
from nltlv2.iterative import MAX_CALLS


def reply(request,assessment='APPROVE',issue=False,kind='REGULATORY',questions=False,prior='RESOLVED'):
 b=json.loads(request['user']);props=b['expected_response_schema']['properties'];source=next(e['evidence_id'] for e in b['evidence_catalog']['entries'] if e['kind']=='SOURCE');schema=next(e['evidence_id'] for e in b['evidence_catalog']['entries'] if e['kind']=='SCHEMA_TEXT')
 raw=dict(assessment=assessment,issues=[],questions=[])
 if issue:
  raw['issues']=[dict(kind=kind,description='The synthetic boolean obligation is not represented by this candidate.',evidence=[source if kind=='REGULATORY' else schema],location=dict(start=0,end=len(b['full_candidate']),unit='characters'),suggestion='Represent the supplied synthetic boolean obligation while preserving all other constraints.')]
 if issue and 'suggestion' not in props['issues']['items']['properties']:raw['issues'][0].pop('suggestion')
 if questions:raw['questions']=[dict(missing='Is the synthetic source complete for the supplied obligation?',why='The missing source could change the synthetic constraint.',kind='source')]
 if 'change_review' in props:raw['change_review']=[dict(id=x['id'],disposition='SUPPORTED',reason='The synthetic source supports retaining the represented boolean obligation.',evidence=[source]) for x in b['change_manifest']['changes']]
 if 'gap_review' in props:raw['gap_review']=[dict(id=x['id'],material=False,why='The complete synthetic obligation is supplied.') for x in b['retrieval_gaps']]
 if 'question_review' in props:raw['question_review']=[dict(id=x['id'],disposition='STILL_UNRESOLVED' if questions else 'RESOLVED',why='The synthetic source explains the obligation.' if not questions else 'The complete synthetic source remains missing.',evidence=[source]) for x in b['prior_context_questions']]
 if 'issue_review' in props:raw['issue_review']=[dict(id=x['id'],disposition=prior,why='Assessed against the supplied synthetic source and full current candidate.',evidence=[source]) for x in b['prior_issues']]
 return json.dumps(raw)

class IterativeControls(unittest.TestCase):
 setUp=base.GeneralPipelineTests.setUp
 tearDown=base.GeneralPipelineTests.tearDown
 write=base.GeneralPipelineTests.write
 def config(self,n=10):
  base.software_admission(self)
  (self.root/'prompts/final_approver.txt').write_text((pathlib.Path(__file__).resolve().parents[1]/'prompts/final_approver.txt').read_text())
  return dict(workflow='iterative_v1',method='NLTL',model='SCRIPTED-OFFLINE',maximum_candidate_attempts=n,semantic_review=True,generation_max_tokens=16000,review_max_tokens=16000,review_format_retries=1,review_max_issues=12,review_contract_version=4,admission_file='data/admissions/software.json',continuation=dict(max_provider_calls=36))
 def execute(self,handler,n=10):
  cfg=self.config(n);out=self.root/'outputs'/'iterative';out.mkdir();transport=base.LocalTransport(handler)
  with offline_network_guard():result=Runner(self.p,cfg,transport,out).run('NOVEL-RULE')
  return result,transport,out
 def test_approve_early_and_final_role(self):
  def handle(q,i):return base.wrap(base.GOOD) if q['route']=='generation' else reply(q)
  r,t,out=self.execute(handle)
  self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],1);self.assertEqual([q['route'] for q in t.calls],['generation','review','review_final_approval']);self.assertEqual(t.calls[-1]['system'],(self.root/'prompts/final_approver.txt').read_text());self.assertEqual((out/'last_candidate.ttl').read_text(),base.GOOD)
 def test_shared_initial_exact_and_only_one_generation(self):
  cfg=self.config();out=self.root/'outputs'/'pair';out.mkdir();t=base.LocalTransport(lambda q,i:base.wrap(base.GOOD) if q['route']=='generation' else reply(q))
  with offline_network_guard():r=run_pair(self.p,cfg,t,out,'NOVEL-RULE')
  self.assertTrue(r['shared_start_equal']);self.assertTrue(r['shared_raw_equal']);self.assertEqual(sum(q['route']=='generation' for q in t.calls),1);self.assertEqual((out/'Single-shot/candidate_01.ttl').read_bytes(),(out/'NLTL/candidate_01.ttl').read_bytes())
 def test_technical_followed_by_another_technical_problem(self):
  codes=[base.GOOD+'\n# candidate '+str(i)+'\n' for i in range(1,4)]
  def checks(c,*a,**k):return [finding(c,'TERM_KIND_ERROR','Synthetic technical defect '+str(c.version),expected='Declared boolean encoding',evidence='Generic synthetic schema',suggestion='Use the declared boolean representation.')] if c.version<3 else []
  def handle(q,i):
   if q['route']=='generation':return base.wrap(codes[0])
   if q['route'].endswith('repair'):return base.wrap(codes[q['payload']['candidate_version']])
   return reply(q)
  with patch('nltlv2.iterative.check',side_effect=checks):r,t,out=self.execute(handle)
  self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],3);self.assertEqual(sum(q['route']=='review' for q in t.calls),3);self.assertEqual([q['payload']['previous_candidate'] for q in t.calls if q['route'].endswith('repair')],codes[:2]);self.assertEqual(json.loads((out/'candidate_03.json').read_text())['parent_sha256'],digest(codes[1]))
 def test_mixed_feedback_same_generator_and_latest_code(self):
  def checks(c,*a,**k):return [finding(c,'TERM_KIND_ERROR','Synthetic technical error',expected='Declared representation',suggestion='Correct representation.')] if c.version==1 else []
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route'].endswith('repair'):
    self.assertEqual({f['category'] for f in q['payload']['current_findings']},{'TERM_KIND_ERROR','SOURCE_BACKED_LOGIC_ERROR'});self.assertEqual(q['model'],'SCRIPTED-OFFLINE');self.assertEqual(q['payload']['previous_candidate'],base.BAD_EXTRA);return base.wrap(base.GOOD)
   b=json.loads(q['user']);return reply(q,'REJECT',True) if b['candidate_version']==1 else reply(q)
  with patch('nltlv2.iterative.check',side_effect=checks):r,t,out=self.execute(handle)
  self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['repair_counts']['mixed'],1)
 def test_invalid_reviews_never_authorize_repairs(self):
  def handle(q,i):return base.wrap(base.GOOD) if q['route']=='generation' else '{}'
  r,t,out=self.execute(handle);self.assertEqual(r['repair_calls'],0);self.assertEqual(r['final_approval']['status'],'APPROVAL_UNAVAILABLE');self.assertEqual(r['delivery']['status'],'NO_VERDICT');self.assertEqual(r['candidate_attempts'],1);self.assertEqual(len(t.calls),5)
 def test_questions_stop_after_bounded_retrieval(self):
  def handle(q,i):return base.wrap(base.GOOD) if q['route']=='generation' else reply(q,'HUMAN_REVIEW_REQUIRED',questions=True)
  r,t,out=self.execute(handle);self.assertEqual(r['repair_calls'],0);self.assertNotEqual(r['status'],'ACCEPTED',r);self.assertTrue(r['context_questions']);self.assertLessEqual(sum(q['route']=='review' for q in t.calls),3);self.assertLessEqual(len(t.calls),9)
 def test_ten_candidates_nine_revisions_no_extra_after_final_reject(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route'].endswith('repair'):return base.wrap(base.BAD_EXTRA+'\n# revision '+str(q['payload']['candidate_version'])+'\n')
   return reply(q,'REJECT',True,prior='STILL_PRESENT')
  r,t,out=self.execute(handle);self.assertEqual(r['candidate_attempts'],10,r);self.assertEqual(r['repair_calls'],9);self.assertEqual(r['stop_reason'],'FINAL_CANDIDATE_REACHED');self.assertEqual(r['final_approval']['status'],'REJECT');self.assertEqual(t.calls[-1]['route'],'review_final_approval');self.assertLessEqual(len(t.calls),36)
 def test_all_review_corrections_do_not_consume_candidate_allowance(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route'].endswith('repair'):return base.wrap(base.BAD_EXTRA+'\n# revision '+str(q['payload']['candidate_version'])+'\n')
   if q['route'] in ['review','review_final_approval']:return '{}'
   return reply(q,'REJECT',True,prior='STILL_PRESENT')
  r,t,out=self.execute(handle);self.assertEqual(r['candidate_attempts'],10,r);self.assertEqual(r['repair_calls'],9);self.assertEqual(len(t.calls),30);self.assertEqual(r['final_approval']['status'],'REJECT')
 def test_malformed_candidate_still_reviewed_with_parser_diagnostics(self):
  bad=base.GOOD.replace('a sh:NodeShape;','a ;')
  def handle(q,i):
   if q['route']=='generation':return base.wrap(bad)
   if q['route'].endswith('repair'):return base.wrap(base.GOOD)
   b=json.loads(q['user'])
   if b['candidate_version']==1:
    self.assertEqual(b['analysis_availability']['turtle_parse'],'FAILED');self.assertEqual(b['analysis_availability']['sparql_analysis'],'UNAVAILABLE_PARSE_ERROR');self.assertTrue(any(x['category']=='PARSE_ERROR' and x['diagnostic'] for x in b['findings']));self.assertEqual(b['full_candidate'],bad)
   return reply(q)
  r,t,out=self.execute(handle);self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],2)
 def test_final_approve_cannot_override_technical_error(self):
  def checks(c,*a,**k):return [finding(c,'TERM_KIND_ERROR','Synthetic error',expected='Declared representation',suggestion='Correct representation.')]
  def handle(q,i):return base.wrap(base.GOOD) if q['route']=='generation' else reply(q)
  with patch('nltlv2.iterative.check',side_effect=checks):r,t,out=self.execute(handle,n=1)
  self.assertEqual(r['delivery']['status'],'NO_VERDICT',r);self.assertEqual(r['final_approval']['status'],'TECHNICALLY_BLOCKED');self.assertIsNotNone(r['last_candidate'])
 def test_final_truncation_is_unavailable_not_rejection(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   if q['route'].startswith('review_final'):return dict(text='{}',status='incomplete',finish_reason='max_output_tokens')
   return reply(q)
  r,t,out=self.execute(handle);self.assertEqual(r['final_approval']['status'],'APPROVAL_UNAVAILABLE');self.assertEqual(r['delivery']['status'],'NO_VERDICT');self.assertEqual(r['repair_calls'],0)
 def test_context_failure_preserves_actual_last_candidate(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   raise RuntimeError('MODEL_CONTEXT_TOKEN_LIMIT_EXCEEDED_NO_TRUNCATION')
  r,t,out=self.execute(handle);self.assertEqual(r['status'],'CAPACITY_STOP',r);self.assertIsNotNone(r['last_candidate']);self.assertEqual(r['final_approval']['status'],'APPROVAL_UNAVAILABLE');self.assertEqual(r['delivery']['status'],'NO_VERDICT')
 def test_prior_issue_cannot_disappear_without_supported_disposition(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route'].endswith('repair'):return base.wrap(base.GOOD)
   b=json.loads(q['user'])
   if b['candidate_version']==1:return reply(q,'REJECT',True)
   raw=json.loads(reply(q));raw.pop('issue_review',None);return json.dumps(raw)
  r,t,out=self.execute(handle);self.assertEqual(r['candidate_attempts'],2);self.assertEqual(r['delivery']['status'],'NO_VERDICT');self.assertEqual(r['final_approval']['status'],'APPROVAL_UNAVAILABLE')
 def test_call_cap_obsolete_quota_and_candidate_configuration_rejected(self):
  cfg=self.config();out=self.root/'outputs'/'bad';out.mkdir();transport=base.LocalTransport(lambda q,i:'')
  for change in [dict(maximum_candidate_attempts=11),dict(continuation={'max_provider_calls':11}),dict(repair_limits={'technical':1,'semantic':1,'total':2})]:
   with self.assertRaises(ValueError):Runner(self.p,dict(cfg,**change),transport,out)
 def test_no_attempt_pressure_in_ordinary_prompts(self):
  for name in ['generator','reviewer','repair']:
   text=(self.root/f'prompts/{name}.txt').read_text().lower()
   self.assertNotIn('remaining attempts',text);self.assertNotIn('last attempt',text);self.assertNotIn('final iteration',text)

 def test_full_36_call_budget_with_two_retrieval_followups(self):
  state={'reviews':0,'retrievals':0}
  def resolve(resolver,context,requests,rid):
   state['retrievals']+=1;resolver.rounds+=1
   self.assertLessEqual(state['retrievals'],2)
   event=dict(status='EVIDENCE_ADDED',novel=True,round=resolver.rounds,requests=requests,entries=[])
   resolver.events.append(event);return context,event
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route'].endswith('repair'):return base.wrap(base.BAD_EXTRA)
   if q['route'] in ['review','review_final_approval']:return '{}'
   if q['route']=='review_format_retry':
    state['reviews']+=1
    if state['reviews']<=2:return reply(q,'HUMAN_REVIEW_REQUIRED',questions=True)
   return reply(q,'REJECT',True,prior='STILL_PRESENT')
  from nltlv2.context_resolution import Resolver
  with patch.object(Resolver,'resolve',new=resolve):r,t,out=self.execute(handle)
  self.assertEqual(r['candidate_attempts'],10,r);self.assertEqual(r['repair_calls'],9);self.assertEqual(state['reviews'],11);self.assertEqual(len(t.calls),34);self.assertEqual(r['final_approval']['status'],'REJECT')
 def test_actual_hosted_boundary_preflights_all_roles_without_http(self):
  from nltlv2.transport import HostedResponsesTransport,HOSTED_MODEL
  from unittest.mock import Mock
  cfg=self.config();cfg['model']=HOSTED_MODEL;cfg['network_enabled']=True
  out=self.root/'outputs'/'hosted';out.mkdir();env=self.root/'fake.env';env.write_text('AALTO_AI_API_KEY=SYNTHETIC_ONLY\n')
  def http(*a,**kw):
   payload=json.loads(kw['data']);self.assertEqual(payload['truncation'],'disabled');self.assertEqual(payload['max_output_tokens'],16000)
   if not (out/'provider/call_002_request.json').exists():text=base.wrap(base.GOOD)
   else:text=reply({'user':payload['input'][1]['content'][0]['text']})
   obj=dict(model=HOSTED_MODEL,status='completed',output=[dict(type='message',role='assistant',content=[dict(type='output_text',text=text)])],usage=dict(input_tokens=10,output_tokens=10,total_tokens=20))
   return Mock(status_code=200,content=json.dumps(obj).encode())
  with patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'}):
   transport=HostedResponsesTransport(enabled=True,project_root=self.root/'separate_fake_project',output=out/'provider',max_calls=36,max_seconds=7080,max_output_tokens_total=576000,env_file=env,token_limits=dict(model_context_tokens=1000000,require_verified_token_count=True,local_safety_margin_tokens=8192),token_counter=len)
   try:
    with patch.object(transport.session,'post',side_effect=http),offline_network_guard():r=Runner(self.p,cfg,transport,out).run('NOVEL-RULE')
   finally:transport.close()
  self.assertEqual(r['status'],'ACCEPTED',r)
  budgets=[json.loads(p.read_text()) for p in sorted((out/'provider').glob('attempt_*_token_budget.json'))]
  self.assertEqual([b['route'] for b in budgets],['generation','review','review_final_approval']);self.assertTrue(all(b['input_text_count_verified'] and b['requested_output_tokens']==16000 and not b['complete_provider_input_count_verified'] for b in budgets))
 def test_specific_diagnostic_alias_corroborates_technical_review(self):
  def checks(c,*a,**k):return [finding(c,'TERM_KIND_ERROR','Synthetic declared type error',expected='Boolean representation',suggestion='Correct declared representation.')] if c.version==1 else []
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.GOOD)
   if q['route'].endswith('repair'):
    self.assertTrue(any(f['assessment']=='CORROBORATED_MODEL_CLAIM' for f in q['payload']['current_findings']));return base.wrap(base.GOOD)
   b=json.loads(q['user'])
   if b['candidate_version']==1:
    raw=json.loads(reply(q,'REJECT',True,kind='TECHNICAL',prior='STILL_PRESENT'));raw['issues'][0]['addresses']=['F1'];raw['issues'][0]['evidence']=[next(e['evidence_id'] for e in b['evidence_catalog']['entries'] if e['kind']=='TECHNICAL_DIAGNOSTIC')];return json.dumps(raw)
   return reply(q)
  with patch('nltlv2.iterative.check',side_effect=checks):r,t,out=self.execute(handle)
  self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['candidate_attempts'],2)
 def test_structure_failure_explicitly_marks_downstream_checks_unavailable(self):
  code=base.GOOD.replace('sh:hasValue true','sh:minCount "bad"')
  def handle(q,i):
   if q['route']=='generation':return base.wrap(code)
   b=json.loads(q['user']);self.assertEqual(b['analysis_availability']['schema_path_unit_checks'],'UNAVAILABLE_SHACL_STRUCTURE_ERROR');self.assertEqual(b['analysis_availability']['engine_probe'],'NOT_RUN_BLOCKED');return reply(q)
  r,t,out=self.execute(handle,n=1);self.assertEqual(r['final_approval']['status'],'TECHNICALLY_BLOCKED',r)
 def test_valid_issues_survive_later_malformed_context_review(self):
  state={'first':True}
  def resolve(resolver,context,requests,rid):
   resolver.rounds+=1;event=dict(status='EVIDENCE_ADDED',novel=True,round=resolver.rounds,requests=requests,entries=[]);resolver.events.append(event);return context,event
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route']=='review' and state['first']:
    state['first']=False;return reply(q,'HUMAN_REVIEW_REQUIRED',True,questions=True)
   if q['route']=='review_final_approval':self.assertTrue(json.loads(q['user'])['prior_issues'])
   return '{}'
  from nltlv2.context_resolution import Resolver
  with patch.object(Resolver,'resolve',new=resolve):r,t,out=self.execute(handle)
  self.assertEqual(r['repair_calls'],0);self.assertEqual(r['final_approval']['status'],'APPROVAL_UNAVAILABLE');self.assertTrue(any(f['category']=='SOURCE_BACKED_LOGIC_ERROR' for f in r['history'][0]['findings']))
 def test_n_is_configurable_and_terminal_candidate_has_only_final_assessment(self):
  # Each configuration is immutable for its run; the ten-candidate capacity
  # envelope and generation request context stay identical.
  requests=[]
  for n in [1,3,5,10]:
   cfg=self.config(n);out=self.root/'outputs'/('n'+str(n));out.mkdir()
   def handle(q,i):
    if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
    if q['route'].endswith('repair'):return base.wrap(base.BAD_EXTRA)
    return reply(q,'REJECT',True,prior='STILL_PRESENT')
   t=base.LocalTransport(handle)
   with offline_network_guard():r=Runner(self.p,cfg,t,out).run('NOVEL-RULE')
   requests.append(t.calls[0]);self.assertEqual(r['candidate_attempts'],n,r);self.assertEqual(r['repair_calls'],n-1);self.assertEqual(sum(q['route']=='review' for q in t.calls),n-1)
   self.assertEqual(json.loads(t.calls[-1]['user'])['candidate_version'],n);self.assertEqual(t.calls[-1]['route'],'review_final_approval');self.assertNotIn('suggestion',json.loads(t.calls[-1]['user'])['expected_response_schema']['properties']['issues']['items']['properties'])
  self.assertTrue(all(q==requests[0] for q in requests))
 def conflict_control(self,mode):
  state={'first':True}
  def routing(obj,*args,**kw):
   if state['first']:
    state['first']=False
    return dict(correctable=[],blocking=[dict(code='UNRESOLVED_PROPOSAL_MAPPING',path='$.issues[0].operands[0].property',reason='Synthetic helper has no supplied owner mapping.',reviewer_issue=copy.deepcopy(obj['issues'][0]))])
   return dict(correctable=[],blocking=[],route='VALID')
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   b=json.loads(q['user'])
   if q['route']=='review':return reply(q,'REJECT',True)
   events=b['review_conflicts'];self.assertEqual(len(events),1);self.assertEqual(events[0]['conflicts'][0]['reviewer_issue']['reason'],'The synthetic boolean obligation is not represented by this candidate.');self.assertTrue(events[0]['not_accepted_findings']);self.assertFalse(events[0]['repair_authorized'])
   raw=json.loads(reply(q,'HUMAN_REVIEW_REQUIRED' if mode=='pending' else 'APPROVE'))
   if mode!='bare':
    source=next(e['evidence_id'] for e in b['evidence_catalog']['entries'] if e['kind']=='SOURCE')
    raw['conflict_review']=[dict(id=events[0]['id'],disposition='STILL_UNRESOLVED' if mode=='pending' else 'WITHDRAWN',why='A human must check the unavailable synthetic owner mapping.' if mode=='pending' else 'The supplied synthetic source and current code show why the earlier synthetic concern was mistaken.',evidence=[] if mode in ['pending','unsupported'] else [source])]
   return json.dumps(raw)
  with patch('nltlv2.runner.review_proposal_routing',side_effect=routing):return self.execute(handle)
 def test_bare_approval_cannot_erase_earlier_conflict(self):
  r,t,out=self.conflict_control('bare');self.assertEqual(r['final_approval']['status'],'APPROVAL_UNAVAILABLE',r);self.assertEqual(r['delivery']['status'],'NO_VERDICT');self.assertEqual(r['repair_calls'],0);self.assertIsNone(r['history'][0]['review']);self.assertTrue(r['review_conflicts_history'])
 def test_unresolved_conflict_is_human_question_not_confirmed_rejection(self):
  r,t,out=self.conflict_control('pending');self.assertEqual(r['final_approval']['status'],'HUMAN_REVIEW_REQUIRED',r);self.assertEqual(r['delivery']['status'],'NO_VERDICT');self.assertEqual(r['review_conflicts_history'][0]['status'],'STILL_UNRESOLVED')
 def test_supported_disposition_can_close_unaccepted_concern(self):
  r,t,out=self.conflict_control('closed');self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['review_conflicts_history'][0]['status'],'WITHDRAWN');self.assertTrue(r['review_conflicts_history'][0]['dispositions'][0]['resolved_evidence']);self.assertEqual(r['repair_calls'],0)
 def test_unsupported_conflict_closure_does_not_authorize_approval(self):
  r,t,out=self.conflict_control('unsupported');self.assertEqual(r['final_approval']['status'],'APPROVAL_UNAVAILABLE',r);self.assertEqual(r['review_conflicts_history'][0]['status'],'STILL_UNRESOLVED')
