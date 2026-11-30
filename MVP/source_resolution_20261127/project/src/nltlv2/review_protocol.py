"""Bounded field alias normalization and optional provider JSON schema, not evidence repair."""
import json,copy
ALIASES={'exact_source_excerpt':'source_excerpt','exact_candidate_excerpt':'candidate_excerpt','exact_previous_excerpt':'previous_excerpt','exact_evidence_excerpt':'evidence_excerpt'}
class ReviewerFormatError(ValueError):
 def __init__(self,code,path='$',expected='See reviewer schema',observed=None,category='MALFORMED_STRUCTURE'):
  self.details=dict(code=code,path=path,category=category,expected=expected,observed=observed)
  super().__init__(json.dumps(self.details,ensure_ascii=False))
def normalize_response(response):
 raw=response['text'];events=[]
 if response.get('finish_reason') in ['length','max_tokens','max_output_tokens'] or response.get('status')=='incomplete':raise ReviewerFormatError('TRUNCATED_REVIEW','response.finish_reason','Complete provider response',response.get('finish_reason'),'TRUNCATED_RESPONSE')
 def pairs(items):
  d={}
  for k,v in items:
   if k in d and d[k]!=v:raise ReviewerFormatError('CONFLICTING_DUPLICATE_FIELD',k,'One unambiguous value',None,'CONFLICTING_FIELDS')
   d[k]=v
  return d
 try:obj=json.loads(raw,object_pairs_hook=pairs)
 except ReviewerFormatError:raise
 except Exception as e:raise ReviewerFormatError('INVALID_JSON','$','One complete JSON object',str(e)) from e
 def visit(node,path='$'):
  if isinstance(node,dict):
   for alias,canonical in ALIASES.items():
    if alias in node:
     if canonical in node and node[canonical]!=node[alias]:raise ReviewerFormatError('CONFLICTING_ALIAS',path+'.'+alias,'Same value as '+canonical,None,'CONFLICTING_FIELDS')
     node[canonical]=node.pop(alias);events.append(dict(path=path,alias=alias,canonical=canonical))
   for k,v in node.items():visit(v,path+'.'+k)
  elif isinstance(node,list):
   for i,v in enumerate(node):visit(v,path+'['+str(i)+']')
 visit(obj)
 return dict(response,text=json.dumps(obj,ensure_ascii=False),original_text=raw),dict(normalized_response=obj,aliases=events,raw_text=raw,values_modified=False)


# One response contract. Schema, runtime and rendered instructions use these rules.
CONTRACT_VERSION=3
COMMON_ISSUE_TEXT_FIELDS=('issue_id','category','reason','expected','suggestion')
CLAIM_REQUIRED_FIELDS={'REGULATORY':('source_clause','source_evidence_id','source_excerpt','evidence_id','evidence_excerpt'),'TECHNICAL':('evidence_id','evidence_excerpt'),'CONTEXT':('evidence_id','evidence_excerpt')}

ISSUE_BASES={'SOURCE_BACKED_LOGIC_ERROR':'REGULATORY','TECHNICAL_REPRESENTATION_ERROR':'TECHNICAL','UNRESOLVED_CONTEXT':'CONTEXT'}
CLAIM_BASES=('REGULATORY','TECHNICAL','CONTEXT')
REVIEW_DECISIONS=('ACCEPT','REJECT','UNRESOLVED','REQUEST_EVIDENCE')
TECHNICAL_EVIDENCE_KINDS=('SCHEMA_TEXT','RDF_FACT','CALLER_DECLARATION')
def claim_basis(x):
 return ISSUE_BASES.get(x.get('category'),x.get('claim_basis') or ('CONTEXT' if x.get('disposition') in ['MISSING_INFORMATION','UNRESOLVED'] and 'finding_key' in x else 'REGULATORY'))
