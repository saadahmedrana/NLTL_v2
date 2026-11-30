"""Record generic scripted routing only. No live transport/evaluation."""
import pathlib,json,shutil
from test_query_failure_routing import QueryFailureRoutingControls,QueryBatchIsolationControls
H=pathlib.Path(__file__).resolve().parent;proof={}
for name in ['missing_prefix_goes_to_reviewer_then_same_generator_then_approver','unknown_local_execution_is_uncertainty_feedback_not_early_stop','actual_resource_limit_is_local_unavailability_after_reviewer']:
 case=QueryFailureRoutingControls('test_'+name);case.setUp();original=case.execute
 def record(handler,n,original=original,name=name):
  r,t,out=original(handler,n);dest=H/'scripted_proof'/name;dest.parent.mkdir(exist_ok=True);shutil.copytree(out,dest)
  proof[name]=dict(status=r['status'],candidate_attempts=r['candidate_attempts'],routes=[q['route'] for q in t.calls],real_model_calls=0,artifacts=str(dest));return r,t,out
 case.execute=record
 try:getattr(case,'test_'+name)()
 finally:case.tearDown()
b=QueryBatchIsolationControls()
for status in ['LOCAL_EXECUTION_UNAVAILABLE','INFRASTRUCTURE_FAILURE']:
 started,closure=b.run_batch(status);proof['batch_'+status]=dict(started=started,closure=closure,real_model_calls=0)
(H/'offline_routing_proof.json').write_text(json.dumps(proof,indent=2)+'\n');print('Recorded generic routing/continuation proof; zero model calls.')
