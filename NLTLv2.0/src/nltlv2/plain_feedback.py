"""Two-field model response; software-owned identity, logging and revision packets.
No fabricated evidence citations or claim-level verification of free-text feedback.
"""
import copy,json
from .core import finding,digest,write
from .evidence import canonical
from .review_protocol import normalize_response,contract_shape_errors,ReviewerFormatError,response_format

INTERFACE='plain_feedback_v1'
PACKET='revision_context_v1'
MISSING='MISSING INFORMATION:'
RESOLVED='RESOLVED INFORMATION:'

def response_schema(final=False):
 return dict(type='object',properties=dict(decision=dict(type='string',enum=['APPROVE','REJECT','HUMAN_REVIEW_REQUIRED'] if final else ['ACCEPT','REVISE']),feedback=dict(type='string')),required=['decision','feedback'],additionalProperties=False)

def observations(findings):
 # Exact current diagnostics once. IDs/evidence/proposals are audit bookkeeping.
 return [{k:copy.deepcopy(f.asdict()[k]) for k in ['category','message','location','diagnostic','expected','confirmed','assessment','blocking']} for f in findings]

def pending(r):return [copy.deepcopy(x) for x in r.plain_material_context if x['status']=='STILL_UNRESOLVED']
def readable_pending(r):return [dict(missing=x['missing']) for x in pending(r)]

