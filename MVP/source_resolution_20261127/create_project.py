from pathlib import Path
import json,shutil,hashlib
W=Path(__file__).resolve().parent;R=W.parent.parent/'NLTLv2.0';D=W/'project';load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if D.exists():raise ValueError('ISOLATED_PROJECT_EXISTS')
base=load(R/'outputs/audits/20261127_EXPANDED_READY_N8_V1/plan.json');files=set()
for name in ['pyproject.toml','requirements-lock.txt','README.md']:files.add(name)
for folder in ['src','tests','prompts','configs','schema','data/requirements','data/admissions','scripts','evaluation']:
 for f in (R/folder).rglob('*'):
  if f.is_file() and '__pycache__' not in f.parts and f.suffix!='.pyc':files.add(str(f.relative_to(R)))
for lockname in [base['freeze_lock'],base['evaluation_lock']]:
 files.add(lockname);files.update(load(R/lockname)['files'])
# Existing approved input provenance/locks used by inherited evaluation helpers.
for f in (R/'outputs/audits').glob('20261125_*/*'):
 if f.is_file() and f.suffix in ['.json','.txt']:files.add(str(f.relative_to(R)))
for name in [base['evaluation_selection'],base['freeze_lock'],base['evaluation_lock']]+list(base['manifests'].values()):files.add(name)
D.mkdir();hashes={}
for name in sorted(files):
 src=R/name
 if not src.is_file():raise ValueError('SOURCE_MISSING '+name)
 dest=D/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest);hashes[name]=sha(src);assert sha(dest)==hashes[name]
(W/'RECOVERY_SOURCE_HASHES.json').write_text(json.dumps(dict(original_project=str(R),isolated_project=str(D),files=hashes,historical_files_changed=False),indent=2)+'\n');print('Isolated project created:',D,'files',len(files))
