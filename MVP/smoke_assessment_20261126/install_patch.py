from pathlib import Path
import json,hashlib,shutil,os
h=Path(__file__).resolve().parent;r=h.parent.parent/'NLTLv2.0';stage=h.parent/'workflow_revision_2026-11-26/stage'
old=json.loads((h/'recovery_v1_manifest.json').read_text())['files'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();changes=[]
for name,before in old.items():
 p=stage/name;after=sha(p)
 if after==before:continue
 if sha(r/name)!=before:raise ValueError('CONCURRENT_SOURCE_CHANGE '+name)
 changes.append(dict(file=name,before=before,after=after))
(h/'patch_manifest.json').write_text(json.dumps(dict(changes=changes,model_calls=0,regulatory_answers_changed=False),indent=2)+'\n')
if os.environ.get('NLTL_INSTALL_CONFLICT_HANDOFF_PATCH')!='YES':raise SystemExit('Preview only')
existing={str(p.relative_to(r)):(p.stat().st_size,p.stat().st_mtime_ns) for p in (r/'outputs').rglob('*') if p.is_file()}
for x in changes:shutil.copy2(stage/x['file'],r/x['file'])
changed=[n for n,v in existing.items() if not (r/n).is_file() or ((r/n).stat().st_size,(r/n).stat().st_mtime_ns)!=v]
(h/'patch_receipt.json').write_text(json.dumps(dict(changed_files=len(changes),historical_output_files_checked=len(existing),historical_output_changes=changed,model_calls=0,validation_reruns=0),indent=2)+'\n')
if changed:raise ValueError('HISTORICAL_OUTPUT_CHANGED')
print('Installed conflict handoff patch; historical outputs unchanged.')