def context_only(x):return claim_basis(x)=='CONTEXT'
def contract_instructions():
 return ('Response contract v3: source_clause, when supplied, is the exact primary clause identifier, not a display label or supporting-source quotation. '
 'REGULATORY claims require a SOURCE ID and an exact source quotation. TECHNICAL_REPRESENTATION_ERROR issues use technical evidence; change/reconciliation assessments may set claim_basis=TECHNICAL and cite supplied SCHEMA_TEXT, RDF_FACT or CALLER_DECLARATION evidence instead of a regulatory quotation. '
 'Every asserted citation is checked even when optional; evidence supports a claim but does not prove its interpretation. '
 'UNRESOLVED_CONTEXT issues and material unchecked entries describe missing information, not invented code defects: no offending code location is required for context-only issues. '
 'For ACCEPT, explicitly assess EVERY supplied retrieval gap in unchecked with scope=gap_id, material=true/false and reason; other decisions may report the relevant gaps. Material uncertainty prevents ACCEPT. '
 'UNRESOLVED needs a context issue, material unchecked entry, evidence request or unresolved change. REJECT needs an actionable regulatory or technical code issue. '
 'REGRESSION changes require a linked actionable issue; UNRESOLVED changes require UNRESOLVED or REQUEST_EVIDENCE, not an invented defect. '
 'Evidence-request reference is optional; without it the bounded resolver searches supplied approved documents, retaining ambiguity and missing context explicitly. '
 'Source quotations and any supplied code locations remain exact; failed responses never become accepted prior issues or repair permission.')
def decision_contract_errors(obj):
 decision=obj.get('decision');issues=obj.get('issues',[]);unchecked=obj.get('unchecked',[])
 material=any(isinstance(x,str) and x.strip() or isinstance(x,dict) and x.get('material') is True for x in unchecked)
 context=any(isinstance(x,dict) and context_only(x) for x in issues)
 pending=bool(obj.get('evidence_requests')) or any(isinstance(x,dict) and x.get('disposition')=='UNRESOLVED' for x in obj.get('change_assessments',[]))
 errors=[]
 if decision=='ACCEPT' and (issues or material or pending):errors.append(('DECISION_ISSUE_CONTRADICTION','ACCEPT requires no issues, material uncertainty, pending requests or unresolved changes'))
 if decision=='REJECT' and not any(isinstance(x,dict) and x.get('category') in ['SOURCE_BACKED_LOGIC_ERROR','TECHNICAL_REPRESENTATION_ERROR'] for x in issues):errors.append(('DECISION_ISSUE_CONTRADICTION','REJECT requires an actionable regulatory or technical code issue'))
 if decision=='UNRESOLVED' and not (context or material or pending):errors.append(('UNRESOLVED_DECISION_NEEDS_CONTEXT_ISSUE','UNRESOLVED requires explicit missing context in issues, unchecked, requests or unresolved changes'))
 return errors

