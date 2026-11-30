"""Save synthetic traces of corrected routing. No real model calls or gold cases."""
from pathlib import Path
import json,shutil
import test_general_pipeline as base
import test_iterative_workflow as old
import test_binary_reviewer as binary
here=Path(__file__).resolve().parent;proof=[]
for n in [2,10]:
 t=binary.BinaryReviewControls();t.setUp()
 try:
  def handler(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return old.reply(q,'HUMAN_REVIEW_REQUIRED' if q['route'].startswith('review_final') else 'REVISE',questions=True)
  run,transport,out=t.execute(handler,n)
  assert run['candidate_attempts']==n and run['repair_calls']==n-1 and run['status']=='HUMAN_REVIEW_REQUIRED'
  assert sum(x['route']=='review_final_approval' for x in transport.calls)==1
  shutil.copytree(out,here/('saved_uncertainty_n'+str(n)))
  proof.append(dict(n=n,code_candidates=run['candidate_attempts'],revisions=run['repair_calls'],ordinary_reviews=sum(x['route']=='review' for x in transport.calls),final_assessments=1,final_candidate=run['final_approval']['candidate_version'],early_human_decisions=0,final_decision=run['final_approval']['status'],model_calls=0,scripted_only=True))
 finally:t.tearDown()
(here/'routing_proof.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
