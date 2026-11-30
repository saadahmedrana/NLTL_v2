from pathlib import Path
import csv,json,collections,hashlib
ROOT=Path('..').resolve();HERE=Path(__file__).resolve().parent;records={}
base=ROOT/'NLTL_RUN01_FOUR_ARCHITECTURES_20260915T182442/generated_rule_manifests'
for file in ['full_generated_rules.jsonl','full_repair_v2_generated_rules.jsonl','no_semantic_generated_rules.jsonl']:
 items=[json.loads(x) for x in (base/file).read_text().splitlines()];out=[]
 for item in items:
  p=ROOT/item['run_metadata_path'];row=next(csv.DictReader(p.open()));out.append(dict(requirement=item['requirement_id'],attempts=int(row['ATTEMPTS']),status=row['FINAL_STATUS'],accepted=row['ACCEPTED']=='True',model=item['model_identifier'],metadata=str(p)))
 records[file]=out
# Explicit comparison cohort from old Sol full sweep.
p=ROOT/'MVP/SHACL_GENERATION_PIPELINE/outputs/development_r13_sol_full268_max4_01/sessions'
f=next(p.glob('*/batch_result.json'));d=json.loads(f.read_text());records['old_sol_full268_max4']=[dict(requirement=x['requirement_id'],attempts=x.get('attempts'),status=x['status'],accepted=x.get('accepted',False)) for x in d['results']]
# Newer n<=3 implementation, actual requests/results not merely configuration.
p=ROOT/'NLTLv2.0/outputs/experiments'
for label,dirs in [('checker_development20',[(rid,p/run/rid/'NLTL/run.json') for rid,run in json.loads((p/'GPTOSS_CHECKER_DEVELOPMENT20_20261126_01/pair_ids.json').read_text()).items()]),('previous_gptoss20',[(q.name.split('20261125_20_10_GPTOSS_')[1].removesuffix('_01').replace('_','-'),next(q.glob('*/NLTL/run.json'))) for q in p.glob('20261125_20_10_GPTOSS_*_01') if list(q.glob('*/NLTL/run.json'))])]:
 out=[]
 for rid,q in dirs:
  x=json.loads(q.read_text());out.append(dict(requirement=rid,attempts=x['candidate_attempts'],status=x['status'],accepted=x.get('accepted_version') is not None,repairs=x.get('repair_counts'),metadata=str(q)))
 records[label]=out
summaries={}
for label,items in records.items():
 summaries[label]=dict(requirements=len(items),attempt_distribution=dict(collections.Counter(x['attempts'] for x in items)),accepted_at=dict(collections.Counter(x['attempts'] for x in items if x['accepted'])),status_distribution=dict(collections.Counter(x['status'] for x in items)),exhausted=[x['requirement'] for x in items if 'EXHAUST' in x['status']],reached_3=sum(x['attempts'] is not None and x['attempts']>=3 for x in items),reached_4=sum(x['attempts'] is not None and x['attempts']>=4 for x in items))
print(json.dumps(summaries,indent=2));(HERE/'historical_counts.json').write_text(json.dumps(dict(summary=summaries,records=records),indent=2)+'\n')
