from pathlib import Path
import json,sys,hashlib
W=Path(__file__).resolve().parent;sys.path.insert(0,str(W/'project/src'))
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.schema import Schema
from nltlv2.admission import validate_declaration
from nltlv2.requests import initial_request
from nltlv2.token_budget import load_counter,preflight
load=lambda p:json.loads(p.read_text());p=W/'RESOLVED_READINESS_FINAL.json';a=load(p);backup=W/'READINESS_BEFORE_REFERENCE_FIX.json';assert not backup.exists();backup.write_bytes(p.read_bytes());P=W.parent/'source_resolution_20261127/project';plan=load(P/'outputs/audits/20261127_SOURCE_RESOLVED_N8_V1/plan.json');m=load(P/plan['manifests']['I2-005']);rows={r['requirement_id']:r for r in a['readiness']};changes=[]
with offline_network_guard():
 project=GenerationProject(W/'project');s=Schema(project);counter=load_counter(W/'project',m['token_limits'])
 for rid in s.requirements:
  ctx=s.context(rid);old=rows[rid]['source_questions'];new=ctx['unresolvedSourceContext'];rows[rid]['source_questions']=new
  if old!=new:changes.append(dict(requirement_id=rid,before=old,after=new))
  if rid not in a['prepared']:continue
  prep=a['prepared'][rid];prep['readiness']['source_questions']=new;ctx['admission']=validate_declaration(prep['scope'],s,rid)['context'];ctx['scope']+=' External population/date eligibility and edition selection are supplied by caller admission, not independently inferred from RDF. Conditions within the represented requirement remain in scope; activation and query correctness are separate obligations.'
  q=initial_request(project,ctx,{k:m['config'][k] for k in ['model','generation_max_tokens','review_max_tokens']});b=preflight(dict(input=[dict(content=[dict(type='input_text',text=q[k])]) for k in ['system','user']],max_output_tokens=16000),m['token_limits'],counter);assert not b['exceeds_known_token_limit'];prep['initial_budget']=b;prep['readiness']['initial_budget']=b;rows[rid]['initial_budget']=b
p.write_text(json.dumps(a,indent=2)+'\n');(W/'REFERENCE_FIX_EFFECTS.json').write_text(json.dumps(dict(requirements_with_changed_dependency_diagnostics=len(changes),changes=changes,model_calls=0,source_text_unchanged=True,ontology_input_population_proofs_unchanged=True),indent=2)+'\n');print('Refreshed actual current source contexts and initial budgets;',len(changes),'requirements have corrected dependency diagnostics.')
