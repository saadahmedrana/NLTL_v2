"""Bounded shared-start candidate loop using Runner's checks, evidence and transport.
No evaluation resources, labels, oracle or prior solutions are accessible here.
"""
from __future__ import annotations
import copy,hashlib,json,time,shutil
from .core import Candidate,finding,normalize,WrapperError,write,digest
from .admission import load_admission,blocked_result
from .checks import check,runtime_probe
from .change_review import manifest
from .tracking import Tracker
from .context_resolution import unresolved_questions
from .requests import initial_request,repair_request
from .evidence import probe_summary
from .review_protocol import reviewer_schema,interface_options

MAX_CANDIDATES=10
MAX_PRIMARY_REVIEWS=12  # ten candidates plus two retrieval follow-up reviews
MAX_CALLS=72  # Original 36-request envelope, each with one shared capacity/missing-final retry
MAX_SECONDS=13560  # 72 * 180 seconds HTTP budget plus 600 seconds local work allowance
FATAL={'REQUEST_INTEGRITY_FAILURE','INFRASTRUCTURE_FAILURE','RESOURCE_ATTRIBUTION_UNCERTAIN','FINAL_OUTPUT_UNAVAILABLE','LIMIT_REACHED','CAPACITY_STOP','PROVIDER_CALL_LIMIT_EXHAUSTED','WORKFLOW_TIME_LIMIT_EXHAUSTED','OUTPUT_TOKEN_LIMIT_EXHAUSTED'}

def configure(r):
 cfg=r.cfg;r.review_conflicts_history=[]
 if cfg.get('packet_policy') not in (None,'active_findings_v1','revision_context_v1'):raise ValueError('UNKNOWN_PACKET_POLICY')
 if cfg.get('review_interface')=='plain_feedback_v1':
  if cfg.get('packet_policy')!='revision_context_v1' or cfg.get('review_routing')!='binary_until_final':raise ValueError('PLAIN_REVIEW_REQUIRES_REVISION_CONTEXT_AND_BINARY_ROUTING')
  r.latest_plain_review=None;r.plain_material_context=[]
 elif cfg.get('packet_policy')=='revision_context_v1':raise ValueError('REVISION_CONTEXT_REQUIRES_PLAIN_REVIEW')
 n=cfg.get('maximum_candidate_attempts',10)
 if type(n) is not int or not 1<=n<=MAX_CANDIDATES:raise ValueError('CANDIDATE_ALLOWANCE_MUST_BE_1_TO_10')
 if getattr(r.transport,'is_live',False) and (not getattr(r.transport,'token_limits',{}).get('require_verified_token_count') or getattr(r.transport,'token_counter',None) is None):raise ValueError('ITERATIVE_LIVE_REQUIRES_VERIFIED_CONTEXT_TRANSPORT')
 if r.contract_version!=4:raise ValueError('ITERATIVE_REQUIRES_REVIEW_CONTRACT_4')
 if cfg.get('repair_limits') is not None:raise ValueError('OBSOLETE_REPAIR_QUOTAS_FORBIDDEN_IN_ITERATIVE_WORKFLOW')
 if cfg.get('delivery_policy') not in (None,'final_approval','research_last_candidate'):raise ValueError('UNKNOWN_ITERATIVE_DELIVERY_POLICY')
 if cfg.get('review_format_retries',1)!=1:raise ValueError('ITERATIVE_REQUIRES_ONE_RESPONSE_CORRECTION')
 cap=cfg.setdefault('continuation',{}).setdefault('max_provider_calls',MAX_CALLS)
 if type(cap) is not int or cap!=MAX_CALLS:raise ValueError('CALL_CAP_INSUFFICIENT_FOR_TEN_CANDIDATE_DESIGN')
 if cfg.get('generation_max_tokens')!=16000 or cfg.get('review_max_tokens')!=16000:raise ValueError('ITERATIVE_INITIAL_OUTPUT_RESERVATION_MUST_BE_16000')
 r.resolver.policy['max_reviews_per_run']=MAX_PRIMARY_REVIEWS
 r.resolver.policy['max_reviews_per_candidate']=3
 cfg.update(maximum_candidate_attempts=n,delivery_policy=cfg.get('delivery_policy') or 'final_approval')