def legacy_reviewer_schema(max_issues=12,strict=False,primary_clause=None):
 def obj(props):
  optional={'insertion_context','property','proposed_unit','proposed_datatype','proposed_path','change_id','removal_assessments','evidence_requests','context_assessments','reference','section','revision','candidate_excerpt','previous_excerpt','proposed_path_role','operands','representation_disposition','claim_basis','source_clause','source_evidence_id','source_excerpt','candidate_location','previous_location'}
  if 'disposition' in props:optional.discard('change_id')
  return dict(type='object',properties=props,required=[k for k in props if strict or k not in optional],additionalProperties=False)
 text={'type':'string'};nullable={'type':['string','null']}
 location=obj(dict(candidate_version={'type':'integer'},candidate_sha256=text,unit={'type':'string','enum':['characters','lines']},start={'type':'integer'},end={'type':'integer'}))
 issue=obj(dict(issue_id=text,category={'type':'string','enum':list(ISSUE_BASES)},source_clause=text,source_evidence_id=text,source_excerpt=text,candidate_excerpt=text,insertion_context=nullable,reason=text,expected=text,suggestion=text,evidence_id=text,evidence_excerpt=text,change_id=nullable,property=nullable,proposed_unit=nullable,proposed_datatype=nullable,proposed_path={'anyOf':[{'type':'array','items':text},{'type':'null'}]}))

 change=obj(dict(change_id=text,disposition={'type':'string','enum':['SUPPORTED','REGRESSION','UNRESOLVED']},source_evidence_id=text,source_excerpt=text,previous_excerpt=text,candidate_excerpt=text,insertion_context=nullable,reason=text))
 reconciliation=obj(dict(issue_id=text,state={'type':'string','enum':['RESOLVED','PERSISTENT','REGRESSED','UNASSESSABLE']},source_evidence_id=text,source_excerpt=text,candidate_excerpt=text,insertion_context=nullable,reason=text))
 result=obj(dict(candidate_version={'type':'integer'},candidate_sha256=text,review_request_id=text,decision={'type':'string','enum':list(REVIEW_DECISIONS)},issues={'type':'array','items':issue,'maxItems':max_issues},change_assessments={'type':'array','items':change},reconciliations={'type':'array','items':reconciliation},unchecked={'type':'array','items':obj(dict(scope=text,material={'type':'boolean'},reason=text))},evidence_requests={'type':'array','maxItems':3,'items':obj(dict(kind={'type':'string','enum':['source','schema']},reference=nullable,section=nullable,revision={'type':['integer','null']},query=text,reason=text))},context_assessments={'type':'array','items':obj(dict(finding_key=text,disposition={'type':'string','enum':['REPAIRABLE_CODE','MISSING_INFORMATION','UNRESOLVED']},source_evidence_id=text,source_excerpt=text,candidate_excerpt=text,insertion_context=nullable,evidence_id=text,evidence_excerpt=text,reason=text))}))
 for name in ['issues','change_assessments','reconciliations','context_assessments']:
  item=result['properties'][name]['items'];item['properties']['candidate_location']={'anyOf':[location,{'type':'null'}]}
  if name=='issues':
   item['properties']['proposed_path_role']={'type':['string','null'],'enum':['PROPERTY','NUMERIC_OPERAND',None]}
   operand=obj(dict(operand_id=text,property=text,proposed_path={'type':'array','minItems':1,'items':text},proposed_path_role={'type':'string','enum':['PROPERTY','NUMERIC_OPERAND']},proposed_unit=nullable,proposed_datatype=nullable))
   operand['required']=['operand_id','property','proposed_path','proposed_path_role']
   item['properties']['operands']={'anyOf':[{'type':'array','minItems':1,'maxItems':8,'items':operand},{'type':'null'}]}
   item['properties']['representation_disposition']={'type':['string','null'],'enum':['USE_DECLARED_REPRESENTATION','UNRESOLVED_CONTRADICTION',None]}

  if name=='change_assessments':
   item['properties']['previous_location']=location;item['required'].append('previous_location');item['properties']['removal_disposition']={'type':['string','null'],'enum':['SUPPORTED_REMOVAL','REPLACED','REGRESSION','UNRESOLVED',None]};item['required'].append('removal_disposition');item['properties'].pop('removal_assessments',None)
  item['properties']['claim_basis']={'type':['string','null'],'enum':list(CLAIM_BASES)+[None]}
  item['properties']['evidence_id']=nullable;item['properties']['evidence_excerpt']=nullable
  for key in ['source_clause','source_evidence_id','source_excerpt']:
   if key in item['properties']:item['properties'][key]=({'anyOf':[{'const':primary_clause},{'type':'null'}]} if key=='source_clause' and primary_clause is not None else dict(nullable))
  if name=='issues':
   item['allOf']=[]
   for category,basis in ISSUE_BASES.items():
    required=list(CLAIM_REQUIRED_FIELDS[basis])+(['candidate_location'] if basis!='CONTEXT' else [])
    item['allOf'].append({'if':{'properties':{'category':{'const':category}},'required':['category']},'then':{'required':required,'properties':dict({'claim_basis':{'enum':[basis,None]}},**{k:({'type':'string','minLength':1} if k!='candidate_location' else location) for k in required})}})
  if name=='change_assessments':
   item['required'].append('candidate_location');item['properties']['candidate_location']=location
  if name!='issues':
   explicit={'properties':{'claim_basis':{'enum':['TECHNICAL','CONTEXT']}},'required':['claim_basis']}
   inferred={'properties':{'disposition':{'enum':['MISSING_INFORMATION','UNRESOLVED']},'claim_basis':{'enum':['CONTEXT',None]}},'required':['disposition']} if name=='context_assessments' else {'not':{}}
   nonregulatory={'anyOf':[explicit,inferred]}
   item['allOf']=[{'if':nonregulatory,'then':{'required':['evidence_id','evidence_excerpt'],'properties':{k:{'type':'string','minLength':1} for k in ['evidence_id','evidence_excerpt']}}}, {'if':{'not':nonregulatory},'then':{'required':['source_evidence_id','source_excerpt'],'properties':{k:{'type':'string','minLength':1} for k in ['source_evidence_id','source_excerpt']}}}]
   context_authority={'anyOf':[{'properties':{'claim_basis':{'const':'CONTEXT'}},'required':['claim_basis']},inferred]}
   item['allOf'].append({'if':{'not':context_authority},'then':{'required':['candidate_location'],'properties':{'candidate_location':location}}})
   if name=='context_assessments':item['allOf'].append({'if':{'properties':{'disposition':{'const':'REPAIRABLE_CODE'}},'required':['disposition']},'then':{'required':['candidate_location'],'properties':{'candidate_location':location,'claim_basis':{'enum':['REGULATORY','TECHNICAL',None]}}}})
   if name=='change_assessments':item['allOf'].append({'if':{'properties':{'claim_basis':{'const':'CONTEXT'}},'required':['claim_basis']},'then':{'properties':{'disposition':{'const':'UNRESOLVED'}}}})

  # Advertise locations, not exact-code quotation fields. Legacy fields stay parser-only.
  for field in ['candidate_excerpt','previous_excerpt','insertion_context']:
   item['properties'].pop(field,None)
   if field in item['required']:item['required'].remove(field)
 result['properties']['evidence_requests']['items']['properties']['reference']={'anyOf':[{'type':'string','minLength':1,'maxLength':100},{'type':'null'}]}
 result['description']=contract_instructions()
 if strict:
  def require_all(node):
   if isinstance(node,dict):
    if node.get('type')=='object':node['required']=list(node['properties'])
    for value in node.values():require_all(value)
   elif isinstance(node,list):
    for value in node:require_all(value)
  require_all(result)
 return result

