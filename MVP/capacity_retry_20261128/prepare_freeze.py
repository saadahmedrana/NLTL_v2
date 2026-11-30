"""Freeze a new capacity-policy revision, preserving the previous bundle verbatim."""
import copy,datetime,hashlib,json,pathlib,sys
W=pathlib.Path(__file__).resolve().parent;R=W/'project';OLD=W.parent/'source_resolution_round2_20261127'
A='outputs/audits/20261128_CAPACITY_RETRY_N8_V1';BASE='outputs/audits/20261127_SOURCE_RESOLVED2_N8_V1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text())
def save(p,value):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
if (R/A).exists():raise ValueError('FREEZE_EXISTS_NO_OVERWRITE')
sys.path.insert(0,str(R/'src'))
from nltlv2.iterative import MAX_CALLS,MAX_SECONDS
from nltlv2.capacity_retry import retry_payload
from nltlv2.token_budget import load_counter,preflight
old_plan=load(OLD/'project'/BASE/'plan.json');plan=copy.deepcopy(old_plan)
freeze=A+'/dispatch.freeze.json';manifests={}
for rid,name in old_plan['manifests'].items():
 m=load(OLD/'project'/name);m['config'].update(pipeline_version='0.13.1',continuation={'max_provider_calls':MAX_CALLS})
 m.update(pipeline_version='0.13.1',patch_snapshot='CAPACITY_RETRY_V0131_20261128',freeze_lock=freeze,max_physical_calls=MAX_CALLS,max_execution_seconds=MAX_SECONDS,max_reserved_output_tokens=MAX_CALLS*16000)
 name=A+'/'+rid.replace('-','_')+'.manifest.json';save(R/name,m);manifests[rid]=name
plan.update(manifests=manifests,freeze_lock=freeze,prepared_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),pipeline_version='0.13.1',label='CAPACITY_RETRY_REVISION_SAME_242_SOURCE_SCHEMA_N8',capacity_policy={'retries_per_request':1,'retry_prompt':'nltlv2.capacity_retry.RETRY_PROMPT','encoding':'lossless_context_references_v1','after_second_limit':'LIMIT_REACHED; preserve last candidate; continue next requirement','model_calls_during_preparation':0,'silent_truncation':False})
plan['per_requirement_limits'].update(physical_calls=MAX_CALLS,reserved_output_tokens=MAX_CALLS*16000,dispatch_seconds=MAX_SECONDS,capacity_retries_per_request=1)
plan['budget_derivation']='Existing 36-request envelope times at most 2 capacity attempts = 72 physical calls maximum; local overflows consume no physical call. Binary n<=8 requires at most 8 code calls plus 8 assessments times 2 format attempts = 24 logical calls, at most 48 physical with capacity retry. Ten-candidate binary routing needs at most 60 physical calls; 72 retains the existing general-review envelope. Every actual call reserves 16000 output tokens. 72*180+600=13560 seconds per requirement. No capacity retry creates an additional code candidate.'
plan['context_policy']='Every original and retry request uses the pinned tokenizer and complete supplied input plus 16000 reserved output and 1024 margin. On explicit context overflow, retry once with special capacity instruction and lossless references for identical context evidence. No source/schema/code/feedback/diagnostic/question is dropped. Oversized retry is blocked locally; second provider context rejection is recorded. LIMIT_REACHED skips the current request, ends that requirement and continues the batch. Provider framing and lower deployed limits remain unverified.'
for entry in plan.get('readiness',{}).values():
 if isinstance(entry,dict):entry['later_capacity']='Per-request capacity guard, one reversible retry, then record LIMIT_REACHED and continue next requirement.'
# Replay serialization/token accounting only: no model call, validation or oracle.
pair=OLD/'project/outputs/experiments/GPTOSS_SOURCE_RESOLVED2_N8_20261127_01_I2_014'
original=load(pair/'provider/attempt_011_request.body');m=load(pair/'manifest.frozen.json');counter=load_counter(R,m['token_limits'])
retry,proof=retry_payload(original);original_budget=preflight(original,m['token_limits'],counter);retry_budget=preflight(retry,m['token_limits'],counter)
save(W/'SAVED_CAPACITY_REPLAY.json',dict(original_request_sha256=sha(pair/'provider/attempt_011_request.body'),original_budget=original_budget,retry_budget=retry_budget,proof=proof,model_calls=0,validation_reruns=0,model_behavior_not_tested=True))
assert original_budget['exceeds_known_token_limit'] and not retry_budget['exceeds_known_token_limit']
# Freeze all prior non-experiment resources plus the revised executable controls.
old_lock=load(OLD/'project'/old_plan['freeze_lock']);files={name:sha(R/name) for name in old_lock['files']}
for folder,pattern in [('src/nltlv2','*.py'),('tests','*.py'),('scripts','*.py'),('prompts','*.txt'),('evaluation','*.py')]:
 for p in (R/folder).glob(pattern):files[str(p.relative_to(R))]=sha(p)
for name in manifests.values():files[name]=sha(R/name)
save(R/freeze,dict(snapshot_id='CAPACITY_RETRY_V0131_20261128',files=files,model_calls=0,historical_results_unchanged=True))
plan['control_files']={name:sha(R/name) for name in list(manifests.values())+[freeze]}
plan['external_controls']={str(W/name):sha(W/name) for name in ['expanded_n8.py','evaluate_expanded_saved.py','prepare_freeze.py','launch.zsh','evaluate.zsh','monitor.zsh','RECOVERY_IDENTITY.json','SAVED_CAPACITY_REPLAY.json']}
save(R/A/'plan.json',plan)
save(W/'PREPARATION_RECORD.json',dict(original_project=str(OLD/'project'),new_project=str(R),requirements=len(manifests),max_candidates=8,pipeline_version='0.13.1',frozen_files=len(files),model_calls=0,validation_reruns=0,original_source_schema_evaluation_selection=old_plan['evaluation_selection'],replay_retry_budget=retry_budget))
print('Frozen v0.13.1: '+str(len(manifests))+' requirements, n<=8; saved capacity failure now fits losslessly; zero model calls.')