def progress(r,phase,candidate,stop_reason=None):
 start=getattr(r,'workflow_start',time.monotonic())
 physical=getattr(r.transport,'calls',None)
 used=physical if type(physical) is int else len(r.calls)
 event=dict(requirement=getattr(r,'requirement_id','UNKNOWN'),candidate=candidate,candidate_limit=r.cfg.get('maximum_candidate_attempts',10),phase=phase,provider_calls=used,provider_call_limit=getattr(r.transport,'max_calls',MAX_CALLS),elapsed_seconds=round(time.monotonic()-start,2),stop_reason=stop_reason)
 if r.cfg.get('live_progress'):print(json.dumps(event),flush=True)
 write(r.output/'progress.json',event)
 with (r.output/'progress.jsonl').open('a') as f:f.write(json.dumps(event)+'\n')

def extend_review(r,body,prior):
 aliases={'I'+str(i+1):p['issue_id'] for i,p in enumerate(prior)}
 body.update(iterative_workflow=True,role=getattr(r,'review_role','correction_review'),analysis_availability=copy.deepcopy(r.analysis_availability),issue_aliases=aliases,
  iterative_prior_issues=[dict(id=k,issue_id=p['issue_id'],last_seen_version=p.get('last_seen_version'),last_seen_sha256=p.get('last_seen_sha256'),finding={key:copy.deepcopy(p.get('finding',p).get(key)) for key in ['category','message','reason','location','expected','suggestion','assessment','evidence'] if key in p.get('finding',p)}) for k,p in zip(aliases,prior)],
  review_conflicts=copy.deepcopy(getattr(r,'review_conflicts_history',[])),unresolved_history=dict(context_questions=copy.deepcopy(r.context_questions),candidate_history=[dict(version=h['version'],sha256=h['sha256'],status=h['status'],findings=[{k:f[k] for k in ['category','message','location','expected','assessment'] if k in f} for f in h['findings']],review_assessment=(h.get('review') or {}).get('assessment')) for h in getattr(r,'iterative_history',[]) ]))
 if r.cfg.get('review_interface'):
  body['review_interface']=r.cfg['review_interface']
  options=interface_options(body)
  body['regulatory_source_options']=[dict(id=e['evidence_id'],file=e['origin'].get('file'),edition=e['origin'].get('edition'),characters=len(e['text'])) for e in body['evidence_catalog']['entries'] if e['kind']=='SOURCE']
  body['technical_finding_options']=[dict(id=a,category=f['category'],message=f['message'],location=f['location'],diagnostic=f['diagnostic'],candidate_version=body['candidate_version'],candidate_sha256=body['candidate_sha256']) for a in options['technical_ids'] for f in body['deterministic_findings'] if f['finding_key']==body['finding_aliases'][a]]
 if r.cfg.get('packet_policy')=='active_findings_v1':
  from .active_packets import extend_review as active_review
  active_review(body,prior,r.review_conflicts_history)
 if r.cfg.get('review_routing'):body['review_routing']=r.cfg['review_routing']
 body['expected_response_schema']=reviewer_schema(r.cfg['review_max_issues'],changes=['C'+str(i+1) for i,_ in enumerate(body['change_manifest'].get('changes',[]))],gaps=['G'+str(i+1) for i,_ in enumerate(body['context'].get('retrieval_gaps',[]))],findings=body['finding_aliases'],questions=[q['id'] for q in body['prior_context_questions']],iterative=True,issues=aliases,final=body['role']=='final_approval',conflicts=[x['id'] for x in body['review_conflicts'] if x['status']=='STILL_UNRESOLVED'],binary=r.cfg.get('review_routing')=='binary_until_final' and body['role']!='final_approval',interface=interface_options(body))

