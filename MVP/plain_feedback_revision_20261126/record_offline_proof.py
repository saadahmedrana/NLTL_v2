"""Generic software controls only; no provider or regulatory evaluation calls."""
from pathlib import Path
import json,unittest,shutil
from test_plain_feedback import PlainFeedbackControls
H=Path(__file__).resolve().parent;records={}
for name in ['revision_contains_full_context_exact_code_and_feedback_without_id_arrays','eight_candidates_use_same_revision_prompt_without_history_growth','missing_information_is_retrieved_bounded_and_preserved_until_final','ten_candidate_cap_and_final_prompt_are_preserved']:
 c=PlainFeedbackControls('test_'+name);c.setUp();original=c.execute
 def record(handler,n,original=original,name=name):
  r,t,out=original(handler,n)
  dest=H/'scripted_proof'/name;dest.parent.mkdir(exist_ok=True);shutil.copytree(out,dest)
  records[name]=dict(status=r['status'],candidates=r['candidate_attempts'],repairs=r['repair_calls'],routes=[q['route'] for q in t.calls],repair_characters=[len(q['user']) for q in t.calls if q['route'].endswith('repair')],real_model_calls=0)
  return r,t,out
 c.execute=record
 try:getattr(c,'test_'+name)()
 finally:c.tearDown()
(H/'offline_routing_proof.json').write_text(json.dumps(records,indent=2)+'\n');print(json.dumps(records['eight_candidates_use_same_revision_prompt_without_history_growth'],indent=2))
