"""Generic capacity retry, integrity and real batch routing; all HTTP mocked."""
import copy,json,pathlib,tempfile,unittest,sys
from unittest.mock import patch,Mock
import test_hosted_shared_start as hosted
import test_plain_feedback as plain
import test_general_pipeline as base
from nltlv2.capacity_retry import compact_context,expand_context,retry_payload,batch_should_stop
from nltlv2.core import offline_network_guard

class CapacityRetryControls(unittest.TestCase):
 def packet(self):
  evidence={'declaration':'synthetic schema evidence '*100}
  return dict(context={'ontology_evidence':[evidence],'retrieval_evidence':[copy.deepcopy(evidence)]},previous_candidate='EXACT latest complete code',reviewer_feedback='EXACT feedback',technical_diagnostics=['EXACT diagnostic'],unresolved_material_context=['EXACT unresolved question'])
 def test_round_trip_preserves_all_fields_and_pointer_escaping(self):
  body=self.packet();body['context']['escaped/~key']=copy.deepcopy(body['context']['ontology_evidence'])
  wire,n=compact_context(body);self.assertGreater(n,0);self.assertEqual(expand_context(wire),body)
  for k in body:
   if k!='context':self.assertEqual(wire[k],body[k])
  body={'context':{'a/~b':{'text':'long evidence '*100},'repeat':{'text':'long evidence '*100}}}
  wire,n=compact_context(body);self.assertEqual(expand_context(wire),body)
 def test_references_cannot_silently_replace_source_objects(self):
  with self.assertRaisesRegex(ValueError,'COLLISION'):compact_context({'context':{'$capacity_ref':'source value'}})
 @patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'})
 def test_local_overflow_one_special_retry_reaches_http_without_loss(self):
  with tempfile.TemporaryDirectory() as td:
   c=hosted.HostedControls();t=c.transport(pathlib.Path(td));q=c.request();q['user']=json.dumps(self.packet())
   t.token_counter=len;t.token_limits={'model_context_tokens':4200,'local_safety_margin_tokens':16,'require_verified_token_count':True}
   try:
    with patch.object(t.session,'post',return_value=Mock(status_code=200,content=json.dumps(c.response()).encode())) as post:result=t.dispatch(q)
    self.assertEqual(post.call_count,1);self.assertEqual(t.dispatch_attempts,2);self.assertEqual(result['text'],'FINAL')
    wire=json.loads(post.call_args.kwargs['data']);self.assertIn('CAPACITY-LIMIT RETRY',wire['input'][0]['content'][0]['text']);self.assertEqual(wire['truncation'],'disabled')
    self.assertEqual(expand_context(json.loads(wire['input'][1]['content'][0]['text'])),json.loads(q['user']))
   finally:t.close()
 @patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'})
 def test_still_oversized_retries_once_then_limit_reached_without_http(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);c=hosted.HostedControls();t=c.transport(root);t.token_counter=len;t.token_limits={'model_context_tokens':60,'local_safety_margin_tokens':16,'require_verified_token_count':True}
   try:
    with patch.object(t.session,'post') as post:
     with self.assertRaisesRegex(RuntimeError,'CAPACITY_RETRY_LIMIT_REACHED'):t.dispatch(c.request())
     post.assert_not_called()
    self.assertEqual(t.dispatch_attempts,2);self.assertEqual(t.calls,0);self.assertTrue(list((root/'provider').glob('*exhausted.json')))
   finally:t.close()
 @patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'})
 def test_provider_context_rejection_retries_exactly_once(self):
  raw=json.dumps({'error':{'code':'context_length_exceeded','message':'synthetic context limit'}}).encode()
  with tempfile.TemporaryDirectory() as td:
   c=hosted.HostedControls();t=c.transport(pathlib.Path(td))
   try:
    with patch.object(t.session,'post',return_value=Mock(status_code=400,content=raw)) as post:
     with self.assertRaisesRegex(RuntimeError,'CAPACITY_RETRY_LIMIT_REACHED'):t.dispatch(c.request())
    self.assertEqual(post.call_count,2);self.assertEqual(t.calls,2);self.assertEqual(len(list(t.output.glob('call_*_response.json'))),2)
   finally:t.close()
 @patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'})
 def test_provider_context_retry_can_succeed_and_503_does_not_retry(self):
  with tempfile.TemporaryDirectory() as td:
   c=hosted.HostedControls();t=c.transport(pathlib.Path(td))
   try:
    responses=[Mock(status_code=400,content=b'{"error":{"code":"context_length_exceeded"}}'),Mock(status_code=200,content=json.dumps(c.response()).encode())]
    with patch.object(t.session,'post',side_effect=responses) as post:self.assertEqual(t.dispatch(c.request())['text'],'FINAL')
    self.assertEqual(post.call_count,2)
   finally:t.close()
  with tempfile.TemporaryDirectory() as td:
   t=c.transport(pathlib.Path(td))
   try:
    with patch.object(t.session,'post',return_value=Mock(status_code=503,content=b'Unavailable')) as post:
     with self.assertRaisesRegex(RuntimeError,'HTTP_503'):t.dispatch(c.request())
    self.assertEqual(post.call_count,1)
   finally:t.close()
 def test_limit_in_initial_review_repair_or_approval_is_not_batch_fatal(self):
  for role in ['initial','review','repair','approval']:
   r={'status':'LIMIT_REACHED','operational_failure':{'status':'LIMIT_REACHED'}} if role!='approval' else {'status':'APPROVAL_UNAVAILABLE','final_approval':{'failure_status':'LIMIT_REACHED'}}
   self.assertFalse(batch_should_stop(0,{},r),role)
  self.assertFalse(batch_should_stop(0,{}, {},{'status':'LIMIT_REACHED','operational_failure':True}))
  self.assertTrue(batch_should_stop(0,{}, {'status':'REQUEST_INTEGRITY_FAILURE'}))
  self.assertTrue(batch_should_stop(0,{'errors':[{'diagnostic':'integrity'}]}, {'status':'LIMIT_REACHED'}))
 def test_skipped_revision_preserves_last_candidate_and_never_accepts_it(self):
  c=plain.PlainFeedbackControls();c.setUp()
  try:
   def handle(q,i):
    if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
    if q['route']=='review':return plain.reply()
    raise RuntimeError('CAPACITY_RETRY_LIMIT_REACHED')
   result,transport,out=c.execute(handle,3)
   self.assertEqual(result['status'],'LIMIT_REACHED');self.assertEqual(result['candidate_attempts'],1);self.assertEqual(result['last_candidate']['version'],1)
   self.assertIsNone(result['evaluation_candidate']);self.assertEqual((out/'last_candidate.ttl').read_text(),base.BAD_EXTRA)
  finally:c.tearDown()
 def test_actual_launcher_continues_to_second_requirement(self,failure_status="LIMIT_REACHED"):
  sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
  import iterative_smoke as launcher
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve();audit=root/'outputs/audits/TEST';audit.mkdir(parents=True);(audit/'plan.json').write_text('{}');(root/'outputs/experiments').mkdir()
   plan={'requirements':['ONE','TWO'],'manifests':{'ONE':'one.json','TWO':'two.json'}};seen=[]
   for name in ['one.json','two.json']:(root/name).write_text(json.dumps({'config':{}}))
   def child(command,logfile,pair,rid,*args):
    seen.append(rid);d=pair/rid/'NLTL';d.mkdir(parents=True)
    result={'status':failure_status,'stop_reason':failure_status,'operational_failure':{'status':failure_status}} if rid=='ONE' else {'status':'ACCEPTED','stop_reason':'REVIEWER_ACCEPTED'}
    (d/'run.json').write_text(json.dumps(result));return 0
   def close(pair):
    receipt={'errors':[],'physical_calls':0};(pair/'dispatch_closed.json').write_text(json.dumps(receipt));return receipt
   with patch.object(launcher,'ROOT',root),patch.object(launcher,'AUDIT','outputs/audits/TEST'),patch.object(launcher,'verify',return_value=plan),patch.object(launcher,'credential_path',return_value=None),patch.object(launcher,'tee_child',side_effect=child),patch.object(launcher.lifecycle,'close_pair',side_effect=close),patch('builtins.print'):
    launcher.launch('GENERIC',True,8)
   self.assertEqual(seen,['ONE','TWO']);closure=json.loads((root/'outputs/experiments/GENERIC/dispatch_closed.json').read_text());self.assertEqual(closure['not_run'],[]);self.assertEqual(closure['errors'],[])
 def test_final_approver_limit_is_visible_and_preserves_evaluable_code(self):
  c=plain.PlainFeedbackControls();c.setUp()
  try:
   def handle(q,i):
    if q['route']=='generation':return base.wrap(base.GOOD)
    self.assertEqual(q['route'],'review_final_approval');raise RuntimeError('CAPACITY_RETRY_LIMIT_REACHED')
   result,transport,out=c.execute(handle,1)
   self.assertEqual(result['stop_reason'],'LIMIT_REACHED');self.assertEqual(result['status'],'LIMIT_REACHED')
   self.assertEqual(result['final_approval']['status'],'APPROVAL_UNAVAILABLE');self.assertIsNone(result['evaluation_candidate'])
   self.assertEqual((out/'last_candidate.ttl').read_text(),base.GOOD)
  finally:c.tearDown()
