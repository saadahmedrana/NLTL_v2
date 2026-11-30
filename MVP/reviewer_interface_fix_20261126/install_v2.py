from pathlib import Path
import json,hashlib,shutil,os
h=Path(__file__).resolve().parent;root=h.parent.parent/'NLTLv2.0';stage=h/'stage';old=json.loads((h/'interface_v1_executed_manifest.json').read_text())['files'];changes=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for folder in ['src','tests','scripts','prompts','docs']:
 for p in (stage/folder).rglob('*'):
  if not p.is_file() or '__pycache__' in p.parts:continue
  name=str(p.relative_to(stage));before=sha(root/name) if (root/name).is_file() else None;after=sha(p)
  if before==after:continue
  if name in old and before!=old[name]:raise ValueError('CONCURRENT_CHANGE '+name)
  if name not in old and before is not None:raise ValueError('UNEXPECTED_EXISTING_CHANGE '+name)
  changes.append(dict(file=name,before=before,after=after))
(h/'install_manifest_v2.json').write_text(json.dumps({'changes':changes},indent=2)+'\n')
if os.environ.get('NLTL_INSTALL_REVIEW_INTERFACE_V2')!='YES':raise SystemExit('Preview only')
existing={str(p.relative_to(root)):(p.stat().st_size,p.stat().st_mtime_ns) for p in (root/'outputs').rglob('*') if p.is_file()}
for x in changes:shutil.copy2(stage/x['file'],root/x['file'])
changed=[n for n,v in existing.items() if not (root/n).is_file() or ((root/n).stat().st_size,(root/n).stat().st_mtime_ns)!=v]
(h/'installation_receipt_v2.json').write_text(json.dumps(dict(installed_files=len(changes),historical_output_files_checked=len(existing),historical_output_changes=changed,model_calls=0),indent=2)+'\n')
if changed:raise ValueError('HISTORICAL_OUTPUT_CHANGED')
print('Installed typed source-selector fix; historical outputs unchanged.')
