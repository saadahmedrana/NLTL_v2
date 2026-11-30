from pathlib import Path
import json,hashlib,shutil,os
h=Path(__file__).resolve().parent;r=h.parent.parent/'NLTLv2.0';stage=h/'stage';old=json.loads((h/'recovery_manifest.json').read_text())['files'];changes=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for folder in ['src','tests','scripts','prompts','configs','evaluation','schema','data','docs']:
 for p in (stage/folder).rglob('*'):
  if not p.is_file() or '__pycache__' in p.parts:continue
  name=str(p.relative_to(stage));before=old.get(name);after=sha(p)
  if before==after:continue
  if folder in ['data','schema','evaluation','configs']:raise ValueError('PROTECTED_RESOURCE_CHANGE '+name)
  dest=r/name
  if before is None and dest.exists() or before is not None and (not dest.is_file() or sha(dest)!=before):raise ValueError('CONCURRENT_CHANGE '+name)
  changes.append(dict(file=name,before=before,after=after))
(h/'install_manifest.json').write_text(json.dumps({'changes':changes},indent=2)+'\n')
if os.environ.get('NLTL_INSTALL_REVIEW_INTERFACE')!='YES':raise SystemExit('Preview only')
existing={str(p.relative_to(r)):(p.stat().st_size,p.stat().st_mtime_ns) for p in (r/'outputs').rglob('*') if p.is_file()}
for x in changes:
 dest=r/x['file'];temp=dest.with_name(dest.name+'.interface-install-temp')
 if temp.exists():raise ValueError('TEMP_EXISTS '+str(temp))
 shutil.copy2(stage/x['file'],temp)
for x in changes:
 dest=r/x['file'];os.replace(dest.with_name(dest.name+'.interface-install-temp'),dest)
changed=[name for name,v in existing.items() if not (r/name).is_file() or ((r/name).stat().st_size,(r/name).stat().st_mtime_ns)!=v]
(h/'installation_receipt.json').write_text(json.dumps(dict(installed_files=len(changes),historical_output_files_checked=len(existing),historical_output_changes=changed,model_calls=0),indent=2)+'\n')
if changed:raise ValueError('HISTORICAL_OUTPUT_CHANGED')
print('Installed review interface; historical outputs unchanged.')
