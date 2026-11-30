"""Active correction packets. Full observations/history remain saved artifacts.

Selection follows validated references, never guessed relevance or gold answers.
Nothing here decides that an obligation is correct or a question is resolved.
"""
import copy,json
from .core import digest
from .evidence import canonical,evidence_catalog,wire_catalog

POLICY='active_findings_v1'
MODEL_DIAGNOSTICS={'MODEL_INTERPRETATION','UNRESOLVED_CONTEXT','CORROBORATED_MODEL_CLAIM','MATERIAL_REVIEW_UNCERTAINTY'}

def support(f):
 try:return json.loads(f.evidence)
 except (ValueError,TypeError):return {}

def repair_fields(context,c,findings,questions,execution,persistent):
 """Complete latest code is attached by requests.py; select current blockers only."""
 from .requests import repair_findings
 active=[f for f in findings if f.blocking]
 if not active:raise ValueError('ACTIVE_REPAIR_REQUIRES_CURRENT_BLOCKING_FEEDBACK')
 catalog=evidence_catalog(context,execution)
 byhash={e['evidence_sha256']:e for e in catalog['entries']}
 byid={e['evidence_id']:e for e in catalog['entries']}
 refs=[r for f in active for r in support(f).get('resolved_evidence',[])]
 used=set()
 for ref in refs:
  e=byhash.get(ref['evidence_sha256'])
  if e is None:raise ValueError('FEEDBACK_EVIDENCE_UNAVAILABLE_AFTER_RETRIEVAL')
  if digest(e['text'][ref['start']:ref['end']])!=ref['text_sha256']:raise ValueError('FEEDBACK_EVIDENCE_INTEGRITY_FAILURE')
  used.add(e['evidence_id'])
 for q in questions:
  for ref in q.get('supporting_evidence',[]):
   if ref.get('reference') is not None:
    if ref['reference'] not in byid:raise ValueError('QUESTION_EVIDENCE_UNAVAILABLE')
    used.add(ref['reference'])
 # Retain the exact approved population declaration, not only its hash.
 used.update(e['evidence_id'] for e in catalog['entries'] if e['kind']=='CALLER_DECLARATION')
 selected=copy.deepcopy(catalog);selected['entries']=[e for e in catalog['entries'] if e['evidence_id'] in used]
 selected['catalog_sha256']=digest(canonical(selected['entries']))
 identity={r['evidence_sha256']:byhash[r['evidence_sha256']]['evidence_id'] for r in refs}
 rows=repair_findings(active,c,identity_map=identity)
 diagnostics={}
 for f,row in zip(active,rows):
  # Exact original reviewer output once, not copied into every model finding.
  if f.assessment in MODEL_DIAGNOSTICS:
   key=digest(f.diagnostic);diagnostics[key]=f.diagnostic
   row['diagnostic']='Exact reviewer response in reviewer_diagnostics['+key+']'
   row['diagnostic_ref']=key
 compact_execution=copy.deepcopy(execution)
 if compact_execution is not None:compact_execution.pop('technical_findings',None)
 result=dict(packet_policy=POLICY,current_findings=rows,evidence_catalog=wire_catalog(selected),evidence_identity_map=identity,
  correction_scope=dict(requirement=copy.deepcopy(context['requirement']),approved_scope=context.get('scope'),preserve='Apply only supported current corrections to the complete latest code. Preserve unaffected obligations. An omitted historical finding is not a proof of correctness.'),
  evidence_selection=dict(policy='Current blocking findings and unresolved questions cite exact supplied entries; approved population retained. No growing catalog replay.',selected_entries=len(selected['entries']),source_catalog_sha256=catalog['catalog_sha256']),
  reviewer_diagnostics=diagnostics,execution_probe=compact_execution)
 if questions:result['prior_context_questions']=active_questions(questions)
 if persistent:
  row=persistent.get('repeat_detection',{})
  result['persistent_failure_summary']=dict(current_version=c.version,current_sha256=c.sha256,repeat_detection={k:row[k] for k in ['unchanged_candidate','oscillation','consecutive_same_failure_set','consecutive_unchanged'] if k in row})
 return result

def expected_repair_findings(findings,c,payload):
 """Transport checks selection and exact shared diagnostics against actual findings."""
 from .requests import repair_findings
 active=[f for f in findings if f.blocking]
 rows=repair_findings(active,c,identity_map=payload.get('evidence_identity_map'))
 diagnostics={}
 for f,row in zip(active,rows):
  if f.assessment in MODEL_DIAGNOSTICS:
   key=digest(f.diagnostic);diagnostics[key]=f.diagnostic
   row['diagnostic']='Exact reviewer response in reviewer_diagnostics['+key+']';row['diagnostic_ref']=key
 if diagnostics!=payload.get('reviewer_diagnostics'):raise ValueError('FEEDBACK_DIAGNOSTIC_INTEGRITY_FAILURE')
 return rows

def active_questions(questions):
 out=copy.deepcopy(questions)
 for q in out:
  attempts=q.pop('retrieval_attempts',[])
  q['retrieval_summary']=dict(attempts=len(attempts),latest=attempts[-1] if attempts else None,history='Full original observations, retrieval attempts and dispositions retained in context_questions.json')
 return out

def prior_issues(prior,catalog):
 """Only tracker-unresolved issues; no repeated source excerpts/raw review logs."""
 byhash={e['evidence_sha256']:e for e in catalog['entries']};out=[]
 for p in prior:
  f=p.get('finding',p);row={k:copy.deepcopy(p[k]) for k in ['issue_id','last_seen_version','last_seen_sha256'] if k in p}
  row['finding']={k:copy.deepcopy(f[k]) for k in ['category','message','reason','location','expected','suggestion','assessment'] if k in f}
  try:refs=json.loads(f.get('evidence','{}')).get('resolved_evidence',[])
  except (ValueError,TypeError):refs=[]
  evidence=[]
  for ref in refs:
   e=byhash.get(ref['evidence_sha256'])
   item={k:copy.deepcopy(ref[k]) for k in ['kind','role','start','end','text_sha256','evidence_sha256'] if k in ref}
   if e:item['reference']=e['evidence_id']
   else:item.update(reference=None,original_text=ref.get('text'),availability='Historical support unavailable in current catalog; not proof of resolution.')
   evidence.append(item)
  row['finding']['supporting_evidence']=evidence;out.append(row)
 return out

def extend_review(body,prior,conflicts):
 body['packet_policy']=POLICY
 body['iterative_prior_issues']=[dict(p,id='I'+str(i+1)) for i,p in enumerate(prior_issues(prior,body['evidence_catalog']))]
 body['review_conflicts']=[copy.deepcopy(x) for x in conflicts if x['status']=='STILL_UNRESOLVED']
 body['unresolved_history']=dict(policy='Active unresolved issues/questions and conflicts only. Closed issues and candidate trajectories remain in saved history.json, reconciliation files and context_questions.json. Missing evidence never means resolved.')
