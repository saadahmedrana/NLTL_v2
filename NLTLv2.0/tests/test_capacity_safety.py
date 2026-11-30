"""Capacity controls only; HTTP is mocked and synthetic packets contain no regulations."""
import json,pathlib,tempfile,unittest
from unittest.mock import patch
from nltlv2.token_budget import preflight
import test_general_pipeline as gp
import test_hosted_shared_start as hosted
class CapacitySafetyControls(unittest.TestCase):
 def packet(self):return dict(input=[dict(content=[dict(type='input_text',text='1234567890')])],max_output_tokens=5)
 def test_safety_reserve_exact_boundary(self):
  p=self.packet();limits=dict(model_context_tokens=23,local_safety_margin_tokens=8,require_verified_token_count=True)
  b=preflight(p,limits,len);self.assertFalse(b['exceeds_known_token_limit']);self.assertEqual(b['budgeted_total_with_safety_margin'],23)
  limits['model_context_tokens']=22;self.assertTrue(preflight(p,limits,len)['exceeds_known_token_limit'])
 def test_unverified_count_refuses_dispatch(self):
  with self.assertRaisesRegex(RuntimeError,'VERIFIED_CONTEXT_ACCOUNTING_REQUIRED_NO_DISPATCH'):preflight(self.packet(),dict(model_context_tokens=131072,require_verified_token_count=True),None)
 def test_negative_margin_invalid(self):
  with self.assertRaisesRegex(ValueError,'INVALID_CONTEXT_SAFETY_MARGIN'):preflight(self.packet(),dict(local_safety_margin_tokens=-1),len)
 @patch.dict('os.environ',{'NLTL_ALLOW_MODEL_CALLS':'YES'})
 def test_oversized_packet_never_reaches_http_and_truncation_is_disabled(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);controls=hosted.HostedControls();transport=controls.transport(root);transport.token_counter=len;transport.token_limits=dict(model_context_tokens=60,local_safety_margin_tokens=16,require_verified_token_count=True)
   try:
    with patch.object(transport.session,'post') as post:
     with self.assertRaisesRegex(RuntimeError,'MODEL_CONTEXT_TOKEN_LIMIT_EXCEEDED_NO_TRUNCATION'):transport.dispatch(controls.request())
     post.assert_not_called();self.assertEqual(transport.calls,0)
    payload=json.loads((root/'provider/attempt_001_request.body').read_text());self.assertEqual(payload['truncation'],'disabled');self.assertFalse((root/'provider/physical_calls.json').exists())
   finally:transport.close()
 def test_later_capacity_stop_preserves_last_candidate_and_technical_delivery(self):
  base=gp.GeneralPipelineTests();base.setUp()
  try:
   cfg=base.p.config('configs/nltl.json');cfg['delivery_policy']='latest_technical'
   def handler(request,index):
    if request['route']=='generation':return gp.wrap(gp.GOOD)
    raise RuntimeError('MODEL_CONTEXT_TOKEN_LIMIT_EXCEEDED_NO_TRUNCATION')
   run,transport,out=base.run_local(handler,cfg=cfg)
   self.assertEqual(run['status'],'CAPACITY_STOP');self.assertEqual(run['delivery']['version'],1);self.assertEqual((out/'candidate_01.ttl').read_text(),gp.GOOD);self.assertEqual(run['repair_calls'],0)
  finally:base.tearDown()
