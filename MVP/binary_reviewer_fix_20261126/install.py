"""Install only staged reviewer-routing changes; preserve research outputs."""
from pathlib import Path
import json,hashlib,shutil,os
here=Path(__file__).resolve().parent;root=here.parent.parent/'NLTLv2.0';stage=here/'stage';old=json.loads((here/'recovery_manifest.json').read_text())['files'];changes=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for folder in ['src','tests','scripts','prompts','configs','evaluation','schema','data','docs']:
 for p in (stage/folder).rglob('*'):
  if not p.is_file() or '__pycache__' in p.parts:continue
  name=str(p.relative_to(stage));before=old.get(name);after=sha(p)
  if before==after:continue
  if folder in ['data','schema','evaluation','configs']:raise ValueError('UNEXPECTED_PROTECTED_CHANGE '+name)
  dest=root/name
  if before is None and dest.exists() or before is not None and (not dest.is_file() or sha(dest)!=before):raise ValueError('CONCURRENT_CHANGE '+name)
  changes.append(dict(file=name,before=before,after=after))
(here/'install_manifest.json').write_text(json.dumps(dict(changes=changes),indent=2)+'\n')
if os.environ.get('NLTL_INSTALL_BINARY_REVIEWER')!='YES':raise SystemExit('Preview only; no installation')
existing={str(p.relative_to(root)):(p.stat().st_size,p.stat().st_mtime_ns) for p in (root/'outputs').rglob('*') if p.is_file()}
for x in changes:
 dest=root/x['file'];temp=dest.with_name(dest.name+'.binary-install-temp')
 if temp.exists():raise ValueError('INSTALL_TEMP_EXISTS '+str(temp))
 shutil.copy2(stage/x['file'],temp)
for x in changes:
 dest=root/x['file'];os.replace(dest.with_name(dest.name+'.binary-install-temp'),dest)
changed=[n for n,v in existing.items() if not (root/n).is_file() or ((root/n).stat().st_size,(root/n).stat().st_mtime_ns)!=v]
(here/'installation_receipt.json').write_text(json.dumps(dict(installed_files=len(changes),historical_output_files_checked=len(existing),historical_output_changes=changed,model_calls=0),indent=2)+'\n')
if changed:raise ValueError('HISTORICAL_OUTPUT_CHANGED')
print('Installed binary reviewer workflow; historical experiments unchanged.')
