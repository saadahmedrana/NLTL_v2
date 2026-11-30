from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent;R=W/'project';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();items=[]
for folder in ['stage','stage_before_reference_fix']:
 base=W/folder
 for p in (base/'evaluation/fixtures/source_resolved2_n8_20261127').rglob('*.ttl'):
  dst=R/p.relative_to(base);assert dst.is_file() and sha(dst)==sha(p);items.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size,preserved_copy=str(dst),reason='New redundant staging RDF copy; exact installed input retained.'))
for p in (W/'__pycache__').glob('*.pyc'):items.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size,reason='Disposable new helper bytecode; source retained.'))
record=dict(files=items,file_count=len(items),bytes_removed=sum(x['bytes'] for x in items),historical_outputs_removed=False,installed_inputs_removed=False,source_or_freeze_files_removed=False,recovery_removed=False,proof_cache_metadata_retained=True,model_calls=0);(W/'CLEANUP_RECORD.json').write_text(json.dumps(record,indent=2)+'\n')
for x in items:
 p=Path(x['path']);assert p.is_relative_to(W) and not p.is_relative_to(R);assert sha(p)==x['sha256'];p.unlink()
for name in ['stage/evaluation','stage_before_reference_fix/evaluation','__pycache__','tmp']:
 base=W/name
 if base.exists():
  for d in sorted((p for p in base.rglob('*') if p.is_dir()),key=lambda p:len(p.parts),reverse=True):
   if not any(d.iterdir()):d.rmdir()
  if not any(base.iterdir()):base.rmdir()
print(json.dumps({k:v for k,v in record.items() if k!='files'},indent=2))
