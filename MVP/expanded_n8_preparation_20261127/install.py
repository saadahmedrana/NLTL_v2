"""Install only new expansion artifacts after checking every staged hash."""
from pathlib import Path
import json,hashlib,datetime
W=Path(__file__).resolve().parent;R=W.parent.parent/'NLTLv2.0';S=W/'stage';A='outputs/audits/20261127_EXPANDED_READY_N8_V1'
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=load(W/'INSTALL_MANIFEST.json');files=m['files'];actual={str(f.relative_to(S)) for f in S.rglob('*') if f.is_file()}
if actual!=set(files):raise ValueError('STAGE_FILE_SET_CHANGED')
for name,h in files.items():
 dest=(R/name).resolve()
 if not dest.is_relative_to(R.resolve()):raise ValueError('PATH_ESCAPE')
 if dest.exists():raise ValueError('EXISTING_FILE_NO_OVERWRITE '+name)
 if sha(S/name)!=h:raise ValueError('STAGED_FILE_CHANGED '+name)
plan=load(S/A/'plan.json')
for manifest in [load(S/plan['freeze_lock'])['files'],load(S/plan['evaluation_lock'])['files'],plan['control_files']]:
 for name,h in manifest.items():
  f=S/name if (S/name).exists() else R/name
  if sha(f)!=h:raise ValueError('PREINSTALL_RESOURCE_CHANGED '+name)
for name,h in plan['external_controls'].items():
 if sha(Path(name))!=h:raise ValueError('PREINSTALL_EXTERNAL_CONTROL_CHANGED '+name)
installed=[]
try:
 for name,h in files.items():
  dest=R/name;dest.parent.mkdir(parents=True,exist_ok=True)
  with dest.open('xb') as out:out.write((S/name).read_bytes())
  if sha(dest)!=h:raise ValueError('INSTALLED_HASH_MISMATCH '+name)
  installed.append(name)
except Exception:
 # Only newly created files with our exact hashes are eligible for rollback.
 for name in reversed(installed):
  dest=R/name
  if dest.is_file() and sha(dest)==files[name]:dest.unlink()
 raise
receipt=dict(installed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),requirements=len(plan['requirements']),files=len(installed),all_hashes_verified=True,production_code_or_prompts_modified=False,model_calls=0,plan_sha256=sha(R/A/'plan.json'),historical_files_overwritten=0)
(W/'INSTALL_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
