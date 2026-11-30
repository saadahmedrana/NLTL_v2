"""Missing-final recovery uses mocked HTTP, never reasoning as candidate code."""
import json,pathlib,tempfile,unittest,copy
from unittest.mock import patch,Mock
import test_hosted_shared_start as hosted
import test_plain_feedback as plain
import test_general_pipeline as base
from nltlv2.capacity_retry import batch_should_stop
from nltlv2.transport import HOSTED_MODEL

def missing():return dict(model=HOSTED_MODEL,status='completed',output=[dict(type='reasoning',content=[dict(type='reasoning_text',text='Synthetic reasoning, never final code.')])],usage=dict(input_tokens=17,output_tokens=5))
def http(value,status=200):return Mock(status_code=status,content=json.dumps(value).encode())

class MissingFinalControls(unittest.TestCase):
 @patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'})
 def test_one_retry_with_special_prompt_and_identical_user_packet(self):
  with tempfile.TemporaryDirectory() as td:
   controls=hosted.HostedControls();t=controls.transport(pathlib.Path(td));request=controls.request()
   try:
    with patch.object(t.session,'post',side_effect=[http(missing()),http(controls.response())]) as post:response=t.dispatch(request)
    self.assertEqual(response['text'],'FINAL');self.assertEqual(post.call_count,2)
    first,second=[json.loads(call.kwargs['data']) for call in post.call_args_list]
    self.assertEqual(first['input'][1],second['input'][1]);self.assertIn('FINAL-ANSWER DELIVERY RETRY',second['input'][0]['content'][0]['text'])
    self.assertEqual(first['max_output_tokens'],second['max_output_tokens']);self.assertEqual(second['truncation'],'disabled')
    self.assertEqual(json.loads((t.output/'call_001_response.json').read_text())['text'],'')
   finally:t.close()
 @patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'})
 def test_second_missing_final_is_explicit_unavailability_and_no_third_call(self):
  with tempfile.TemporaryDirectory() as td:
   controls=hosted.HostedControls();t=controls.transport(pathlib.Path(td))
   try:
    with patch.object(t.session,'post',return_value=http(missing())) as post:
     with self.assertRaisesRegex(RuntimeError,'FINAL_OUTPUT_RETRY_EXHAUSTED'):t.dispatch(controls.request())
    self.assertEqual(post.call_count,2);self.assertEqual(t.calls,2)
    record=json.loads(next(t.output.glob('*exhausted.json')).read_text());self.assertEqual(record['status'],'FINAL_OUTPUT_UNAVAILABLE')
    self.assertEqual(len(list(t.output.glob('call_*_response.json'))),2)
   finally:t.close()
 @patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'})
 def test_capacity_and_missing_final_share_one_retry_not_nested_retries(self):
  capacity=http({'error':{'code':'context_length_exceeded'}},400)
  for responses,reason in [([capacity,http(missing())],'FINAL_OUTPUT_RETRY_EXHAUSTED'),([http(missing()),capacity],'CAPACITY_RETRY_LIMIT_REACHED')]:
   with self.subTest(reason=reason),tempfile.TemporaryDirectory() as td:
    controls=hosted.HostedControls();t=controls.transport(pathlib.Path(td))
    try:
     with patch.object(t.session,'post',side_effect=responses) as post:
      with self.assertRaisesRegex(RuntimeError,reason):t.dispatch(controls.request())
     self.assertEqual(post.call_count,2)
    finally:t.close()
 def test_initial_review_repair_and_terminal_unavailability_preserve_candidates(self):
  for role in ['generation','review','targeted_repair','review_final_approval']:
   c=plain.PlainFeedbackControls();c.setUp()
   try:
    def handle(q,i):
     if q['route']==role:raise RuntimeError('FINAL_OUTPUT_RETRY_EXHAUSTED')
     if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
     if q['route']=='review':return plain.reply()
     self.fail('Unexpected additional request '+q['route'])
    result,transport,out=c.execute(handle,1 if role=='review_final_approval' else 3)
    self.assertEqual(result['status'],'FINAL_OUTPUT_UNAVAILABLE',role);self.assertEqual(result['stop_reason'],'FINAL_OUTPUT_UNAVAILABLE')
    self.assertIsNone(result['evaluation_candidate']);self.assertFalse(batch_should_stop(0,{},result))
    if role=='generation':self.assertIsNone(result['last_candidate']);self.assertEqual(result['candidate_attempts'],0)
    else:self.assertEqual((out/'last_candidate.ttl').read_text(),base.BAD_EXTRA);self.assertEqual(result['candidate_attempts'],1)
    if role=='review_final_approval':self.assertEqual(result['final_approval']['status'],'APPROVAL_UNAVAILABLE')
   finally:c.tearDown()
 def test_real_launcher_continues_after_missing_final_failure(self):
  # Reuse the generic two-child launcher control with a different saved failure.
  import test_capacity_retry as capacity
  capacity.CapacityRetryControls().test_actual_launcher_continues_to_second_requirement(failure_status='FINAL_OUTPUT_UNAVAILABLE')
 @patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'})
 def test_saved_trf085_response_remains_missing_final_and_retries_boundedly(self):
  old=pathlib.Path(__file__).resolve().parents[3]/'capacity_retry_20261128/project/outputs/experiments/GPTOSS_CAPACITY_RETRY_N8_20261128_01_TRF_085/provider/call_003_response.body'
  raw=old.read_bytes()
  with tempfile.TemporaryDirectory() as td:
   controls=hosted.HostedControls();t=controls.transport(pathlib.Path(td))
   try:
    with patch.object(t.session,'post',return_value=Mock(status_code=200,content=raw)) as post:
     with self.assertRaisesRegex(RuntimeError,'FINAL_OUTPUT_RETRY_EXHAUSTED'):t.dispatch(controls.request())
    self.assertEqual(post.call_count,2);self.assertEqual((t.output/'call_001_response.body').read_bytes(),raw)
    self.assertEqual(json.loads((t.output/'call_001_response.json').read_text())['text'],'')
   finally:t.close()