def failure_status(e):
 t=str(e)
 if t=='CAPACITY_RETRY_LIMIT_REACHED':return 'LIMIT_REACHED'
 if t=='FINAL_OUTPUT_RETRY_EXHAUSTED':return 'FINAL_OUTPUT_UNAVAILABLE'
 if any(w in t for w in ['STALE','INTEGRITY','ABSENT','FEEDBACK','TRUNCATED_PREVIOUS','RENDERED_REQUEST']):return 'REQUEST_INTEGRITY_FAILURE'
 if t in ['MODEL_CONTEXT_TOKEN_LIMIT_EXCEEDED_NO_TRUNCATION','VERIFIED_CONTEXT_ACCOUNTING_REQUIRED_NO_DISPATCH']:return 'CAPACITY_STOP'
 if t in ['PROVIDER_CALL_LIMIT_EXHAUSTED','WORKFLOW_TIME_LIMIT_EXHAUSTED','OUTPUT_TOKEN_LIMIT_EXHAUSTED']:return t
 if isinstance(e,(TimeoutError,MemoryError,RecursionError)):return 'RESOURCE_ATTRIBUTION_UNCERTAIN'
 return 'INFRASTRUCTURE_FAILURE'

def technical_check(r,c,rid,fmt):
 started=time.monotonic();progress(r,'check',c.version)
 fs=check(c,r.schema,rid,admission=r.admission_context)
 if fmt:fs.insert(0,finding(c,'RESPONSE_FORMAT_ERROR','Incomplete or ambiguous candidate response',expected='One complete <BEGIN_SHACL> ... <END_SHACL> block',diagnostic=fmt,evidence='Generic output protocol',suggestion='Return the complete latest code with one valid wrapper; preserve obligations.'))
 parsed=not any(f.category=='PARSE_ERROR' for f in fs)
 r.execution_summaries[c.version]=probe_summary(c,reason='Not executed: current format/static blockers prevent a valid engine probe.')
 runtime_complete=False
 if not any(f.blocking for f in fs):
  execution,probe=runtime_probe(c,r.schema);fs+=execution;runtime_complete=not execution
  r.execution_summaries[c.version]=probe_summary(c,probe);write(r.output/f'runtime_probe_{c.version:02d}.json',probe)
 unavailable='UNAVAILABLE_PARSE_ERROR' if not parsed else 'UNAVAILABLE_SHACL_STRUCTURE_ERROR' if any(f.category=='SHACL_STRUCTURE_ERROR' for f in fs) else 'PERFORMED_AS_APPLICABLE_SEE_FINDINGS'
 r.execution_summaries[c.version].update(iterative_workflow=True,technical_findings=[f.asdict() for f in fs])
 r.analysis_availability=dict(turtle_parse='FAILED' if not parsed else 'COMPLETED',response_protocol='FAILED' if fmt else 'COMPLETED',schema_path_unit_checks=unavailable,sparql_analysis=unavailable,engine_probe='COMPLETED' if runtime_complete else 'FAILED' if r.execution_summaries[c.version]['engine_outcome']!='NOT_RUN' else 'NOT_RUN_BLOCKED',regulatory_review='MODEL_ASSESSMENT_ONLY; syntax damage may limit assessability',regulatory_correctness_proven=False)
 technical=dict(candidate_version=c.version,candidate_sha256=c.sha256,qualifies=runtime_complete and not any(f.blocking for f in fs),runtime_complete=runtime_complete,parsed=parsed,analysis_availability=r.analysis_availability,findings=[f.asdict() for f in fs],check_seconds=time.monotonic()-started)
 write(r.output/f'technical_{c.version:02d}.json',technical)
 return fs,technical

def assess_binary(r,c,context,previous,changes,tracker,fs,rid):
 """Ordinary review accepts or returns feedback; uncertainty never hands off early."""
 r.review_role='correction_review'
 if sum(q['route']=='review' for q in r.calls)>=MAX_PRIMARY_REVIEWS:return context,fs,None,'REVIEW_LIMIT_EXHAUSTED',None
 obj,semantic,error=r.review(c,context,previous,changes,tracker,fs)
 if error:return context,fs,None,r.review_failure_outcome,error
 if r.review_blocking_conflicts:return context,fs,None,'REVIEW_PROPOSAL_FAILURE',None
 combined=fs+semantic
 pending=bool(obj.get('material_unchecked') or obj.get('evidence_requests') or unresolved_questions(r.context_questions,context) or any(x['status']=='STILL_UNRESOLVED' for x in r.review_conflicts_history))
 blocked=any(f.blocking for f in combined)
 if obj['assessment']=='APPROVE' and not blocked and not pending:
  return context,combined,obj,'REVIEWER_ACCEPTED',None
 if pending:
  # Retrieval adds evidence and exact diagnostics. Exhaustion/no novelty does not
  # terminate the candidate loop or turn uncertainty into an invented code error.
  requests=obj.get('evidence_requests') or r.resolver.default_requests(context,c)
  context,_=r.retrieve_context(c,context,requests,rid)
 if not combined:
  # Protocol validation normally catches empty REVISE; fail closed if invoked
  # with a forged internal result. Do not manufacture revision authority.
  return context,combined,None,'REVIEW_FEEDBACK_UNAVAILABLE','No validated feedback'
 return context,combined,obj,'CORRECTION_READY',None

