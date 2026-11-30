"""Complete the readiness audit using declared paths and retained RDF predicates."""
from pathlib import Path
import json,sys,collections,copy
W=Path(__file__).resolve().parent;R=W.parent.parent/'NLTLv2.0';sys.path.insert(0,str(R/'src'))
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.schema import Schema,N
from nltlv2.evidence import literal_identity
from nltlv2.token_budget import load_counter,preflight
from nltlv2.plain_feedback import response_schema
from rdflib import Graph
load=lambda p:json.loads(p.read_text());a=load(W/'MIGRATION_ASSESSMENT.json');out=copy.deepcopy(a);exclusions=[]
with offline_network_guard():
 schema=Schema(GenerationProject(R));base_plan=load(R/'outputs/audits/20261127_ITERATIVE_PLAIN_FEEDBACK_DEVELOPMENT20_N5_V1/plan.json');manifest=load(R/base_plan['manifests']['I2-005']);counter=load_counter(R,manifest['token_limits']);sample=R/'outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_005/I2-005/NLTL';review_template=load(sample/'request_005.json');revision_template=load(sample/'request_004.json');index=load(W.parent/'BENCHMARK_VOCABULARY/FINAL_LOCK_R13/requirement_term_index.json')
 for rid,prep in a['prepared'].items():
  if rid=='TRF-058':exclusions.append(dict(requirement_id=rid,blockers=['RECORDED_APPLICABILITY_REPRESENTATION_UNRESOLVED'],evidence='Existing source review: supportedStringerOutsideIceBelt applicability is not explicit and no approved derivation is supplied.'))
  binding=schema.bindings[rid];root,paths=schema.allowed_paths(rid);active=set()
  for k in ['operandTerms','resultTerms','relationshipTerms','applicabilityTerms','evidenceTerms','timeTerms','comparisonTerms','directConstraintTerms']:active.update(index['dependencyContracts'].get(rid,{}).get(k,[]))
  unreachable=sorted(prop for prop in active if prop in binding.get('owners',{}) and str(N[prop]) in paths and not paths[str(N[prop])])
  unbound_indexed=set(prep['readiness'].get('warnings',[])) # No warning text is interpreted as a mapping.
  owners=binding.get('owners',{});indexed=set(binding.get('terms',[]));missing=set()
  for item in a['cases']:
   if item['requirement_id']!=rid:continue
   with literal_identity():g=Graph().parse(item['source_fixture'])
   for predicate in set(g.predicates()):
    local=str(predicate).removeprefix(str(N));term=schema.terms.get(str(predicate),{})
    if str(predicate).startswith(str(N)) and local in indexed and 'Property' in term.get('kind','') and local not in owners:missing.add(local)
  if (missing or unreachable) and not prep['base_ready']:
   exclusions.append(dict(requirement_id=rid,blockers=(['UNBOUND_REPRESENTED_INDEXED_PROPERTY'] if missing else [])+(['NO_DECLARED_PATH_TO_ACTIVE_OWNER'] if unreachable else []),represented_unbound_properties=sorted(missing),unreachable_active_owners=unreachable))
 # Protect the complete multi-candidate context, not just initial generation.
 # Reserves are token-based and tied to the configured maximum visible outputs.
 # Exact actual requests still undergo the unchanged preflight before every call.
 for rid,prep in a['prepared'].items():
  ctx=schema.context(rid);from nltlv2.admission import validate_declaration
  ctx['admission']=validate_declaration(prep['scope'],schema,rid)['context'];ctx['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.'
  review=json.loads(review_template['user']);review.update(context=ctx,full_candidate='',previous_candidate=dict(version=1,sha256='0'*64,full_code=''),previous_review_feedback='',technical_diagnostics=[],unresolved_material_context=[])
  revision=copy.deepcopy(revision_template['payload']);revctx=copy.deepcopy(ctx);revctx.pop('examples',None);revision.update(context=revctx,previous_candidate='',reviewer_feedback='',technical_diagnostics=[],unresolved_material_context=[])
  final=copy.deepcopy(review);final.update(role='final_approval',expected_response_schema=response_schema(True),material_context_history=[])
  budgets={}
  for name,system,body in [('review',review_template['system'],review),('revision',revision_template['system'],revision),('final',(R/'prompts/final_approver.txt').read_text(),final)]:
   b=preflight(dict(input=[dict(content=[dict(type='input_text',text=v)]) for v in [system,json.dumps(body,ensure_ascii=False)]],max_output_tokens=16000),manifest['token_limits'],counter)
   b.update(two_complete_output_reserves=32000,planned_total_with_code_or_feedback_reserves=b['budgeted_total_with_safety_margin']+32000,reserve_basis='Two configured 16000-token outputs: latest+parent code for review, or latest code+feedback for revision. Provider framing and JSON encoding uncertainty remain; actual requests are checked exactly before dispatch.')
   budgets[name]=b
  out['prepared'][rid]['multi_route_capacity']=budgets
  if any(b['planned_total_with_code_or_feedback_reserves']>b['model_context_tokens'] for b in budgets.values()):exclusions.append(dict(requirement_id=rid,blockers=['MULTI_CANDIDATE_CONTEXT_RESERVE_EXCEEDS_MODEL'],budgets=budgets))
 excluded={x['requirement_id'] for x in exclusions}
 out['included']=[r for r in a['included'] if r not in excluded];out['prepared']={r:p for r,p in out['prepared'].items() if r not in excluded};out['cases']=[c for c in a['cases'] if c['requirement_id'] not in excluded];out['included_count']=len(out['included']);out['original_cases']=len(out['cases']);out['additional_mapping_exclusions']=exclusions
 for row in out['readiness']:
  if row['requirement_id'] in excluded:
   es=[x for x in exclusions if x['requirement_id']==row['requirement_id']];row['included']=False;row['blockers']+=[b for e in es for b in e['blockers']];row['additional_binding_evidence']=es
 out['exclusion_counts']=dict(collections.Counter(b for r in out['readiness'] for b in r['blockers']))
 assert set(a['included'])-excluded==set(out['included']);assert len(out['included'])>20
 (W/'FINAL_READINESS.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(dict(ready_requirements=out['included_count'],unchanged_original_cases=out['original_cases'],additional_mapping_exclusions=exclusions),indent=2))