def response_format(config,schema=None):
 mode=config.get('review_output_mode','bounded_json')
 if mode=='bounded_json':return None
 cap=config.get('provider_capabilities',{})
 if mode!='json_schema' or cap.get('responses_text_json_schema') is not True or not cap.get('documentation_url'):raise ValueError('STRUCTURED_REVIEW_CAPABILITY_NOT_VERIFIED')
 return dict(type='json_schema',name='source_grounded_review',strict=True,schema=schema or reviewer_schema(config.get('review_max_issues',12),strict=True))

# Current production contract. Legacy schema above exists only for explicitly
# offline regression controls, and is rejected by Runner for live transports.
def reviewer_schema(max_issues=12,strict=False,primary_clause=None,*,changes=(),gaps=(),findings=(),version=4,questions=(),iterative=False,issues=(),final=False,conflicts=(),binary=False,interface=None):
 if version==3:return legacy_reviewer_schema(max_issues,strict,primary_clause)
 def obj(properties,required=None):return dict(type='object',properties=properties,required=list(properties) if required is None else required,additionalProperties=False)
 text=dict(type='string',minLength=1)
 evidence_id={'type':'string','enum':interface['evidence_ids']} if interface else text
 ref={'anyOf':[evidence_id,obj(dict(id=evidence_id,start={'type':'integer'},end={'type':'integer'},quote=text),['id'])]}
 refs=dict(type='array',items=ref,minItems=1,maxItems=8)
 location=obj(dict(start={'type':'integer'},end={'type':'integer'},unit={'type':'string','enum':['lines','characters']}),['start','end'])
 if interface:
  location['properties']['unit']={'type':'string','enum':['lines']}
  for k in ['start','end']:location['properties'][k].update(minimum=1,maximum=interface['code_lines'])
 operand=obj(dict(property=text,path={'type':'array','items':text,'minItems':1},role={'type':'string','enum':['PROPERTY','NUMERIC_OPERAND']},unit=text,datatype=text),['property','path','role'])
 issue=obj(dict(description=text,evidence=refs,location=location,suggestion=text,operands={'type':'array','items':operand,'minItems':1,'maxItems':8}),['description','evidence','location','suggestion'])
 if iterative:issue['properties']['kind']={'type':'string','enum':['TECHNICAL','REGULATORY']};issue['required'].append('kind')
 if final:
  issue['properties'].pop('suggestion');issue['properties'].pop('operands');issue['required'].remove('suggestion')
 if interface:
  support_id={'type':'string','enum':interface['support_ids']}
  support_ref={'anyOf':[support_id,obj(dict(id=support_id,start={'type':'integer'},end={'type':'integer'},quote=text),['id'])]}
  support_refs=dict(type='array',items=support_ref,minItems=1,maxItems=8)
  issue['properties']['evidence']=support_refs
  if interface.get('source_selector'):
   issue['properties']['source']={'type':'string','enum':interface['source_ids']};issue['required'].append('source')
   issue['properties']['evidence']=dict(type='array',items=support_ref,maxItems=8);issue['required'].remove('evidence')
  issue['properties']['kind']={'type':'string','enum':['REGULATORY']}
  issue['properties'].pop('operands',None)
 if findings:issue['properties']['addresses']={'type':'array','items':{'enum':list(findings)},'uniqueItems':True}
 if interface:
  technical_props=dict(kind={'type':'string','enum':['TECHNICAL']},finding={'type':'string','enum':interface['technical_ids']},description=text)
  if not final:technical_props['suggestion']=text
  technical=obj(technical_props)
  issue={'anyOf':[technical,issue]} if interface['technical_ids'] else issue
 question=obj(dict(missing=text,why=text,kind={'type':'string','enum':['source','schema']},reference={'type':'string','minLength':1,'maxLength':100},section=text,evidence={'type':'array','items':ref,'maxItems':8}),['missing','why','kind'])
 properties=dict(assessment={'type':'string','enum':['APPROVE','REVISE'] if binary else ['APPROVE','HUMAN_REVIEW_REQUIRED','REJECT']},issues={'type':'array','items':issue,'maxItems':max_issues},questions={'type':'array','items':question,'maxItems':3})
 if changes:
  change=obj(dict(id={'enum':list(changes)},disposition={'type':'string','enum':['SUPPORTED','REGRESSION','UNRESOLVED']},reason=text,evidence=refs,issue={'type':'integer','minimum':0}),['id','disposition','reason','evidence'])
  properties['change_review']={'type':'array','items':change,'minItems':len(changes),'maxItems':len(changes)}
 if gaps:
  properties['gap_review']={'type':'array','items':obj(dict(id={'enum':list(gaps)},material={'type':'boolean'},why=text)),'maxItems':len(gaps)}
 if questions:
  disposition=obj(dict(id={'enum':list(questions)},disposition={'enum':['RESOLVED','WITHDRAWN','STILL_UNRESOLVED']},why=text,evidence={'type':'array','items':ref,'maxItems':8}),['id','disposition','why'])
  properties['question_review']={'type':'array','items':disposition,'minItems':len(questions),'maxItems':len(questions)}
 if iterative and issues:
  properties['issue_review']={'type':'array','items':obj(dict(id={'enum':list(issues)},disposition={'enum':['RESOLVED','WITHDRAWN','STILL_PRESENT','UNASSESSABLE']},why=text,evidence=refs)),'minItems':len(issues),'maxItems':len(issues)}
 if conflicts:
  properties['conflict_review']={'type':'array','items':obj(dict(id={'enum':list(conflicts)},disposition={'enum':['RESOLVED','WITHDRAWN','STILL_UNRESOLVED']},why=text,evidence={'type':'array','items':ref,'maxItems':8})),'minItems':len(conflicts),'maxItems':len(conflicts)}
 if interface:
  for field in ['change_review','issue_review']:
   if field in properties:properties[field]['items']['properties']['evidence']=support_refs
  for field in ['question_review','conflict_review']:
   if field in properties:properties[field]['items']['properties']['evidence']=dict(type='array',items=support_ref,maxItems=8)
 schema=obj(properties);schema['description']=compact_contract_instructions()+(' '+prior_question_instructions() if questions else '');
 if iterative:schema['description']+=' Issue kind is TECHNICAL or REGULATORY. REGULATORY requires supplied SOURCE evidence; TECHNICAL requires supplied schema/scope or actual TECHNICAL_DIAGNOSTIC evidence. Use addresses for the exact supplied F diagnostic being explained; aliases never turn an analyzer limitation into a confirmed defect. Description explains why the cited evidence implies the defect. Minor style/documentation concerns alone are not material issues. Assess every prior I ID with evidence and an explanation; STILL_PRESENT needs a current issue, UNASSESSABLE blocks approval. No unavailable analysis may be described as passed.'
 if conflicts:schema['description']+=' Each supplied unresolved R ID needs one conflict_review. These are unaccepted proposal/representation concerns, NOT confirmed defects or repair permission. RESOLVED/WITHDRAWN require current source/schema/scope evidence and an explanation addressing the original concern; invalid proposal metadata alone does not dispose of the underlying concern. STILL_UNRESOLVED states exactly what a human must check and blocks APPROVE. Do not invent missing mappings.'
 if final:schema['description']=schema['description'].replace('actionable','supported material')+' Final assessment only: decide and explain supported material findings or uncertainty; do not propose a correction or request another code revision.'
 if interface:
  schema['description']+=' Technical feedback uses kind=TECHNICAL, finding=one supplied F ID, description, and suggestion for ordinary review (no suggestion for final assessment). Software binds the exact existing diagnostic, candidate hash and checker location; never invent or repeat E evidence or a code range for that form. Regulatory feedback uses kind=REGULATORY, supplied E evidence, inclusive one-based LINE locations, description and ordinary suggestion. Evidence values must be IDs from the supplied enum, never diagnostic sentences. Do not emit structured operand proposals. Existing diagnostics establish technical observations, not regulatory correctness or correctness of your suggested fix.'
 if interface and interface.get('source_selector'):schema['description']+=' A REGULATORY issue requires source=<one actual SOURCE ID from regulatory_source_options>. Supporting evidence is optional and does not replace source. Never label a schema/RDF fact as a source. Report a specific material code discrepancy, not a restatement of the requirement. TECHNICAL F feedback alone is sufficient for REVISE when it explains the supplied error.'
 if binary:
  schema['description']=schema['description'].replace('REJECT needs an actionable code issue.','REVISE needs supported correction or explicit uncertainty feedback.').replace('HUMAN_REVIEW_REQUIRED','REVISE').replace('REJECT','REVISE')
  schema['description']+=' Ordinary reviewer decisions are ONLY APPROVE or REVISE. REVISE sends feedback to the same generator, including explicitly uncertain information and preservation instructions. It need not assert a confirmed code defect when missing information, an unassessable obligation or supplied technical blockers remain. Do not invent defects to fit this decision. Human review is reserved for the final approver at the candidate cap.'
 return schema