def review(r,c,context,previous,changes,tracker,warnings):
 final=getattr(r,'review_role',None)=='final_approval';r.review_failure_outcome='REVIEWER_FORMAT_FAILURE';r.review_blocking_conflicts=[]
 body=dict(protocol_version=2,review_interface=INTERFACE,role='final_approval' if final else 'correction_review',candidate_version=c.version,candidate_sha256=c.sha256,
  full_candidate=c.code,previous_candidate=None if previous is None else dict(version=previous.version,sha256=previous.sha256,full_code=previous.code),
  context=copy.deepcopy(context),admission_sha256=digest(json.dumps(context.get('admission'),sort_keys=True)),
  technical_diagnostics=observations(warnings),execution_probe={k:copy.deepcopy(v) for k,v in r.execution_summaries[c.version].items() if k!='technical_findings'},
  analysis_availability=copy.deepcopy(r.analysis_availability),latest_changes=dict(status=changes.get('status'),comparison='Compare complete supplied parent and latest code; exact diff is saved in artifacts'),
  previous_review_feedback=(r.latest_plain_review or {}).get('feedback',''),unresolved_material_context=readable_pending(r),expected_response_schema=response_schema(final),
  response_instructions='Return only decision and feedback. Software binds candidate identity and supplied context; do not return F/E/C/G/Q IDs or change/gap/issue arrays. Feedback is a current model assessment, not independently proven correctness. For material missing information begin feedback with MISSING INFORMATION:. To close a previously recorded material concern begin with RESOLVED INFORMATION: and explain the supplied evidence and disposition; remaining concerns must remain explicit. No code repair is permitted by a final assessment.' if final else 'Return only decision and feedback. For REVISE give concise current correction instructions: what/where to change, what to preserve. No F/E/C/G/Q IDs or change/gap/issue arrays. If material information is missing begin feedback with MISSING INFORMATION: and explain what is missing. To close earlier missing information begin with RESOLVED INFORMATION: and explain the evidence/disposition before any remaining corrections. These optional labels are plain text, not extra response fields.')
 if final:body['material_context_history']=[dict(missing=q['missing'],status=q['status'],originating_candidate=q['origin']['candidate_version'],disposition_feedback=(q.get('disposition') or {}).get('feedback'),disposition_is_model_judgment=True) for q in r.plain_material_context]
 body['packet_sha256']=digest(canonical(body));r.active_review_body=copy.deepcopy(body)
 write(r.output/f'review_state_{r.sequence+1:03d}.json',body)
 request=dict(route='review_final_approval' if final else 'review',system=r.p.path('prompts/final_approver.txt' if final else 'prompts/plain_reviewer.txt').read_text(),user=json.dumps(body,ensure_ascii=False))
 fmt=response_format(r.cfg,schema=body['expected_response_schema'])
 if fmt:request['response_format']=fmt
 for retry in range(r.cfg['review_format_retries']+1):
  response=r.dispatch(request,c)
  try:
   _,normalization=normalize_response(response);obj=normalization['normalized_response'];errors=contract_shape_errors(obj,body['expected_response_schema'])
   if not errors:
    decision=obj['decision'];feedback=obj['feedback'];missing_lines=[i for i,line in enumerate(feedback.splitlines()) if line.lstrip().casefold().startswith(MISSING.casefold())];missing=bool(missing_lines);resolved=feedback.lstrip().casefold().startswith(RESOLVED.casefold())
    lines=feedback.splitlines();missing_text=('\n'.join([lines[missing_lines[0]].lstrip()[len(MISSING):].strip()]+lines[missing_lines[0]+1:]).strip()) if missing else ''
    resolved_part='\n'.join(lines[:missing_lines[0]]) if resolved and missing else feedback
    resolved_text=resolved_part.lstrip()[len(RESOLVED):].strip() if resolved else ''
    def invalid(code,expected):errors.append(dict(code=code,path='$.feedback',expected=expected,observed=feedback,category='MALFORMED_STRUCTURE'))
    if decision in ['REVISE','REJECT','HUMAN_REVIEW_REQUIRED'] and not feedback.strip():invalid('EMPTY_ACTIONABLE_FEEDBACK','A nonempty correction or final concern explanation')
    if missing and not missing_text or resolved and not resolved_text:invalid('EMPTY_CONTEXT_EXPLANATION','Explain material missing information or its supported disposition')
    if final and decision=='REJECT' and feedback.lstrip().casefold().startswith(MISSING.casefold()):invalid('UNCERTAINTY_IS_NOT_CONFIRMED_REJECTION','Use HUMAN_REVIEW_REQUIRED for missing material information; REJECT requires a specific supported defect, not uncertainty alone')
    if decision in ['ACCEPT','APPROVE'] and missing:invalid('CONTRADICTORY_ACCEPTANCE','Missing material information cannot accompany acceptance')
    if not final and decision=='ACCEPT' and any(f.blocking for f in warnings):invalid('ACCEPT_WITH_TECHNICAL_BLOCKERS','Use REVISE with supported corrections or explicit uncertainty; unavailable execution is not success')
    if not final and decision=='ACCEPT' and pending(r) and not resolved:invalid('UNRESOLVED_INFORMATION_NEEDS_DISPOSITION','Use REVISE or explain a supported disposition beginning RESOLVED INFORMATION:')
   if errors:
    first=errors[0];e=ReviewerFormatError(first['code'],first['path'],first['expected'],first.get('observed'),first['category']);e.errors=errors;raise e
   # Commit state ONLY after the entire response passes protocol validation.
   audit=dict(interface=INTERFACE,candidate_version=c.version,candidate_sha256=c.sha256,context_sha256=digest(canonical(context)),role=body['role'],decision=decision,feedback=feedback,response_sha256=digest(response['text']),sequence=r.sequence,provenance_bound=True,claim_level_citations_mechanically_verified=False,interpretation_is_model_judgment=True)
   if resolved:
    for q in r.plain_material_context:
     if q['status']=='STILL_UNRESOLVED':q.update(status='MODEL_DISPOSITION_RECORDED',disposition=copy.deepcopy(audit))
   if missing:
    text=missing_text;key=digest(text)
    if not any(x['key']==key and x['status']=='STILL_UNRESOLVED' for x in r.plain_material_context):r.plain_material_context.append(dict(key=key,missing=text,status='STILL_UNRESOLVED',origin=copy.deepcopy(audit)))
   r.latest_plain_review=audit;write(r.output/'plain_material_context.json',r.plain_material_context);write(r.output/'latest_plain_review.json',audit)
   remaining=pending(r);unchecked=[dict(scope=q['missing'],material=True,reason='Recorded material concern requires a supported disposition; not erased by omission.') for q in remaining]
   fs=[];issues=[]
   if not final and decision=='REVISE':
    f=finding(c,'REVIEWER_FEEDBACK',feedback,expected='Apply supported current corrections; preserve unaffected obligations',suggestion=feedback,evidence=json.dumps(dict(review_response_sha256=audit['response_sha256'],context_sha256=audit['context_sha256'],interpretation_is_model_judgment=True)),confirmed=False,diagnostic=feedback,contract_id=INTERFACE,obligation_id='current-review-feedback',check_id='whole-candidate-review',assessment='MODEL_FEEDBACK')
    fs.append(f);issues.append(dict(issue_id=f.obligation_id,category='REVIEWER_FEEDBACK',reason=feedback,suggestion=feedback))
   if remaining:
    fs.append(finding(c,'UNRESOLVED_CONTEXT','; '.join(q['missing'] for q in remaining),expected='Resolve material context with evidence; no guessed code changes',suggestion='Use supplied context and bounded retrieval. Preserve uncertainty and complete current code when no safe correction is supported.',confirmed=False,diagnostic=feedback or 'Material context remains unresolved',contract_id=INTERFACE,obligation_id='material-context',check_id='unresolved-material-context',assessment='MATERIAL_REVIEW_UNCERTAINTY'))
   assessment='APPROVE' if decision=='ACCEPT' else decision
   normalized=dict(assessment=assessment,decision=decision,feedback=feedback,issues=issues,material_unchecked=unchecked,evidence_requests=[],reconciliations=[dict(issue_id=p['issue_id'],state='RESOLVED',reason='Latest full-candidate model review accepts the candidate; not independent correctness proof.') for p in tracker.prior_semantic_issues()] if decision=='ACCEPT' else [],conflict_dispositions=[],simple_review=audit)
   write(r.output/f'review_validated_{r.sequence:03d}.json',dict(review=normalized,findings=[f.asdict() for f in fs],software_envelope=audit))
   return normalized,fs,None
  except ReviewerFormatError as e:
   errors=getattr(e,'errors',[e.details]);write(r.output/f'reviewer_format_failure_{r.sequence:03d}.json',dict(validation_errors=errors,raw_response=response,candidate_version=c.version,sha256=c.sha256,not_regulatory_rejection=True,failed_response_committed=False))
   if retry==r.cfg['review_format_retries']:return None,[],str(e)
   retry_body=copy.deepcopy(body);retry_body['format_feedback']=dict(rejected_response=response['text'],validation_errors=errors,instruction='Correct only the two-field response for the SAME code and supplied context. Return decision and feedback. No code rewrite, invented findings or extra fields. Invalid output does not authorize repairs or close material concerns.')
   request=dict(request,route='review_final_approval_retry' if final else 'review_format_retry',user=json.dumps(retry_body,ensure_ascii=False))

