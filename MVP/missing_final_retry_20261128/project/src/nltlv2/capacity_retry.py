"""One capacity retry with reversible evidence references, never omitted context."""
import copy,json,hashlib

CAPACITY_ERRORS={'MODEL_CONTEXT_TOKEN_LIMIT_EXCEEDED_NO_TRUNCATION','PROVIDER_CONTEXT_LIMIT_EXCEEDED'}
FINAL_OUTPUT_RETRY_PROMPT='''FINAL-ANSWER DELIVERY RETRY (one retry only).
The provider marked the previous response completed but delivered no usable final
assistant answer. Perform the SAME task using the unchanged supplied packet.
Return the answer in your final assistant response, following the original output
protocol exactly. Do not finish after reasoning alone. If code is requested,
return the complete revised candidate with the required markers. If an assessment
is requested, return its required decision and feedback. No new candidate, finding
or approval exists until a valid final answer is delivered and checked.'''
RETRY_PROMPT='''CAPACITY-LIMIT RETRY (one retry only).
The previous request reached a context-capacity limit. Perform the SAME task and
follow the original output protocol. Keep the response concise and within the
reserved output allowance; return complete code when code is requested.
The context uses lossless JSON references to avoid repeating identical evidence.
An object containing only "$capacity_ref" means the exact value at that JSON
Pointer in this user packet (RFC 6901: ~1 is / and ~0 is ~). Refer to that evidence
where needed; a reference does not mean missing evidence. No source, schema,
latest code, feedback, diagnostic or unresolved concern has been removed.
Do not invent information or relax the approved scope to save tokens.'''

def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(text):return hashlib.sha256(text.encode()).hexdigest()

def compact_context(body):
 """Intern identical context subtrees; leave code/feedback/diagnostics untouched."""
 seen={};count=0
 def visit(value,path):
  nonlocal count
  if isinstance(value,dict) and '$capacity_ref' in value:raise ValueError('CAPACITY_REFERENCE_KEY_COLLISION')
  key=canonical(value)
  if isinstance(value,(str,list,dict)) and len(key)>=100:
   if key in seen:
    count+=1;return {'$capacity_ref':seen[key]}
   seen[key]=path
  if isinstance(value,dict):return {k:visit(v,path+'/'+k.replace('~','~0').replace('/','~1')) for k,v in value.items()}
  if isinstance(value,list):return [visit(v,path+'/'+str(i)) for i,v in enumerate(value)]
  return value
 out=copy.deepcopy(body)
 if isinstance(body,dict) and 'context' in body:out['context']=visit(body['context'],'/context')
 return out,count

def expand_context(body):
 def pointer(path):
  value=body
  for key in path.split('/')[1:]:
   key=key.replace('~1','/').replace('~0','~');value=value[int(key)] if isinstance(value,list) else value[key]
  return value
 def visit(value,active=()):
  if isinstance(value,dict) and set(value)=={'$capacity_ref'}:
   path=value['$capacity_ref']
   if path in active:raise ValueError('CAPACITY_REFERENCE_CYCLE')
   return visit(pointer(path),active+(path,))
  if isinstance(value,dict):return {k:visit(v,active) for k,v in value.items()}
  if isinstance(value,list):return [visit(v,active) for v in value]
  return value
 return visit(body)

def retry_payload(payload):
 out=copy.deepcopy(payload);original=out['input'][1]['content'][0]['text']
 try:body=json.loads(original)
 except ValueError:body=None
 references=0;rendered=original
 if isinstance(body,dict):
  compact,references=compact_context(body)
  if expand_context(compact)!=body:raise ValueError('CAPACITY_RETRY_INTEGRITY_FAILURE')
  rendered=json.dumps(compact,ensure_ascii=False,separators=(',',':'))
 out['input'][1]['content'][0]['text']=rendered
 out['input'][0]['content'][0]['text']+='\n\n'+RETRY_PROMPT
 return out,dict(policy='lossless_context_references_v1',retry_number=1,references=references,
  original_user_sha256=sha(original),retry_user_sha256=sha(rendered),
  expanded_user_sha256=sha(canonical(body)) if isinstance(body,dict) else sha(original),
  exact_round_trip_verified=True,material_context_omitted=False,code_feedback_diagnostics_unchanged=True,
  special_prompt=RETRY_PROMPT)

def provider_capacity_error(raw):
 """Only explicit provider context errors authorize a retry, never generic HTTP."""
 try:error=json.loads(raw).get('error')
 except (ValueError,AttributeError):return False
 if not isinstance(error,dict):return False
 return any(error.get(k) in {'context_length_exceeded','max_context_length_exceeded','context_window_exceeded'} for k in ['code','type'])

def batch_should_stop(exit_code,receipt,run,single=None):
 """Local capacity exhaustion does not imply a broken provider or batch."""
 if exit_code or receipt.get('errors'):return True
 for result in [run or {},single or {}]:
  failure=(result.get('final_approval') or {}).get('failure_status') or result.get('status')
  if failure in {'LIMIT_REACHED','CAPACITY_STOP','FINAL_OUTPUT_UNAVAILABLE'}:continue
  if result.get('operational_failure') or failure in {'INFRASTRUCTURE_FAILURE','REQUEST_INTEGRITY_FAILURE','RESOURCE_ATTRIBUTION_UNCERTAIN','PROVIDER_CALL_LIMIT_EXHAUSTED','WORKFLOW_TIME_LIMIT_EXHAUSTED','OUTPUT_TOKEN_LIMIT_EXHAUSTED'}:return True
 return False
