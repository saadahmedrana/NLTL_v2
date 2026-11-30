"""Delete only enumerated new redundant RDF staging copies/previews/bytecode.
Retain installed inputs, all locks/freezes, source PDFs, proof JSON and history.
"""
from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent;R=W/'project';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();items=[]
for dirname in ['stage','stage_pass1']:
 base=W/dirname
 for p in (base/'evaluation/fixtures/source_resolved_n8_20261127').rglob('*.ttl'):
  relative=p.relative_to(base);installed=R/relative
  assert installed.is_file() and sha(p)==sha(installed)
  items.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size,reason='New redundant staging copy; exact installed evaluation input preserved and hash verified.',preserved_copy=str(installed)))
for p in (W/'tmp/pdfs').glob('*.png'):
 items.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size,reason='Disposable rendered PDF preview; original PDFs, page text and visual-review record retained.'))
for p in (W/'__pycache__').glob('*.pyc'):
 items.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size,reason='New disposable helper Python bytecode; source scripts retained.'))
record=dict(files=items,file_count=len(items),bytes_removed=sum(i['bytes'] for i in items),historical_outputs_removed=False,installed_inputs_removed=False,source_or_freeze_files_removed=False,recovery_point_removed=False,population_proof_cache_metadata_retained=True,model_calls=0)
(W/'CLEANUP_RECORD.json').write_text(json.dumps(record,indent=2)+'\n')
for item in items:
 p=Path(item['path']);assert p.is_relative_to(W) and not p.is_relative_to(R);assert p.is_file() and sha(p)==item['sha256'];p.unlink()
# Remove only empty known temporary directories, never an output or resource tree.
for base in [W/'stage/evaluation',W/'stage_pass1/evaluation',W/'tmp',W/'__pycache__']:
 if base.exists():
  for d in sorted((x for x in base.rglob('*') if x.is_dir()),key=lambda p:len(p.parts),reverse=True):
   if not any(d.iterdir()):d.rmdir()
  if not any(base.iterdir()):base.rmdir()
print(json.dumps({k:v for k,v in record.items() if k!='files'},indent=2))
