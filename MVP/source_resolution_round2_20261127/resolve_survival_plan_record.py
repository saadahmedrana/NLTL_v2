from pathlib import Path
import json,copy
W=Path(__file__).resolve().parent;p=W/'project/schema/representation_bindings.json';b=json.loads(p.read_text());r=b['requirements']['IMO-065'];before=copy.deepcopy(r);assert set(r['owners'].values())=={'operationalContext'}
for key in r['owners']:r['owners'][key]='ship'
r['target_owner']='ship';p.write_text(json.dumps(b,indent=2)+'\n')
basis='Polar Code 8.2.3.3 describes the survival resource assembly and its combined functions, duration and abandonment-environment context, not an assertion that each individual item provides every function. The existing scalar fields therefore explicitly describe the supplied whole-vessel survival-plan/scenario record at the ship node, consistent with the existing whole-vessel rescue-time record. A separate operationalContext RDF node is unnecessary for this declared scalar plan representation. No missing scenario, resource, capacity, duration, adequacy or environmental fact is fabricated; full physical inventory/authenticity remains outside certified research scope.'
x=dict(requirement_id='IMO-065',source_clause='Polar Code 8.2.3.3',kind='EXPLICIT_AGGREGATE_SURVIVAL_PLAN_RECORD',basis=basis,before=before,after=r)
(W/'SURVIVAL_PLAN_RECORD_RESOLUTION.json').write_text(json.dumps(x,indent=2)+'\n');p=W/'MAPPING_RESOLUTION_LEDGER.json';l=json.loads(p.read_text());l['changes'].append(x);l['roles']['IMO-065']=basis;p.write_text(json.dumps(l,indent=2)+'\n')
s=(W/'assess_final.py').read_text().replace("  for rid,raw in sorted(s.requirements.items()):", "  for rid,raw in sorted(s.requirements.items()):\n   if rid!='IMO-065':continue").replace("W/'RESOLVED_READINESS_FINAL.json'", "W/'SURVIVAL_PLAN_READINESS.json'");(W/'assess_survival_plan.py').write_text(s)
