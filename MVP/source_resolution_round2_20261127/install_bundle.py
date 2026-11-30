"""Install only new frozen resources into the isolated project. No overwrite."""
from pathlib import Path
import json,hashlib,shutil
W=Path(__file__).resolve().parent;R=W/'project';S=W/'stage';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();manifest=json.loads((W/'INSTALL_MANIFEST.json').read_text())
for name,h in manifest['files'].items():
 assert sha(S/name)==h,name
 if (R/name).exists():raise ValueError('INSTALL_WOULD_OVERWRITE '+name)
for name,h in manifest['files'].items():
 target=R/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/name,target);assert sha(target)==h
(W/'INSTALL_RECEIPT.json').write_text(json.dumps(dict(installed_files=len(manifest['files']),all_new=True,all_sha256_verified=True,project=str(R),original_project_unchanged=True,model_calls=0),indent=2)+'\n');print('Installed '+str(len(manifest['files']))+' new frozen resources; no overwrite.')
