import sys,json,pathlib,collections
R=pathlib.Path('/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0');sys.path.insert(0,str(R/'src'))
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.schema import Schema
from nltlv2.admission import load_admission
old='outputs/audits/20261127_ITERATIVE_PLAIN_FEEDBACK_DEVELOPMENT20_N5_V1/plan.json'
load=lambda p:json.loads(p.read_text());plan=load(R/old);selection=load(R/plan['evaluation_selection']);selected=set(plan['requirements']);cases=collections.defaultdict(list)
for c in selection['cases']:cases[c['requirement_id']].append(c)
with offline_network_guard():
 project=GenerationProject(R);schema=Schema(project);rows=[]
 for rid,record in sorted(schema.requirements.items()):
  f='data/admissions/'+rid.lower().replace('-','_')+'_research_scope.approved.json';approved=(R/f).is_file();admission=load_admission(project,{'admission_file':f},schema,rid) if approved else None
  binding=schema.bindings.get(rid,{});terms=binding.get('terms',[]);owners=binding.get('owners',{});root,paths=schema.allowed_paths(rid)
  source_status='UNAVAILABLE';err=None
  try:
   ctx=schema.context(rid);source_status='SOURCE_CONTEXT_BUILT';issues=ctx.get('unresolvedOwnership',[]);source_questions=ctx.get('unresolvedSourceContext',[])
  except Exception as e:err=type(e).__name__+': '+str(e);issues=[];source_questions=[]
  blockers=[]
  if not approved:blockers.append('NO_EXISTING_APPROVED_CALLER_SCOPE')
  elif not admission['valid']:blockers.append('INVALID_EXISTING_ADMISSION')
  if not cases[rid]:blockers.append('NO_INTEGRATED_FROZEN_EVALUATION_SELECTION_AND_BINDINGS')
  if rid=='IMO-001':blockers.append('UNRESOLVED_DESIGN_INTENT_REPRESENTATION_RECORDED_IN_EXISTING_READINESS')
  if source_status!='SOURCE_CONTEXT_BUILT':blockers.append('SOURCE_CONTEXT_UNAVAILABLE')
  if not owners or not root:blockers.append('REPRESENTATION_OWNER_ROOT_NOT_DECLARED')
  rows.append(dict(requirement_id=rid,included=rid in selected,source_status=source_status,source_error=err,approved_scope=f if approved else None,admission_valid=bool(admission and admission['valid']),declared_owner_root=root,term_count=len(terms),owner_binding_count=len(owners),unresolved_ownership=issues,unresolved_source_context=source_questions,integrated_original_cases=len(cases[rid]),integrated_counterparts=sum(bool(c.get('counterfactual')) for c in cases[rid]),blockers=blockers))
 for row in rows:
  if row['included'] and row['blockers']:raise ValueError(row)
  if not row['included'] and not row['blockers']:raise ValueError('UNEXPLAINED_EXCLUSION '+row['requirement_id'])
 result=dict(indexed_requirements=len(rows),included=plan['requirements'],included_count=len(selected),excluded_count=len(rows)-len(selected),original_cases=sum(len(cases[r]) for r in selected),counterparts=sum(bool(c.get('counterfactual')) for r in selected for c in cases[r]),overlapping_exclusion_counts=dict(collections.Counter(b for x in rows if not x['included'] for b in x['blockers'])),selection_basis='All currently executable approved requirements with existing integrated unchanged independent evaluation; never selected by generated model accuracy. Existing source-context questions are retained, not filled with invented mappings.',source_readiness_reference='outputs/audits/20261125_EXISTING_CASES_20_10_FINAL_READINESS/verified_requirement_readiness.json',rows=rows,model_calls=0)
 pathlib.Path(__file__).with_name('READINESS_INVENTORY.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