def assess(r,c,context,previous,changes,tracker,fs,rid):
 """Technical errors are evidence to review, not an automatic review veto."""
 if r.cfg.get('review_routing')=='binary_until_final':return assess_binary(r,c,context,previous,changes,tracker,fs,rid)
 prior=tracker.prior_semantic_issues();last_valid=None;last_semantic=[]
 for _ in range(3):
  if sum(q['route']=='review' for q in r.calls)>=MAX_PRIMARY_REVIEWS:return context,fs,None,'REVIEW_LIMIT_EXHAUSTED',None
  r.review_role='correction_review'
  obj,semantic,error=r.review(c,context,previous,changes,tracker,fs,prior_override=prior)
  if error:return context,fs+last_semantic,last_valid,r.review_failure_outcome,error
  if r.review_blocking_conflicts:return context,fs+last_semantic,last_valid,'CONFLICT',None
  last_valid=obj;last_semantic=list(semantic)
  combined=fs+semantic
  if any(f.assessment=='UNSUPPORTED_OR_CONTRADICTED_TECHNICAL_CLAIM' for f in semantic):
   context,event=r.retrieve_context(c,context,r.resolver.default_requests(context,c),rid)
   if not event['novel']:return context,combined,obj,'UNRESOLVED_CONTEXT',None
   prior=list({p['issue_id']:p for p in prior+obj['issues']}.values());continue
  pending=obj.get('evidence_requests') or obj.get('material_unchecked') or unresolved_questions(r.context_questions,context)
  if pending:
   context,event=r.retrieve_context(c,context,obj.get('evidence_requests') or r.resolver.default_requests(context,c),rid)
   if not event['novel']:return context,combined,obj,event['status'] if event['status'] in ['CONTEXT_LIMIT_EXHAUSTED','REPEATED_EVIDENCE_REQUEST'] else 'UNRESOLVED_CONTEXT',None
   # Same candidate and latest evidence, no code call consumed by retrieval.
   combined_prior={p['issue_id']:p for p in prior}
   for issue in obj['issues']:combined_prior[issue['issue_id']]=issue
   prior=list(combined_prior.values());continue
  if any(f.blocking and f.category in ['UNRESOLVED_CONTEXT','ACTIVATION_ERROR'] for f in fs):
   addressed={a['finding_key'] for a in obj.get('context_assessments',[]) if a['disposition']=='REPAIRABLE_CODE'}
   if any(f.blocking and f.category in ['UNRESOLVED_CONTEXT','ACTIVATION_ERROR'] and f.key not in addressed for f in fs):return context,combined,obj,'UNRESOLVED_CONTEXT',None
  actionable=[f for f in combined if f.blocking and f.category!='UNRESOLVED_CONTEXT' and f.assessment not in ['RESOURCE_UNCERTAIN','INFRASTRUCTURE_OR_UNKNOWN']]
  if actionable:return context,combined,obj,'CORRECTION_READY',None
  return context,combined,obj,'NO_FURTHER_ACTIONABLE_CORRECTION',None
 return context,combined,obj,'REVIEW_LIMIT_EXHAUSTED',None

