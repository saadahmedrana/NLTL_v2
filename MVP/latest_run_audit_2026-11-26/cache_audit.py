"""Hash/group saved artifacts only. No RDF query, validator or production imports."""
import pathlib,json,hashlib,collections
H=pathlib.Path(__file__).resolve().parent;ROOT=H.parent.parent/'NLTLv2.0';R=ROOT/'outputs/experiments';G=R/'GPTOSS_CHECKER_DEVELOPMENT20_20261126_01'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
groups=collections.defaultdict(list);all_by_req={};input_refs={};configs={};verified_shapes=set()
for rid,bid in load(G/'pair_ids.json').items():
 B=R/bid;m=load(B/'manifest.frozen.json');selection=load(ROOT/m['evaluation_selection']);cases={c['case_id']:c for c in selection['cases'] if c['requirement_id']==rid};lock=load(ROOT/m['evaluation_lock']);complete=load(B/'evaluation/evaluation_complete.json');frozen=load(B/'freeze_lock.json')
 # Each pair's evaluation runs all arms within one process. Do not assume
 # cross-process/cross-run package or configuration equivalence.
 config=dict(pair_evaluation_session=bid,evaluation_resource_lock_sha256=sha(ROOT/m['evaluation_lock']),frozen_runtime_files={k:v for k,v in frozen['files'].items() if k.startswith(('src/','evaluation/')) or k in {'pyproject.toml','requirements-lock.txt'}},evaluation_policy=complete['evaluation_policy'])
 configs[rid]=dict(config_hash=digest(config),config=config)
 rows=load(B/'evaluation/all_candidate_diagnostics.json');all_by_req[rid]=collections.Counter()
 for row in rows:
  sp=ROOT/row['shape'];assert sha(sp)==row['sha256'];verified_shapes.add(str(sp))
  for kind,verdict in row['verdicts'].items():
   field='fixture' if kind=='fixture' else 'counterfactual';relative=cases[row['case_id']][field];ip=ROOT/relative;ih=sha(ip);assert ih==lock['files'][relative]
   input_refs[relative]=ih;key=digest(dict(shape_sha256=row['sha256'],input_sha256=ih,configuration_sha256=digest(config)))
   groups[key].append(dict(requirement=rid,workflow=row['workflow'],version=row['version'],case_id=row['case_id'],kind=kind,shape=row['shape'],shape_sha256=row['sha256'],input=relative,input_sha256=ih,configuration_sha256=digest(config),verdict=verdict))
   all_by_req[rid]['observations']+=1
repeats={k:v for k,v in groups.items() if len(v)>1};saved=sum(len(v)-1 for v in repeats.values());conflicts=[];statuses=collections.Counter();reqs=collections.Counter()
for k,group in repeats.items():
 reqs[group[0]['requirement']]+=len(group)-1
 def semantic(v):
  return dict(conforms=v.get('conforms'),status=v.get('status'),error=v.get('error'),violations=sorted([(x.get('focus'),x.get('path'),x.get('component'),tuple(sorted(x.get('messages',[])))) for x in v.get('violations',[])]))
 if len({digest(semantic(r['verdict'])) for r in group})>1:conflicts.append(k)
 for r in group[1:]:statuses[r['verdict'].get('status','VALIDATOR_RESULT_OR_ENGINE_ERROR')]+=1
result=dict(scope='Latest run only; exact byte hashes; raw validation tier within the same pair evaluation process',observations=sum(len(v) for v in groups.values()),unique_shape_input_config_keys=len(groups),duplicate_groups=len(repeats),redundant_observations=saved,duplicate_observations_by_requirement=dict(reqs),duplicate_saved_statuses=dict(statuses),semantic_output_conflicts=conflicts,verified_shape_artifacts=len(verified_shapes),verified_input_files=len(input_refs),input_hashes=input_refs,configuration_fingerprints=configs,duplicate_groups_detail=repeats)
(H/'cache_groups.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items() if k not in ['input_hashes','configuration_fingerprints','duplicate_groups_detail']})
# Save source/input references for manual interpretation without executing them.
for rid in ['I2-005','I2-048','I2-066','TRF-018']:
 B=R/load(G/'pair_ids.json')[rid];m=load(B/'manifest.frozen.json');cs=[c for c in load(ROOT/m['evaluation_selection'])['cases'] if c['requirement_id']==rid]
 for c in cs:
  if (rid=='I2-005' and c['expected']=='PASS') or (rid=='TRF-018' and c['expected']=='PASS'):
   print('\nINPUT',rid,c['case_id']);print((ROOT/c['fixture']).read_text()[:1900])