def repair_request(r,context,c,findings):
 review=r.latest_plain_review
 if not review or review['candidate_version']!=c.version or review['candidate_sha256']!=c.sha256 or review['decision']!='REVISE':raise ValueError('STALE_OR_UNAUTHORIZED_REVIEW_FEEDBACK')
 ctx=copy.deepcopy(context);ctx.pop('examples',None)
 payload=dict(protocol_version=2,packet_policy=PACKET,task='revise_previous_candidate',candidate_version=c.version,candidate_sha256=c.sha256,admission_sha256=digest(json.dumps(context.get('admission'),sort_keys=True)),
  context=ctx,previous_candidate=c.code,reviewer_feedback=review['feedback'],technical_diagnostics=observations([f for f in findings if f.contract_id!=INTERFACE]),
  unresolved_material_context=readable_pending(r),preserve='Preserve unaffected code and regulatory obligations. Do not change source, schema, units, mappings or the approved admission to silence an error. Missing information remains explicit; unchanged complete code is allowed when no safe correction is supported.')
 payload['repair_packet_sha256']=digest(canonical(payload))
 return dict(route='targeted_repair',system=r.p.path('prompts/plain_revision.txt').read_text(),payload=payload,user=json.dumps(payload,ensure_ascii=False))

def assert_repair(request,c,findings):
 p=request['payload'];code=p.get('previous_candidate')
 if code!=c.code or p.get('candidate_version')!=c.version or p.get('candidate_sha256')!=c.sha256 or digest(code)!=c.sha256:raise ValueError('ABSENT_STALE_OR_TRUNCATED_PREVIOUS_CODE')
 if json.loads(request['user'])!=p:raise ValueError('RENDERED_REQUEST_PAYLOAD_MISMATCH')
 if not {'requirement','source_documents','schema_terms','ontology_evidence','termOwners','modelPaths','quantityEncoding','contract','admission','scope'}<=set(p.get('context',{})):raise ValueError('ABSENT_REVISION_CONTEXT')
 if p.get('admission_sha256')!=digest(json.dumps(p['context']['admission'],sort_keys=True)):raise ValueError('ADMISSION_REQUEST_INTEGRITY_FAILURE')
 if any(f.version!=c.version or f.candidate_sha256!=c.sha256 for f in findings):raise ValueError('STALE_FEEDBACK')
 feedback=[f.message for f in findings if f.assessment=='MODEL_FEEDBACK']
 if feedback!=[p.get('reviewer_feedback')] or not p.get('reviewer_feedback','').strip():raise ValueError('FEEDBACK_NOT_IDENTICAL_TO_LATEST_REVIEW')
 if p.get('technical_diagnostics')!=observations([f for f in findings if f.contract_id!=INTERFACE]):raise ValueError('FEEDBACK_NOT_IDENTICAL_TO_LATEST_CHECK_REPORT')
 if digest(canonical({k:v for k,v in p.items() if k!='repair_packet_sha256'}))!=p.get('repair_packet_sha256'):raise ValueError('REPAIR_CONTEXT_INTEGRITY_FAILURE')
 return dict(previous_code_full=True,version=c.version,sha256=c.sha256,feedback_same_version=True,reviewer_feedback_exact=True,revision_context_full=True,route=request['route'])