def final_assess(r,c,context,previous,changes,tracker,technical,fs,stop):
 metric_start=len(r.response_metrics);started=time.monotonic()
 result=dict(status='APPROVAL_UNAVAILABLE',assessment=None,candidate_version=c.version,candidate_sha256=c.sha256,stop_reason=stop,separate_role_same_model=True,model=r.cfg['model'],no_further_revision=True)
 if stop in FATAL:
  result['reason']='Final request unavailable after terminal capacity, integrity, resource or transport failure.'
 else:
  try:
   r.review_role='final_approval';r.latest_findings=tuple(fs)
   obj,findings,error=r.review(c,context,previous,changes,tracker,fs)
   result.update(review=obj,findings=[f.asdict() for f in findings],error=error,conflicts=r.review_blocking_conflicts)
   if obj is not None and not error and not r.review_blocking_conflicts:
    result.update(status=obj['assessment'],assessment=obj['assessment'])
    if any(f.assessment=='UNSUPPORTED_OR_CONTRADICTED_TECHNICAL_CLAIM' for f in findings):result.update(status='HUMAN_REVIEW_REQUIRED',reason='Final technical claim not established; uncertainty is not a confirmed defect.')
    if obj['assessment']=='APPROVE' and (not technical['qualifies'] or unresolved_questions(r.context_questions,context) or obj['material_unchecked'] or any(x['status']=='STILL_UNRESOLVED' for x in r.review_conflicts_history)):result.update(status='TECHNICALLY_BLOCKED' if not technical['qualifies'] else 'HUMAN_REVIEW_REQUIRED',reason='Model approval cannot override actual technical errors or unresolved material questions.')
  except Exception as e:
   result.update(reason=str(e),failure_status=failure_status(e),no_automatic_retry=True)
 result.update(review_conflicts_history=copy.deepcopy(r.review_conflicts_history),request_metrics=r.response_metrics[metric_start:],elapsed_seconds=time.monotonic()-started)
 write(r.output/'final_approval.json',result);return result