def prior_question_instructions():
 return 'For each prior_context_questions ID return one question_review disposition: RESOLVED explains how supplied evidence answers it; WITHDRAWN explains why the earlier concern was mistaken/nonmaterial; both need current supporting evidence references. STILL_UNRESOLVED explains what remains missing and blocks APPROVE. Cover every prior question exactly once; do not repeat it as a new question while closing it. Empty current questions or APPROVE alone never closes prior questions. Software owns stable IDs, original text, provenance and retrieval history. Explanatory validity remains a model judgment, not deterministic proof. '

def compact_contract_instructions():
 return ('Return complete assessment, issues and questions. APPROVE requires no current/prior issue or material question, all changes SUPPORTED and every supplied gap explicitly nonmaterial. REJECT needs an actionable code issue. HUMAN_REVIEW_REQUIRED needs a new/carried-forward material question or unresolved change/gap. '
 'Issue fields: description, evidence, location, suggestion. Evidence uses supplied E IDs or {id,start?,end?,quote?}; paired start/end are character offsets in that evidence, not code. RDF_FACT citations use the whole fact. Optional quotes are checked exactly. '
 'location uses start/end and optional unit=lines (default) or characters, on the full current candidate; software extracts exact code. Context questions/dispositions have no location and need no invented defect. '
 'Assess each supplied C ID once. REGRESSION links an actionable zero-based issue index; UNRESOLVED blocks approval. For APPROVE assess each G ID with material=false and why; material gaps require questions. '
 'Software owns hashes, IDs and reconciliation. Review supplied prior issues without returning duplicate bookkeeping. Unsupported assertions, invented references/quotes and inconsistent decisions are invalid; citation interpretation remains model judgment.')

