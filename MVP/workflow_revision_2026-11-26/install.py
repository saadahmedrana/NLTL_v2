"""Install only reviewed staged files; preserve pre-existing edits and all outputs."""
from pathlib import Path
import hashlib,json,os,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent/'NLTLv2.0';STAGE=HERE/'stage'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
recovery=json.loads((HERE/'recovery_manifest.json').read_text());changes=[]
if sha(HERE/'recovery_pre_iterative.tar.gz')!=recovery['archive_sha256']:raise ValueError('RECOVERY_ARCHIVE_CHANGED')
for folder in ['src','tests','scripts','prompts','configs','evaluation','schema','data','docs']:
 for p in (STAGE/folder).rglob('*'):
  if not p.is_file() or '__pycache__' in p.parts:continue
  name=str(p.relative_to(STAGE));old=recovery['files'].get(name);new=sha(p)
  if old==new:continue
  if folder in ['data','schema','configs']:raise ValueError('UNEXPECTED_PROTECTED_CHANGE '+name)
  dest=ROOT/name
  if dest.exists() and (old is None or sha(dest)!=old):raise ValueError('CONCURRENT_CHANGE_REFUSED '+name)
  if not dest.exists() and old is not None:raise ValueError('ORIGINAL_FILE_MISSING '+name)
  changes.append(dict(file=name,before=old,after=new))
save(HERE/'install_manifest.json',dict(project=str(ROOT),changes=changes,recovery_sha256=recovery['archive_sha256'],model_calls=0))
print(json.dumps(changes,indent=2))
if os.environ.get('NLTL_INSTALL_STAGED_WORKFLOW')!='YES':raise SystemExit('Manifest prepared only; installation requires explicit environment switch.')
# Save metadata identities for every historical output before any installation.
existing={str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,mtime_ns=p.stat().st_mtime_ns) for p in (ROOT/'outputs').rglob('*') if p.is_file()}
save(HERE/'historical_outputs_before_install.json',existing)
for item in changes:
 dest=ROOT/item['file'];temp=dest.with_name(dest.name+'.iterative-install-temp')
 if temp.exists():raise ValueError('INSTALL_TEMP_EXISTS '+str(temp))
 shutil.copy2(STAGE/item['file'],temp)
for item in changes:
 dest=ROOT/item['file'];os.replace(dest.with_name(dest.name+'.iterative-install-temp'),dest)
for item in changes:
 if sha(ROOT/item['file'])!=item['after']:raise ValueError('INSTALL_INTEGRITY_FAILURE '+item['file'])
changed=[name for name,value in existing.items() if not (ROOT/name).is_file() or dict(bytes=(ROOT/name).stat().st_size,mtime_ns=(ROOT/name).stat().st_mtime_ns)!=value]
save(HERE/'installation_receipt.json',dict(installed_files=len(changes),historical_output_files_checked=len(existing),historical_output_changes=changed,model_calls=0))
if changed:raise ValueError('HISTORICAL_OUTPUT_CHANGED')
print('Installed requested workflow; historical outputs unchanged.')
