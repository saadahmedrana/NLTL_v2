"""Restore one losslessly compacted run. Never overwrites different bytes."""
from pathlib import Path
import argparse,json,tarfile,hashlib
H=Path(__file__).resolve().parent;ROOT=H.parent.parent/'NLTLv2.0'
p=argparse.ArgumentParser();p.add_argument('--name',required=True);p.add_argument('--bucket',choices=['experiments','smoke_tests'],default='experiments');a=p.parse_args()
plan=json.loads((H/'plan.json').read_text());receipt=json.loads((H/'receipt.json').read_text());g=next(x for x in plan['groups'] if x['name']==a.name and x['bucket']==a.bucket);record=next(x for x in receipt['completed'] if x['name']==a.name and x['bucket']==a.bucket);archive=ROOT/record['archive']
if hashlib.sha256(archive.read_bytes()).hexdigest()!=record['archive_sha256']:raise ValueError('ARCHIVE_HASH_CHANGED')
expected={x['path']:x for x in g['files']};restored=0
with tarfile.open(archive,'r:gz') as t:
 for m in t.getmembers():
  if not m.isfile() or m.name not in expected:raise ValueError('UNEXPECTED_ARCHIVE_MEMBER')
  target=(ROOT/m.name).resolve()
  if not target.is_relative_to((ROOT/'outputs'/a.bucket).resolve()):raise ValueError('RESTORE_PATH_ESCAPE')
  data=t.extractfile(m).read();sha=expected[m.name]['sha256']
  if hashlib.sha256(data).hexdigest()!=sha:raise ValueError('MEMBER_HASH_CHANGED')
  if target.exists():
   if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest()!=sha:raise ValueError('RESTORE_WOULD_OVERWRITE '+str(target))
   continue
  target.parent.mkdir(parents=True,exist_ok=True)
  with target.open('xb') as f:f.write(data)
  restored+=1
print('Restored',restored,'files for',a.name,'without overwriting existing content.')