def response_correction_instruction(errors):
 text='Correct the reported errors using expected_response_schema; return one complete review. Keep the SAME candidate, supplied evidence and ORIGINAL prior state. Failed output creates no accepted issues or repair permission; do not rewrite candidate code.'
 if any('.evidence' in e.get('path','') for e in errors):
  text+=' Evidence fields accept only supplied E IDs or {"id":"E7"} (E7 must exist in this packet), optionally paired character start/end and an exact quote. They do not accept unit or candidate IDs. Code references belong in issues[].location, e.g. {"start":1,"end":1,"unit":"lines"} if current line 1 exists; questions/dispositions need no code location. Omit optional quotations rather than paraphrasing them.'
 elif any('.location' in e.get('path','') for e in errors):text+=' Use a valid range in the full current candidate for issues[].location; line ranges are 1-based inclusive, character ranges are 0-based half-open. Software extracts code.'
 return text

def contract_shape_errors(value,schema,path='$'):
 """Validate the emitted small JSON-schema subset; definitions are authoritative."""
 errors=[]
 def error(code,expected):errors.append(dict(code=code,path=path,expected=expected,observed=value,category='MALFORMED_STRUCTURE'))
 if 'anyOf' in schema:
  variants=[contract_shape_errors(value,s,path) for s in schema['anyOf']]
  if any(not v for v in variants):return []
  if isinstance(value,dict) and 'kind' in value:
   for branch,branch_errors in zip(schema['anyOf'],variants):
    if value['kind'] in branch.get('properties',{}).get('kind',{}).get('enum',[]):return branch_errors
  for branch,branch_errors in zip(schema['anyOf'],variants):
   if branch.get('type')=='object' and isinstance(value,dict) or branch.get('type')=='string' and isinstance(value,str):return branch_errors
  error('INVALID_FIELD_TYPE','One documented reference form');return errors
 kind=schema.get('type');valid={'object':lambda:isinstance(value,dict),'array':lambda:isinstance(value,list),'string':lambda:isinstance(value,str),'integer':lambda:type(value) is int,'boolean':lambda:type(value) is bool}
 if kind and not valid[kind]():error('INVALID_FIELD_TYPE',kind);return errors
 if 'enum' in schema and value not in schema['enum']:error('INVALID_FIELD_VALUE','One of '+str(schema['enum']))
 if kind=='object':
  for key in schema['required']:
   if key not in value:errors.append(dict(code='MISSING_REVIEW_FIELD',path=path+'.'+key,expected='Required complete-response field',observed=None,category='MALFORMED_STRUCTURE'))
  for key,v in value.items():
   if key not in schema['properties']:errors.append(dict(code='UNKNOWN_REVIEW_FIELD',path=path+'.'+key,expected='Only documented fields',observed=v,category='MALFORMED_STRUCTURE'))
   else:errors+=contract_shape_errors(v,schema['properties'][key],path+'.'+key)
 if kind in ['array','string']:
  lo=schema.get('minItems' if kind=='array' else 'minLength',0);hi=schema.get('maxItems' if kind=='array' else 'maxLength')
  if len(value)<lo or hi is not None and len(value)>hi:error('REVIEW_FIELD_BOUND','Declared length bounds')
 if kind=='array':
  if schema.get('uniqueItems') and len({json.dumps(v,sort_keys=True) for v in value})!=len(value):error('DUPLICATE_REVIEW_ITEM','Unique items')
  for i,v in enumerate(value):errors+=contract_shape_errors(v,schema['items'],path+'['+str(i)+']')
 if kind=='integer' and (value<schema.get('minimum',value) or value>schema.get('maximum',value)):error('REVIEW_FIELD_BOUND','Declared numeric bounds')
 return errors


def interface_options(body):
 """Compile only supplied identifiers/observations into the response contract."""
 if not body or body.get('review_interface') not in ['diagnostic_refs_v1','diagnostic_refs_v2']:return None
 bykey={f['finding_key']:f for f in body.get('deterministic_findings',[])}
 eligible=[alias for alias,key in body.get('finding_aliases',{}).items() if key in bykey and bykey[key].get('confirmed') and bykey[key].get('blocking') and bykey[key]['category']!='UNRESOLVED_CONTEXT']
 return dict(source_selector=body.get('review_interface')=='diagnostic_refs_v2',source_ids=[e['evidence_id'] for e in body['evidence_catalog']['entries'] if e['kind']=='SOURCE'],evidence_ids=[e['evidence_id'] for e in body['evidence_catalog']['entries']],support_ids=[e['evidence_id'] for e in body['evidence_catalog']['entries'] if e['kind'] in ['SOURCE','SCHEMA_TEXT','RDF_FACT','CALLER_DECLARATION']],technical_ids=eligible,code_lines=max(1,len(body['full_candidate'].splitlines())))