def run(r,rid,*,shared_start=None):
 r.requirement_id=rid;r.workflow_start=time.monotonic();r.iterative_history=[];history=r.iterative_history
 admission=load_admission(r.p,r.cfg,r.schema,rid);write(r.output/'admission_validation.json',admission)
 if not admission['valid']:
  result=blocked_result(r.cfg,rid,admission);write(r.output/'run.json',result);return result
 r.admission_context=copy.deepcopy(admission['context']);context=r.schema.context(rid);context['admission']=copy.deepcopy(r.admission_context)
 context['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.'
 write(r.output/'context.json',context);write(r.output/'source_selection_manifest.json',r.schema.source_manifests[rid])
 files=['schema/Schema_for_NLTL.ttl','schema/term_registry.json','schema/representation_bindings.json','schema/locked_representation_context.jsonld','data/requirements/requirements.json','data/requirements/source_catalog.json','prompts/generator.txt','prompts/reviewer.txt','prompts/repair.txt','prompts/final_approver.txt']+[d['file'] for d in context['source_documents']]
 if r.cfg.get('review_routing')=='binary_until_final':files+=['prompts/iterative_reviewer.txt','prompts/iterative_repair.txt']
 if r.cfg.get('review_interface')=='plain_feedback_v1':files+=['prompts/plain_reviewer.txt','prompts/plain_revision.txt']
 r.input_hashes={n:hashlib.sha256(r.p.path(n).read_bytes()).hexdigest() for n in files};r.input_hashes.update(admission['input_hashes']);write(r.output/'source_input_hashes.json',r.input_hashes)
 settings={k:r.cfg[k] for k in ['model','generation_max_tokens','review_max_tokens']};request=initial_request(r.p,context,settings)
 maximum=1 if r.cfg['method']=='Single-shot' else r.cfg['maximum_candidate_attempts'];tracker=Tracker();old=None;previous=None;c=None;technical={};fs=[];changes={};operational=None;stop='CANDIDATE_LIMIT_EXHAUSTED';counts=dict(technical=0,semantic=0,mixed=0)
 for version in range(1,maximum+1):
  start=time.monotonic();metric_start=len(r.response_metrics);obj=None;error=None
  try:
   if version==1 and shared_start is not None:
    expected=dict(request,model=r.cfg['model'],max_output_tokens=r.cfg['generation_max_tokens'])
    if shared_start['request']!=expected or digest(json.dumps(shared_start['response'],sort_keys=True))!=shared_start['response_sha256']:raise ValueError('SHARED_START_RESPONSE_INTEGRITY_FAILURE')
    response=copy.deepcopy(shared_start['response']);write(r.output/'shared_start.json',dict(request=expected,response=response,response_sha256=shared_start['response_sha256'],physical_call=False))
   else:response=r.dispatch(request,old)
   fmt='Provider output incomplete' if response.get('status')=='incomplete' or response.get('finish_reason') in ['length','max_tokens','max_output_tokens'] else None
   try:code,normalization=normalize(response['text'])
   except WrapperError as e:code=response['text'];normalization=None;fmt=str(e)
   previous=old;c=Candidate(version,code,response['text']);(r.output/f'candidate_{version:02d}.ttl').write_text(code)
   write(r.output/f'candidate_{version:02d}.json',dict(version=version,sha256=c.sha256,parent_version=previous.version if previous else None,parent_sha256=previous.sha256 if previous else None,raw_response_sha256=digest(response['text']),normalization=normalization,origin='SHARED_INITIAL_RESPONSE' if shared_start is not None and version==1 else 'RESPONSE'))
   if r.cfg['method']=='Single-shot':
    history.append(dict(attempt=version,version=version,sha256=c.sha256,status='FORMAT_ERROR' if fmt else 'ORIGINAL_RESPONSE',accepted=None,findings=[],response_format_error=fmt,elapsed_seconds=time.monotonic()-start,request_metrics=r.response_metrics[metric_start:]));stop='SINGLE_SHOT_COMPLETE';break
   changes=manifest(previous,c) if previous else dict(status='INITIAL_CANDIDATE',changes=[])
   write(r.output/f'change_manifest_{version:02d}.json',changes)
   if previous:(r.output/f'diff_{previous.version:02d}_{version:02d}.patch').write_text(changes['diff'])
   fs,technical=technical_check(r,c,rid,fmt)
   if version==maximum:
    obj=None;error=None;stop='FINAL_CANDIDATE_REACHED'
   else:context,fs,obj,stop,error=assess(r,c,context,previous,changes,tracker,fs,rid)
   reconciled,persistent=tracker.observe(c,fs,static_complete=technical['parsed'],review=obj,runtime_complete=technical['runtime_complete'])
   row=dict(attempt=version,version=version,sha256=c.sha256,parent_version=previous.version if previous else None,parent_sha256=previous.sha256 if previous else None,status=stop,accepted=False,technical=technical,findings=[f.asdict() for f in fs],review=obj,reviewer_format_failure=error,changes=reconciled,structural_change_manifest=changes,persistent_failure_summary=persistent,deterministic_check_seconds=technical['check_seconds'],elapsed_seconds=time.monotonic()-start,request_metrics=r.response_metrics[metric_start:])
   history.append(row);write(r.output/'history.json',history);write(r.output/f'findings_{version:02d}.json',row['findings']);write(r.output/f'reconciliation_{version:02d}.json',reconciled);r.latest_findings=tuple(fs)
   if stop!='CORRECTION_READY':break
   if version==maximum:stop='CANDIDATE_LIMIT_EXHAUSTED';break
   if any(f.assessment=='RESOURCE_UNCERTAIN' for f in fs):stop='LOCAL_EXECUTION_UNAVAILABLE';break
   # A failed review never grants repair permission, even for deterministic findings.
   if obj is None:stop='REVIEW_UNAVAILABLE';break
   kind='mixed' if obj['issues'] and not technical['qualifies'] else 'technical' if not technical['qualifies'] else 'semantic'
   if r.cfg.get('review_routing')=='binary_until_final' and any(f.blocking for f in fs) and all(not f.blocking or f.category=='UNRESOLVED_CONTEXT' or f.assessment=='INFRASTRUCTURE_OR_UNKNOWN' for f in fs):kind='uncertainty'
   if r.cfg.get('review_interface')=='plain_feedback_v1':kind='uncertainty' if any(q['status']=='STILL_UNRESOLVED' for q in r.plain_material_context) else 'reviewer_guided'
   counts.setdefault(kind,0);counts[kind]+=1
   if r.cfg.get('review_interface')=='plain_feedback_v1':
    from .plain_feedback import repair_request as plain_repair_request
    request=plain_repair_request(r,context,c,fs)
   else:
    request=repair_request(r.p,context,c,fs,focused=r.cfg.get('packet_policy')=='active_findings_v1',persistent_summary=persistent,context_questions=unresolved_questions(r.context_questions,context,r.execution_summaries[c.version] if r.cfg.get('review_routing')=='binary_until_final' else None),execution=r.execution_summaries[c.version],feedback_policy='Supported corrections and explicit uncertainty only. Resolve from supplied evidence where possible; preserve complete code and unaffected obligations. If genuinely missing information cannot be resolved, keep it explicit and do not invent a mapping, value, conversion or obligation. A complete unchanged candidate is allowed when no safe code correction is supported.' if r.cfg.get('review_routing')=='binary_until_final' else None)
   request['repair_type']=kind
   if r.cfg.get('review_routing')=='binary_until_final' and r.cfg.get('review_interface')!='plain_feedback_v1':request['system']=r.p.path('prompts/iterative_repair.txt').read_text()
   write(r.output/f'feedback_for_candidate_{version+1:02d}.json',request['payload']);old=c
  except Exception as e:
   stop=failure_status(e);operational=dict(status=stop,type=type(e).__name__,diagnostic=str(e),attempt=version,no_automatic_retry=True);write(r.output/'operational_failure.json',operational)
   if c is not None and not any(h['version']==c.version for h in history):history.append(dict(attempt=c.version,version=c.version,sha256=c.sha256,status=stop,accepted=False,technical=technical if technical.get('candidate_version')==c.version else {},findings=[f.asdict() for f in fs if f.version==c.version],review=None,interrupted=True,request_metrics=r.response_metrics[metric_start:]))
   break
 write(r.output/'history.json',history)
 try:r.verify_inputs()
 except Exception as e:stop='REQUEST_INTEGRITY_FAILURE';operational=dict(status=stop,diagnostic=str(e));write(r.output/'operational_failure.json',operational)
 approval=None
 if c is not None and r.cfg['method']=='NLTL' and (r.cfg.get('review_routing')!='binary_until_final' or c.version==maximum and stop=='FINAL_CANDIDATE_REACHED'):
  approval=final_assess(r,c,context,previous,changes,tracker,technical,fs,stop)
  if approval.get('failure_status') in {'LIMIT_REACHED','FINAL_OUTPUT_UNAVAILABLE'}:stop=approval['failure_status']
  # Recheck immutable source identity after the final role, never revalidate the code.
  try:r.verify_inputs()
  except Exception as e:stop='REQUEST_INTEGRITY_FAILURE';approval.update(status='APPROVAL_UNAVAILABLE',reason=str(e));write(r.output/'final_approval.json',approval)
 early_accepted=r.cfg.get('review_routing')=='binary_until_final' and stop=='REVIEWER_ACCEPTED' and stop not in FATAL
 status='ACCEPTED' if early_accepted else 'SINGLE_SHOT_COMPLETE' if r.cfg['method']=='Single-shot' and c else 'ACCEPTED' if approval and approval['status']=='APPROVE' and stop not in FATAL else approval['status'] if approval and stop not in FATAL else stop
 accepted=bool(status=='ACCEPTED');last=dict(version=c.version,sha256=c.sha256,shape=f'candidate_{c.version:02d}.ttl',stop_reason=stop) if c else None
 if c:shutil.copyfile(r.output/f'candidate_{c.version:02d}.ttl',r.output/'last_candidate.ttl')
 delivery=dict(status='ACCEPTED' if accepted else 'NO_VERDICT',version=c.version if accepted else None,sha256=c.sha256 if accepted else None,final_review='NOT_REQUIRED_EARLY_REVIEWER_APPROVAL' if early_accepted else (approval or {}).get('status','NOT_REACHED' if r.cfg.get('review_routing')=='binary_until_final' else 'APPROVAL_UNAVAILABLE'),terminal_reason=stop,selection_basis='Actual last candidate only, final supported approval plus technical eligibility; no evaluation consulted',last_candidate=last,correctness_certified=False)
 if r.cfg.get('review_routing')=='binary_until_final':delivery['selection_basis']='Actual last candidate; supported early reviewer approval or terminal approver approval plus technical eligibility. Last-candidate evaluation is independent of approval.'
 if r.cfg['method']=='Single-shot' and c:
  delivery.update(status='ORIGINAL_SINGLE_SHOT',version=c.version,sha256=c.sha256,final_review='NOT_APPLICABLE',selection_basis='Exact sole initial response; no approval or revision')
 research_last=r.cfg['method']=='NLTL' and r.cfg.get('delivery_policy')=='research_last_candidate'
 research_available=research_last and c is not None and stop!='REQUEST_INTEGRITY_FAILURE'
 if research_last:
  delivery.update(status='RESEARCH_LAST_CANDIDATE' if research_available else 'NO_CANDIDATE',version=c.version if research_available else None,sha256=c.sha256 if research_available else None,approved=accepted,selection_basis='Actual last saved candidate under the frozen research policy; independent of approval and external evaluation scores',output_role='NLTL v2.0 research result')
  if research_available:shutil.copyfile(r.output/f'candidate_{c.version:02d}.ttl',r.output/'nltl_result.ttl')
  write(r.output/'research_result.json',delivery)
 if history and (approval or early_accepted):
  history[-1]['final_approval_status']=approval['status'] if approval else 'NOT_REQUIRED_EARLY_REVIEWER_APPROVAL';history[-1]['accepted']=accepted
  write(r.output/'history.json',history)
 if accepted:shutil.copyfile(r.output/f'candidate_{c.version:02d}.ttl',r.output/'delivered.ttl')
 write(r.output/'delivery.json',delivery)
 result=dict(packet_policy=r.cfg.get('packet_policy'),review_interface=r.cfg.get('review_interface'),version='0.13.2' if r.cfg.get('review_interface')=='plain_feedback_v1' else '0.12.5' if r.cfg.get('packet_policy') else '0.12.3' if r.cfg.get('review_interface')=='diagnostic_refs_v2' else '0.12.2' if r.cfg.get('review_interface') else '0.12.1' if r.cfg.get('review_routing')=='binary_until_final' else '0.12.0',review_routing=r.cfg.get('review_routing'),early_reviewer_acceptance=early_accepted,workflow='iterative_v1',method=r.cfg['method'],model=r.cfg['model'],requirement_id=rid,status=status,stop_reason=stop,shared_start=shared_start is not None,history=history,material_context_history=copy.deepcopy(getattr(r,'plain_material_context',[])),context_questions=copy.deepcopy(r.context_questions),review_conflicts_history=copy.deepcopy(r.review_conflicts_history),candidate_attempts=len(list(r.output.glob('candidate_*.ttl'))),effective_max_candidates=maximum,effective_max_provider_calls=r.cfg['continuation']['max_provider_calls'],repair_counts=counts,repair_calls=sum(q['route'].endswith('repair') for q in r.calls),generation_calls=sum(q['route']=='generation' for q in r.calls),dispatch_attempts=len(r.calls),provider_calls=(r.transport.calls-r.physical_calls_start) if type(getattr(r.transport,'calls',None)) is int else 0,call_counts_by_route={route:sum(q['route']==route for q in r.calls) for route in sorted({q['route'] for q in r.calls})},accepted_version=c.version if accepted else None,evaluation_candidate=c.version if accepted or r.cfg['method']=='Single-shot' and c else None,last_candidate=last,delivery=delivery,final_approval=approval,operational_failure=operational,elapsed_seconds=time.monotonic()-r.workflow_start,token_usage={k:sum((m.get('usage') or {}).get(k,0) or 0 for m in r.response_metrics) for k in ['input_tokens','output_tokens','total_tokens']},request_metrics=r.response_metrics,complete_verification=False,behavioral_gold_consulted=False,finite_budget=dict(code_candidates=10,code_revisions=9,primary_reviews=12,final_assessments=1,response_corrections_per_assessment=1,physical_calls=MAX_CALLS,reserved_output_tokens=MAX_CALLS*16000,capacity_retries_per_request=1,shared_transport_retries_per_request=1,dispatch_seconds=MAX_SECONDS),approval_is_same_model_separate_role=True)
 if research_last:
  result.update(evaluation_candidate=delivery['version'],research_result=delivery,research_output_policy='research_last_candidate')
 if r.cfg.get('pipeline_version'):result['version']=r.cfg['pipeline_version']
 write(r.output/'run.json',result);progress(r,'complete',c.version if c else 0,stop_reason=stop);return result
