from __future__ import annotations
import json,time,copy,hashlib
from .core import GenerationProject,Candidate,finding,normalize,WrapperError,write
from .schema import Schema
from .admission import load_admission,blocked_result,target_findings
from .checks import check,runtime_probe
from .change_review import manifest
from .tracking import Tracker
from .context_resolution import Resolver,unresolved_questions,remember_question_review,record_question_retrieval
from .review_protocol import normalize_response,response_format,reviewer_schema,contract_instructions,response_correction_instruction
from .prompt_accounting import measure
from .evidence import evidence_catalog,review_binding,assert_review_packet,probe_summary,CITATION_FORMAT
from .requests import compact_review,review_base,concise_findings,review_proposal_routing
from .requests import initial_request,repair_request,assert_integrity,parse_review,ReviewerFormatError,review_conflicts
class Runner:
 def __init__(self,project,config,transport,output):
  self.p=GenerationProject(project.root);self.cfg=copy.deepcopy(config);self.transport=transport;self.output=output;self.schema=Schema(self.p);self.sequence=0;self.latest_findings=();self.calls=[];self.response_metrics=[];self.input_hashes={};self.resolver=Resolver(self.schema,self.cfg);self.controller_transitions=[];self.execution_summaries={};self.active_review_body=None;self.context_questions={};self.physical_calls_start=getattr(transport,'calls',None) if isinstance(getattr(transport,'calls',None),int) else None
  self.contract_version=config.get('review_contract_version',4)
  if self.contract_version not in [3,4] or self.contract_version==3 and (getattr(transport,'is_live',False) or config.get('network_enabled')):raise ValueError('LEGACY_REVIEW_CONTRACT_OFFLINE_ONLY')
  if config.get('workflow')=='iterative_v1':
   from .iterative import configure
   configure(self)
  elif config.get('repair_limits',dict(technical=1,semantic=1,total=2))!=dict(technical=1,semantic=1,total=2):raise ValueError('INVALID_REPAIR_LIMITS')
  if config.get('workflow')!='iterative_v1':self.cfg['maximum_candidate_attempts']=min(self.cfg.get('maximum_candidate_attempts',3),3)
  self.cfg['review_format_retries']=min(self.cfg.get('review_format_retries',1),1)
  if config.get('workflow')!='iterative_v1':self.resolver.policy['max_reviews_per_run']=min(self.resolver.policy['max_reviews_per_run'],4)
  self.resolver.policy['max_reviews_per_candidate']=min(self.resolver.policy['max_reviews_per_candidate'],3)
  self.resolver.policy['max_rounds']=min(self.resolver.policy['max_rounds'],2)
  if config.get('seed_candidate') or config.get('fresh_regeneration'):raise ValueError('LEGACY_MODE_FORBIDDEN')
  if config['method']=='NLTL' and not config.get('semantic_review'):raise ValueError('SOURCE_REVIEW_REQUIRED')
 def verify_inputs(self):
  for name,sha in self.input_hashes.items():
   if hashlib.sha256(self.p.path(name).read_bytes()).hexdigest()!=sha:raise ValueError('SOURCE_INPUT_INTEGRITY_FAILURE '+name)
 def dispatch(self,request,latest=None):
  limit=self.cfg['continuation']['max_provider_calls'] if self.cfg.get('workflow')=='iterative_v1' else min(self.cfg.get('continuation',{}).get('max_provider_calls',11),11)
  if limit is not None:
   if type(limit) is not int or limit<1:raise ValueError('INVALID_PROVIDER_CALL_CAP')
   if len(self.calls)>=limit:raise RuntimeError('PROVIDER_CALL_LIMIT_EXHAUSTED')
  self.verify_inputs()
  body=json.loads(request['user']);body=body.get('original_request',body)
  supplied=body.get('context',{}).get('admission') if request['route'] in ['generation','review','review_format_retry'] else body.get('admission')
  if body.get('protocol_version')==2:
   if body.get('admission_sha256')!=hashlib.sha256(json.dumps(self.admission_context,sort_keys=True).encode()).hexdigest():raise ValueError('ADMISSION_REQUEST_INTEGRITY_FAILURE')
  elif supplied!=self.admission_context:raise ValueError('ADMISSION_REQUEST_INTEGRITY_FAILURE')
  if self.cfg.get('workflow')=='iterative_v1':
   from .iterative import progress,MAX_SECONDS
   if time.monotonic()-getattr(self,'workflow_start',time.monotonic())>=MAX_SECONDS:raise RuntimeError('WORKFLOW_TIME_LIMIT_EXHAUSTED')
   progress(self,request['route'],latest.version+1 if latest is not None and request['route'].endswith('repair') else latest.version if latest is not None else 1)
  self.sequence+=1;request=dict(request,model=self.cfg['model'],max_output_tokens=self.cfg['review_max_tokens'] if request['route'].startswith('review') else self.cfg['generation_max_tokens'])
  if latest is not None:
   if (self.output/f'candidate_{latest.version:02d}.ttl').read_text()!=latest.code:raise ValueError('PRECEDING_CANDIDATE_ARTIFACT_STALE')
   if request['route'].endswith('repair'):write(self.output/f'request_{self.sequence:03d}_integrity.json',assert_integrity(request,latest,self.latest_findings))
   if request['route'].startswith('review'):
    data=json.loads(request['user']);data=data.get('original_request',data)
    if review_base(data)!=self.active_review_body:raise ValueError('REVIEW_RETRY_STATE_INTEGRITY_FAILURE')
    assert_review_packet(data,latest)
    if data['candidate_version']!=latest.version or data['candidate_sha256']!=latest.sha256 or data['full_candidate']!=latest.code:raise ValueError('STALE_REVIEW_CANDIDATE')
  write(self.output/f'request_{self.sequence:03d}_sizes.json',measure(request));write(self.output/f'request_{self.sequence:03d}.json',request);(self.output/f'request_{self.sequence:03d}.rendered.txt').write_text(request['system']+'\n\n--- USER ---\n'+request['user']);self.calls.append(request)
  response=self.transport.dispatch(request,latest,self.latest_findings);write(self.output/f'response_{self.sequence:03d}.json',response)
  self.response_metrics.append(dict(sequence=self.sequence,route=request['route'],repair_type=request.get('repair_type'),usage=response.get('usage',{}),elapsed_seconds=response.get('elapsed_seconds',0)));return response
 def review(self,c,context,previous,changes,tracker,warnings,prior_override=None):
  if self.cfg.get('review_interface')=='plain_feedback_v1':
   from .plain_feedback import review
   return review(self,c,context,previous,changes,tracker,warnings)
  self.review_failure_outcome='REVIEWER_FORMAT_FAILURE';self.review_blocking_conflicts=[];proposal_correction_seen=False
  prior=copy.deepcopy(tracker.prior_semantic_issues() if prior_override is None else prior_override);body=dict(context=context,candidate_version=c.version,candidate_sha256=c.sha256,full_candidate=c.code,previous_candidate=None if previous is None else dict(version=previous.version,sha256=previous.sha256,full_code=previous.code),change_manifest=changes,prior_issues=prior,static_warnings=[f.asdict() for f in warnings if not f.blocking],deterministic_findings=[dict(f.asdict(),finding_key=f.key) for f in warnings],acceptance_blockers=[dict(f.asdict(),finding_key=f.key) for f in warnings if f.blocking],max_issues=self.cfg['review_max_issues'],expected_response_schema={})
  body['prior_context_questions']=unresolved_questions(self.context_questions,context,self.execution_summaries.get(c.version) if self.cfg.get('review_routing')=='binary_until_final' else None) if self.contract_version==4 else []
  if self.cfg.get('packet_policy')=='active_findings_v1':
   from .active_packets import active_questions
   body['prior_context_questions']=active_questions(body['prior_context_questions'])
  body['question_snapshot_sha256']=hashlib.sha256(json.dumps(body['prior_context_questions'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
  body['review_contract_version']=self.contract_version
  body['finding_aliases']={'F'+str(i+1):f.key for i,f in enumerate(warnings) if f.blocking}
  body['expected_response_schema']=reviewer_schema(self.cfg['review_max_issues'],primary_clause=context['requirement']['clause'],changes=['C'+str(i+1) for i,_ in enumerate((changes or {}).get('changes',[]))],gaps=['G'+str(i+1) for i,_ in enumerate(context.get('retrieval_gaps',[]))],findings=body['finding_aliases'],version=self.contract_version,questions=[q['id'] for q in body['prior_context_questions']])
  execution=self.execution_summaries.get(c.version,probe_summary(c))
  body.update(protocol_version=2,concise_findings=concise_findings(warnings),**review_binding(c,context,prior,previous,changes,execution,questions=body['prior_context_questions']),execution_probe=copy.deepcopy(execution),evidence_catalog=evidence_catalog(context,execution),citation_format=CITATION_FORMAT)
  if self.cfg.get('workflow')=='iterative_v1':
   from .iterative import extend_review
   extend_review(self,body,prior)
  wire=compact_review(body);self.active_review_body=copy.deepcopy(wire);assert_review_packet(wire,c)
  write(self.output/f'review_state_{self.sequence+1:03d}.json',body)
  write(self.output/f'review_packet_{self.sequence+1:03d}_evidence.json',body['evidence_catalog'])
  final=getattr(self,'review_role',None)=='final_approval'
  request=dict(route='review_final_approval' if final else 'review',system=self.p.path('prompts/final_approver.txt' if final else 'prompts/iterative_reviewer.txt' if self.cfg.get('review_routing')=='binary_until_final' else 'prompts/reviewer.txt').read_text(),user=json.dumps(wire,ensure_ascii=False))
  fmt=response_format(self.cfg,schema=body['expected_response_schema'])
  if fmt:request['response_format']=fmt
  for retry in range(self.cfg['review_format_retries']+1):
   response=self.dispatch(request,c)
   try:
    _,normalization=normalize_response(response);write(self.output/f'reviewer_normalized_{self.sequence:03d}.json',{k:v for k,v in normalization.items() if k!='raw_text'})
    obj,fs=parse_review(response,c,context,self.cfg['review_max_issues'],previous=previous,changes=changes,prior_issues=prior,request_body=body)
    routing=review_proposal_routing(obj,self.schema,context['requirement']['id'],context,candidate=c)
    write(self.output/f'reviewer_proposal_validation_{self.sequence:03d}.json',routing)
    if routing['blocking'] and self.cfg.get('review_routing')=='binary_until_final' and not final:
     errors=[dict(code=x['code'],path=x['path'],expected='Use only explicitly supplied proposal mappings, omit optional unsupported proposal metadata, or describe the uncertainty as REVISE feedback; never invent a mapping.',observed=x,category='REVIEWER_PROPOSAL_ERROR') for x in routing['blocking']]
     first=errors[0];e=ReviewerFormatError(first['code'],first['path'],first['expected'],first['observed'],first['category']);e.errors=errors;e.details=dict(first,validation_errors=errors);raise e
    if routing['blocking']:
     if self.cfg.get('workflow')=='iterative_v1':
      event=dict(id='R'+str(len(self.review_conflicts_history)+1),status='STILL_UNRESOLVED',candidate_version=c.version,candidate_sha256=c.sha256,review_sequence=self.sequence,role=getattr(self,'review_role','correction_review'),raw_response_sha256=hashlib.sha256(response['text'].encode()).hexdigest(),conflicts=copy.deepcopy(routing['blocking']),not_accepted_findings=True,repair_authorized=False,meaning='Unaccepted reviewer proposal/representation concern. Its allegations are not confirmed defects; materiality and disposition must be explicitly assessed against current supplied evidence.')
      self.review_conflicts_history.append(event);write(self.output/'review_conflicts_history.json',self.review_conflicts_history)
     self.review_blocking_conflicts=routing['blocking'];return None,[],None
    if routing['correctable']:
     errors=routing['correctable'];first=errors[0];e=ReviewerFormatError(first['code'],first['path'],first['expected'],first['observed'],first['category']);e.errors=errors;e.details=dict(first,validation_errors=errors);raise e
    from .checks import reconcile_technical_claims
    fs,technical_claims=reconcile_technical_claims(c,fs,warnings,execution,allow_addressed=True) if self.cfg.get('workflow')=='iterative_v1' else reconcile_technical_claims(c,fs,warnings,execution)
    write(self.output/f'reviewer_technical_reconciliation_{self.sequence:03d}.json',technical_claims)
    if self.contract_version==4:
     self.context_questions=remember_question_review(self.context_questions,obj,c,dict(request_id=body['review_request_id'],sequence=self.sequence,response_sha256=hashlib.sha256(response['text'].encode()).hexdigest()),body['evidence_catalog'])
     write(self.output/'context_questions.json',self.context_questions)
    if self.cfg.get('workflow')=='iterative_v1':
     for disposition in obj.get('conflict_dispositions',[]):
      event=next(x for x in self.review_conflicts_history if x['id']==disposition['id'])
      event['status']=disposition['disposition'];event.setdefault('dispositions',[]).append(dict(disposition,review_sequence=self.sequence,candidate_version=c.version,candidate_sha256=c.sha256,interpretation_is_model_judgment=True))
     write(self.output/'review_conflicts_history.json',self.review_conflicts_history)
    write(self.output/f'review_validated_{self.sequence:03d}.json',dict(review=obj,findings=[f.asdict() for f in fs],candidate_sha256=c.sha256,interpretation_is_not_independent_proof=True))
    return obj,fs,None
   except ReviewerFormatError as e:
    errors=getattr(e,'errors',[e.details]);proposal=any(x.get('category')=='REVIEWER_PROPOSAL_ERROR' for x in errors);proposal_correction_seen|=proposal
    integrity=any(x.get('category')=='REQUEST_VERSION_BINDING' or x.get('code','').startswith('STALE_') or 'INTEGRITY' in x.get('code','') for x in errors)
    outcome='REQUEST_INTEGRITY_FAILURE' if integrity else 'REVIEWER_PROPOSAL_CORRECTION_EXHAUSTED' if proposal_correction_seen else 'REVIEWER_FORMAT_FAILURE'
    write(self.output/f'reviewer_format_failure_{self.sequence:03d}.json',dict(error=str(e),error_details=e.details,validation_errors=errors,original_prior_issues=prior,raw_response=response,candidate_version=c.version,sha256=c.sha256,not_regulatory_rejection=True,correction_kind='PROPOSAL' if proposal else 'FORMAT',terminal_integrity=integrity,response_correction_index=retry,outcome_if_terminal=outcome))
    if integrity or retry==self.cfg['review_format_retries']:
     self.review_failure_outcome=outcome;return None,[],str(e)
    feedback=dict(preserve_valid_fields=True,rejected_response=response['text'],rejected_response_is_not_prior_state=True,validation_errors=errors,allowed_reconciliation_ids=[x['issue_id'] for x in prior],failed_review_is_not_prior_state=True,correction_kind='PROPOSAL' if proposal else 'FORMAT',shared_response_correction_allowance=True,instruction=response_correction_instruction(errors))
    if self.cfg.get('review_interface') in ['diagnostic_refs_v1','diagnostic_refs_v2']:
     feedback['instruction']+=' Preserve already-valid fields, particularly evidence IDs. TECHNICAL issues must use finding=<supplied F ID>, description and ordinary suggestion; omit evidence/location for that form. REGULATORY issues use supplied E IDs and one-based inclusive LINE ranges only. Never replace an ID with a diagnostic sentence.'
     feedback['technical_finding_options']=body.get('technical_finding_options',[])
     if self.cfg.get('review_interface')=='diagnostic_refs_v2':
      feedback['regulatory_source_options']=body.get('regulatory_source_options',[])
      feedback['instruction']+=' For REGULATORY issues source is mandatory and must be one of regulatory_source_options. A schema or RDF_FACT E ID cannot be the source. Omit a redundant regulatory issue if it merely restates an obligation rather than identifying a supported code defect.'
    if self.contract_version==4:feedback.pop('allowed_reconciliation_ids',None)
    retry_body=copy.deepcopy(wire);retry_body['format_feedback']=feedback
    request=dict(request,route='review_final_approval_retry' if final else 'review_format_retry',user=json.dumps(retry_body,ensure_ascii=False))

 def transition(self,c,state,**details):
  self.controller_transitions.append(dict(state=state,candidate_version=c.version,candidate_sha256=c.sha256,**details));write(self.output/'controller_transitions.json',self.controller_transitions)
 def retrieve_context(self,c,context,requests,rid):
  self.transition(c,'RETRIEVE_CONTEXT',requests=requests)
  context,event=self.resolver.resolve(context,requests,rid);self.input_hashes.update(self.resolver.input_hashes);write(self.output/'retrieved_input_hashes.json',self.resolver.input_hashes)
  event=dict(event,request_round_performed='round' in event,round=event.get('round',self.resolver.rounds+1),requests=event.get('requests',requests))
  artifact=f'context_retrieval_{len(self.resolver.events):02d}_{len(self.controller_transitions):02d}.json'
  self.context_questions=record_question_retrieval(self.context_questions,event,artifact);write(self.output/'context_questions.json',self.context_questions)
  write(self.output/artifact,event);write(self.output/'resolved_context.json',context);write(self.output/'retrieval_ledger.json',self.resolver.events)
  self.transition(c,event['status'],novel=event['novel'])
  return context,event
 def assess_candidate(self,c,context,previous,changes,tracker,findings,rid):
  base=list(findings);self.transition(c,'CHECK_COMPLETE',blocking=[f.key for f in base if f.blocking]);policy=self.resolver.policy
  hard=[f for f in base if f.blocking and f.category not in ['ACTIVATION_ERROR','UNRESOLVED_CONTEXT']]
  if hard:return context,base,None,None,[],'CODE_FAILURE'
  context_blockers=[f for f in base if f.blocking]
  if context_blockers or context.get('unresolvedSourceContext'):
   context,_=self.retrieve_context(c,context,self.resolver.default_requests(context,c),rid)
  prior=tracker.prior_semantic_issues();obj=None;semantic=[];error=None;conflicts=[];last_valid=None;last_semantic=[]
  for round_index in range(policy['max_reviews_per_candidate']):
   if sum(x['route']=='review' for x in self.calls)>=policy['max_reviews_per_run']:
    self.transition(c,'REVIEW_LIMIT_EXHAUSTED');return context,base+semantic,obj,error,conflicts,'CONTEXT_LIMIT_EXHAUSTED'
   self.transition(c,'REVIEW',review_round=round_index+1,code_unchanged=True)
   obj,semantic,error=self.review(c,context,previous,changes,tracker,base,prior_override=prior)
   if error:
    if not any(f.category=='UNRESOLVED_CONTEXT' and f.blocking for f in last_semantic):
     for q in unresolved_questions(self.context_questions,context):last_semantic.append(finding(c,'UNRESOLVED_CONTEXT',q['missing'],expected='Explicit supported question disposition',evidence=json.dumps(q),suggestion='Resolve or withdraw with evidence; do not assume resolution.',location='context question '+q['id'],confirmed=False,obligation_id=q['id'],assessment='MATERIAL_REVIEW_UNCERTAINTY'))
    self.transition(c,self.review_failure_outcome,unresolved_valid_feedback_preserved=bool(last_semantic));return context,base+last_semantic,last_valid,error,[],self.review_failure_outcome
   conflicts=self.review_blocking_conflicts
   if conflicts:self.transition(c,'CONFLICT');return context,base,None,None,conflicts,'CONFLICT'
   last_valid=obj;last_semantic=list(semantic)
   if any(f.assessment=='UNSUPPORTED_OR_CONTRADICTED_TECHNICAL_CLAIM' for f in semantic):
    self.transition(c,'UNRESOLVED_CONTEXT',reason='Technical model claim lacks deterministic support; code unchanged')
    return context,base+semantic,obj,None,[],'UNRESOLVED_CONTEXT'
   requests=obj.get('evidence_requests',[])
   pending=obj['decision'] in ['REQUEST_EVIDENCE','UNRESOLVED'] or bool(obj.get('material_unchecked'))
   if requests or pending:
    context,event=self.retrieve_context(c,context,requests or self.resolver.default_requests(context,c),rid)
    if not event['novel']:
     stop=event['status'] if event['status'] in ['CONTEXT_LIMIT_EXHAUSTED','REPEATED_EVIDENCE_REQUEST'] else 'UNRESOLVED_CONTEXT'
     if self.controller_transitions[-1]['state']!=stop:self.transition(c,stop)
     return context,base+semantic,obj,None,[],stop
    combined={x['issue_id']:x for x in prior}
    for issue in obj.get('issues',[]):combined[issue['issue_id']]=issue
    prior=list(combined.values());continue
   if obj['decision']=='ACCEPT':
    status='UNRESOLVED_CONTEXT' if context_blockers else 'ACCEPTED';self.transition(c,status,reason='Static blockers cannot be erased by reviewer ACCEPT' if context_blockers else 'Checks plus grounded review')
    return context,base+semantic,obj,None,[],status
   if context_blockers:
    assessments={x['finding_key']:x for x in obj.get('context_assessments',[])}
    repairable=all(assessments.get(f.key,{}).get('disposition')=='REPAIRABLE_CODE' for f in context_blockers) and not any(f.category=='UNRESOLVED_CONTEXT' for f in semantic)
    if not repairable:self.transition(c,'UNRESOLVED_CONTEXT',reason='Missing information/unsupported activation cannot be changed by assumption');return context,base+semantic,obj,None,[],'UNRESOLVED_CONTEXT'
   self.transition(c,'REPAIR_PROPOSED',assessment='Source-grounded model interpretation, not verified authorization; code remains unchanged until a bounded repair call')
   return context,base+semantic,obj,None,[],'REJECTED'
  self.transition(c,'REVIEW_LIMIT_EXHAUSTED');return context,base+semantic,obj,error,conflicts,'CONTEXT_LIMIT_EXHAUSTED'
 def run(self,rid,*,shared_start=None):
  if self.cfg.get('workflow')=='iterative_v1':
   from .iterative import run
   return run(self,rid,shared_start=shared_start)
  admission=load_admission(self.p,self.cfg,self.schema,rid);write(self.output/'admission_validation.json',admission)
  if not admission['valid']:
   result=blocked_result(self.cfg,rid,admission);write(self.output/'run.json',result);return result
  self.admission_context=copy.deepcopy(admission['context'])
  context=self.schema.context(rid);context['admission']=copy.deepcopy(self.admission_context);context['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.';write(self.output/'context.json',context);write(self.output/'source_selection_manifest.json',self.schema.source_manifests[rid])
  files=['schema/Schema_for_NLTL.ttl','schema/term_registry.json','schema/representation_bindings.json','schema/locked_representation_context.jsonld','data/requirements/requirements.json','data/requirements/source_catalog.json','prompts/generator.txt','prompts/reviewer.txt','prompts/repair.txt']+[d['file'] for d in context['source_documents']]
  self.input_hashes={name:hashlib.sha256(self.p.path(name).read_bytes()).hexdigest() for name in files};self.input_hashes.update(admission['input_hashes']);write(self.output/'source_input_hashes.json',self.input_hashes)
  settings={k:self.cfg[k] for k in ['model','generation_max_tokens','review_max_tokens']};request=initial_request(self.p,context,settings);maximum=1 if self.cfg['method']=='Single-shot' else min(self.cfg['maximum_candidate_attempts'],3)
  start=time.monotonic();repair_counts=dict(technical=0,semantic=0);pending_repair_type=None;history=[];old=None;tracker=Tracker();operational=None;status='ATTEMPT_LIMIT_EXHAUSTED'
  for attempt in range(1,maximum+1):
   attempt_start=time.monotonic();metrics_start=len(self.response_metrics);c=None;technical=None;fs=[];changes=None
   try:
    if attempt==1 and shared_start is not None:
     expected=dict(request,model=self.cfg['model'],max_output_tokens=self.cfg['generation_max_tokens'])
     if shared_start['request']!=expected:raise ValueError('SHARED_START_REQUEST_INTEGRITY_FAILURE')
     response=copy.deepcopy(shared_start['response'])
     if hashlib.sha256(json.dumps(response,sort_keys=True).encode()).hexdigest()!=shared_start['response_sha256']:raise ValueError('SHARED_START_RESPONSE_INTEGRITY_FAILURE')
     write(self.output/'shared_start.json',dict(request=expected,response=response,response_sha256=shared_start['response_sha256'],physical_call=False))
    else:
     if pending_repair_type:repair_counts[pending_repair_type]+=1
     response=self.dispatch(request,old)
    raw=response['text'];fmt=None;normalization=None
    if response.get('status')=='incomplete' or response.get('finish_reason') in ['length','max_tokens','max_output_tokens']:fmt='Provider output incomplete'
    try:code,normalization=normalize(raw)
    except WrapperError as e:code=raw;fmt=str(e)
    c=Candidate(attempt,code,raw);(self.output/f'candidate_{attempt:02d}.ttl').write_text(code);write(self.output/f'candidate_{attempt:02d}.json',dict(version=attempt,sha256=c.sha256,normalization=normalization,origin='RESPONSE'))
    if self.cfg['method']=='Single-shot':
     status='SINGLE_SHOT_COMPLETE';history.append(dict(attempt=attempt,version=attempt,sha256=c.sha256,accepted=None,status='FORMAT_ERROR' if fmt else 'ORIGINAL_RESPONSE',response_format_error=fmt,findings=[],elapsed_seconds=time.monotonic()-attempt_start,request_metrics=self.response_metrics[metrics_start:]));write(self.output/'history.json',history);break
    changes=manifest(old,c) if old else dict(status='INITIAL_CANDIDATE',changes=[])
    write(self.output/f'change_manifest_{attempt:02d}.json',changes)
    if old:(self.output/f'diff_{attempt-1:02d}_{attempt:02d}.patch').write_text(changes['diff'])
    check_start=time.monotonic();fs=[finding(c,'RESPONSE_FORMAT_ERROR','Missing or ambiguous wrapper',raw,expected='<BEGIN_SHACL> ... <END_SHACL>',evidence='Generic output format',suggestion='Return one full unambiguous SHACL block.',diagnostic=fmt)] if fmt else check(c,self.schema,rid,admission=self.admission_context)
    self.execution_summaries[c.version]=probe_summary(c,reason='Blocked by current format/static checks; no execution occurred')
    parsed=not fmt and not any(f.category=='PARSE_ERROR' for f in fs);runtime_complete=False
    if not any(f.blocking for f in fs):
     execution,probe=runtime_probe(c,self.schema);self.execution_summaries[c.version]=probe_summary(c,probe);fs+=execution;runtime_complete=not execution;write(self.output/f'runtime_probe_{attempt:02d}.json',probe)
    technical=dict(candidate_version=c.version,candidate_sha256=c.sha256,qualifies=not fmt and runtime_complete and not any(f.blocking and f.category!='UNRESOLVED_CONTEXT' for f in fs),runtime_complete=runtime_complete,findings=[f.asdict() for f in fs],check_seconds=time.monotonic()-check_start)
    write(self.output/f'technical_{attempt:02d}.json',technical)
    check_seconds=time.monotonic()-check_start
    context,fs,obj,review_error,conflicts,controller_status=self.assess_candidate(c,context,old,changes,tracker,fs,rid)
    reconciled,persistent=tracker.observe(c,fs,static_complete=parsed,review=obj,runtime_complete=runtime_complete)
    accepted=not any(f.blocking for f in fs) and not review_error and not conflicts and obj is not None and obj['decision']=='ACCEPT' and controller_status=='ACCEPTED'
    resource=any(f.assessment=='RESOURCE_UNCERTAIN' for f in fs);infra=any(f.assessment=='INFRASTRUCTURE_OR_UNKNOWN' for f in fs)
    status='ACCEPTED' if accepted else 'RESOURCE_ATTRIBUTION_UNCERTAIN' if resource else 'INFRASTRUCTURE_FAILURE' if infra else controller_status if review_error else 'CONFLICT' if conflicts else controller_status if controller_status in ['UNRESOLVED_CONTEXT','CONTEXT_LIMIT_EXHAUSTED','REPEATED_EVIDENCE_REQUEST'] else 'REJECTED'
    stagnation=tracker.stagnation_stop(self.cfg.get('stagnation',{})) if not accepted else None
    if stagnation and status=='REJECTED':status='STAGNATION_STOP'
    row=dict(repair_type=pending_repair_type,technical=technical,attempt=attempt,version=attempt,sha256=c.sha256,status=status,accepted=accepted,findings=[f.asdict() for f in fs],review=obj,reviewer_format_failure=review_error,conflicts=conflicts,changes=reconciled,structural_change_manifest=changes,persistent_failure_summary=persistent,elapsed_seconds=time.monotonic()-attempt_start,deterministic_check_seconds=check_seconds,request_metrics=self.response_metrics[metrics_start:],acceptance_scope='Static/execution checks and grounded model review only. No independent regulatory correctness certification; no behavioral gold or expected verdict was consulted.')
    history.append(row);write(self.output/'history.json',history);write(self.output/f'findings_{attempt:02d}.json',row['findings']);write(self.output/f'reconciliation_{attempt:02d}.json',reconciled);self.latest_findings=tuple(fs)
    if accepted or status in ['RESOURCE_ATTRIBUTION_UNCERTAIN','INFRASTRUCTURE_FAILURE','REVIEWER_FORMAT_FAILURE','REVIEWER_PROPOSAL_CORRECTION_EXHAUSTED','REQUEST_INTEGRITY_FAILURE','CONFLICT','UNRESOLVED_CONTEXT','CONTEXT_LIMIT_EXHAUSTED','REPEATED_EVIDENCE_REQUEST','STAGNATION_STOP']:break
    old=c
    repair_type='technical' if not technical['qualifies'] else 'semantic'
    if attempt>=maximum or repair_counts[repair_type]>=1 or sum(repair_counts.values())>=2:
     status='REPAIR_TYPE_LIMIT_EXHAUSTED' if attempt<maximum else 'ATTEMPT_LIMIT_EXHAUSTED'
     self.transition(c,status,repair_type=repair_type,repair_counts=repair_counts.copy());break
    pending_repair_type=repair_type
    self.transition(c,'REPAIR_REQUEST_READY',latest_code_complete=True,repair_type=repair_type,repair_counts=repair_counts.copy())
    request=repair_request(self.p,context,c,fs,persistent_summary=persistent,context_questions=unresolved_questions(self.context_questions,context))
    request['repair_type']=repair_type
    status='ATTEMPT_LIMIT_EXHAUSTED'
   except Exception as e:
    text=str(e);integrity=any(w in text for w in ['STALE','INTEGRITY','ABSENT','FEEDBACK','TRUNCATED_PREVIOUS','RENDERED_REQUEST'])
    status='FINAL_OUTPUT_UNAVAILABLE' if text=='FINAL_OUTPUT_RETRY_EXHAUSTED' else 'LIMIT_REACHED' if text=='CAPACITY_RETRY_LIMIT_REACHED' else 'CAPACITY_STOP' if text in {'MODEL_CONTEXT_TOKEN_LIMIT_EXCEEDED_NO_TRUNCATION','VERIFIED_CONTEXT_ACCOUNTING_REQUIRED_NO_DISPATCH'} else 'PROVIDER_CALL_LIMIT_EXHAUSTED' if text=='PROVIDER_CALL_LIMIT_EXHAUSTED' else 'REQUEST_INTEGRITY_FAILURE' if integrity else 'RESOURCE_ATTRIBUTION_UNCERTAIN' if isinstance(e,(TimeoutError,MemoryError,RecursionError)) or 'timeout' in type(e).__name__.lower() else 'INFRASTRUCTURE_FAILURE';operational=dict(status=status,type=type(e).__name__,diagnostic=text,attempt=attempt,no_automatic_retry=True);write(self.output/'operational_failure.json',operational)
    if c is not None and not any(h['version']==c.version for h in history):
     row=dict(attempt=attempt,version=c.version,sha256=c.sha256,status=status,accepted=False,technical=technical or {},findings=[f.asdict() for f in fs],review=None,interrupted=True,terminal_reason=operational,structural_change_manifest=changes,elapsed_seconds=time.monotonic()-attempt_start,request_metrics=self.response_metrics[metrics_start:])
     history.append(row);write(self.output/'history.json',history);write(self.output/f'findings_{attempt:02d}.json',row['findings']);self.transition(c,status,operational_failure=operational)
    break
  try:self.verify_inputs()
  except Exception as e:
   status='REQUEST_INTEGRITY_FAILURE';operational=dict(status=status,diagnostic=str(e),no_automatic_retry=True);write(self.output/'operational_failure.json',operational)
  result=dict(version='0.11.5',context_questions=copy.deepcopy(self.context_questions),repair_counts=repair_counts,repair_limits=dict(technical=1,semantic=1,total=2),effective_max_provider_calls=min(self.cfg.get('continuation',{}).get('max_provider_calls',11),11),effective_max_candidates=maximum,effective_review_limits=dict(primary_total=self.resolver.policy['max_reviews_per_run'],primary_per_candidate=self.resolver.policy['max_reviews_per_candidate'],shared_corrections_per_review=self.cfg['review_format_retries'],retrieval_rounds=self.resolver.policy['max_rounds']),token_usage={k:sum((m.get('usage') or {}).get(k,0) or 0 for m in self.response_metrics) for k in ['input_tokens','output_tokens','total_tokens']},request_elapsed_seconds=sum(m.get('elapsed_seconds',0) or 0 for m in self.response_metrics),admission=dict(status=admission['status'],admission_id=self.admission_context['declaration']['admission_id'],declaration_sha256=self.admission_context['declaration_sha256'],eligibility_independently_certified=False),run_label='SOURCE_GROUNDED_LIVE' if getattr(self.transport,'is_live',False) else 'OFFLINE_SCRIPTED_SOFTWARE_TEST',provider_calls=(self.transport.calls-self.physical_calls_start if self.physical_calls_start is not None else len(self.calls)) if getattr(self.transport,'is_live',False) else 0,method=self.cfg['method'],requirement_id=rid,status=status,complete_verification=False,candidate_attempts=len(list(self.output.glob('candidate_*.ttl'))),dispatch_attempts=len(self.calls),call_counts_by_route={route:sum(q['route']==route for q in self.calls) for route in sorted({q['route'] for q in self.calls})},generation_calls=sum(r['route']=='generation' for r in self.calls),repair_calls=sum(r['route'].endswith('repair') for r in self.calls),auxiliary_format_retries=sum(r['route']=='review_format_retry' for r in self.calls),accepted_version=next((h['version'] for h in history if h['accepted']),None),evaluation_candidate=next((h['version'] for h in history if h['accepted']),1 if self.cfg['method']=='Single-shot' and history else None),elapsed_seconds=time.monotonic()-start,history=history,operational_failure=operational,exhaustion_policy='No accepted NLTL candidate means NO_VERDICT; rejected candidates remain diagnostics only.',interpretation_policy='Model conclusions are not independently verified facts.',behavioral_gold_consulted=False)
  if self.cfg.get('delivery_policy')=='latest_technical':
   from .delivery import finalize
   result['delivery']=finalize(self.output,history,status)
   result['accepted_only_evaluation_candidate']=result['evaluation_candidate']
   result['evaluation_candidate']=result['delivery']['version']
   result['exhaustion_policy']='Latest technically qualifying candidate; ACCEPTED requires unchanged grounded acceptance. UNVERIFIED is not correctness approval.'
  result['shared_start']=shared_start is not None
  write(self.output/'run.json',result);return result
