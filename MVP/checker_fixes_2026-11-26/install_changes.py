import pathlib,hashlib,json,shutil
here=pathlib.Path(__file__).resolve().parent;root=here.parent.parent/'NLTLv2.0';stage=here/'staging'
files=['src/nltlv2/checks.py','src/nltlv2/sparql_analysis.py','src/nltlv2/runner.py','tests/test_general_pipeline.py','tests/test_query_checker_fixes.py']
old=json.loads((root/'outputs/experiments/20261125_20_10_GPTOSS_TRF_015_01/freeze_lock.json').read_text())['files']
protected={}
for lock in [old,json.loads((root/'outputs/audits/20261125_TWENTY_REQUIREMENT_APPROVAL_PREPARATION/evaluation_resources.lock.json').read_text())['files']]:
 for name in lock:
  path=root/name
  if name not in files:protected[name]=hashlib.sha256(path.read_bytes()).hexdigest()
for prefix in ['schema','data','prompts','docs']:
 for path in (root/prefix).rglob('*'):
  if path.is_file():protected[str(path.relative_to(root))]=hashlib.sha256(path.read_bytes()).hexdigest()
(here/'protected_before.json').write_text(json.dumps(protected,indent=2)+'\n')
for name in files:
 src=stage/name;dst=root/name
 if dst.exists():
  if name in old and hashlib.sha256(dst.read_bytes()).hexdigest()!=old[name]:raise ValueError('CONCURRENT_SOURCE_CHANGE '+name)
  before=here/'before'/name;before.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(dst,before)
 shutil.copyfile(src,dst)
print('Installed focused changes:',files)
