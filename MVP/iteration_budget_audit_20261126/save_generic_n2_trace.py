"""Synthetic scripted routing proof only; zero model calls, no regulatory cases."""
import json,pathlib,shutil,sys
from nltlv2.runner import Runner
from nltlv2.core import offline_network_guard
import test_general_pipeline as base
import test_iterative_workflow as controls
here=pathlib.Path(__file__).resolve().parent
fixture=controls.IterativeControls();fixture.setUp()
try:
 cfg=fixture.config(2);out=fixture.root/'outputs/generic_n2';out.mkdir()
 def handler(q,i):
  if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
  if q['route'].endswith('repair'):
   assert q['payload']['previous_candidate']==base.BAD_EXTRA
   assert any(x['category']=='SOURCE_BACKED_LOGIC_ERROR' for x in q['payload']['current_findings'])
   return base.wrap(base.GOOD)
  if q['route']=='review':return controls.reply(q,'REJECT',True)
  assert q['route']=='review_final_approval'
  assert json.loads(q['user'])['full_candidate']==base.GOOD
  return controls.reply(q)
 transport=base.LocalTransport(handler)
 with offline_network_guard():run=Runner(fixture.p,cfg,transport,out).run('NOVEL-RULE')
 assert run['status']=='ACCEPTED',run
 assert run['candidate_attempts']==2 and run['repair_calls']==1
 assert [x['route'] for x in transport.calls]==['generation','review','targeted_repair','review_final_approval']
 destination=here/'generic_n2_saved_trace';shutil.copytree(out,destination)
 result=dict(model_calls=0,scripted_dispatches=4,code_candidates=2,routes=[x['route'] for x in transport.calls],same_generator_model=all(x['model']==cfg['model'] for x in transport.calls),full_previous_code_and_validated_feedback_reached_revision=True,candidate2_ordinary_review=False,final_approval_followed_by_revision=False,result=run['status'],scope='Generic synthetic boolean obligation; proof of software routing only, not GPT-OSS accuracy.')
 (here/'generic_n2_proof.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
finally:fixture.tearDown()
