"""Explicit, lossless historical compaction. Never recursively deletes outputs."""
from pathlib import Path
import argparse,json,hashlib,tarfile,os,subprocess,time
H=Path(__file__).resolve().parent;ROOT=H.parent.parent/'NLTLv2.0';OUT=ROOT/'outputs';ARCH=OUT/'archives/20261126_HISTORICAL_COMPACTION_01'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def keep(p):
 rel=p.relative_to(ROOT);name=p.name
 if p.is_symlink():return True
 if any(word in name.lower() for word in ['freeze','approval']):return True
 if any(part in {'fixtures','counterparts','data','schema','evaluation_inputs','test_dependencies','tokenizer_cache','tokenizer_runtime'} for part in rel.parts):return True
 if rel.as_posix() in KEEP:return True
 if name in {'manifest.frozen.json','plan.frozen.json','freeze_lock.json','dispatch_closed.json','pair_ids.json','selected_outputs.json','candidate_inventory.json','summary.json','DEVELOPMENT20_SUMMARY.json','REPORT.txt','DEVELOPMENT20_REPORT.txt','progress.json'}:return True
 if 'dispatch_manifests' in rel.parts:return True
 return False
KEEP={
 'outputs/experiments/20261124_V0111_HOSTED_GPT_OSS_SHARED_START_REPLACEMENT_SMOKE_01/provider/call_003_response.json',
 'outputs/experiments/20261124_V0111_HOSTED_GPT_OSS_SHARED_START_REPLACEMENT_SMOKE_01/provider/call_004_response.json'}
# Preserve executable/frozen dependencies regardless of filename.
for f in (OUT/'audits').rglob('*.json'):
 try:o=json.loads(f.read_text())
 except (ValueError,OSError):continue
 if isinstance(o,dict) and isinstance(o.get('files'),dict):KEEP.update(n for n in o['files'] if n.startswith('outputs/'))

def inventory():
 groups=[]
 for bucket in ['experiments','smoke_tests']:
  for d in sorted((OUT/bucket).iterdir()):
   if not d.is_dir() or d.is_symlink():continue
   selected=[];retained=[]
   for p in sorted(d.rglob('*')):
    if not p.is_file() or p.is_symlink():continue
    row=dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=digest(p))
    (retained if keep(p) else selected).append(row)
   if selected:groups.append(dict(bucket=bucket,name=d.name,files=selected,retained=retained,total_bytes=sum(x['bytes'] for x in selected)))
 return dict(root=str(ROOT),archive_root=str(ARCH),groups=groups,uncompressed_bytes_to_remove=sum(g['total_bytes'] for g in groups),files_to_remove=sum(len(g['files']) for g in groups),policy='Lossless archive verified by SHA256 for every member before each original is unlinked. No approvals/freezes/source/evaluation inputs/recovery points removed. Retained metadata leaves used run IDs unavailable for overwrite. Historical runs require restoration before full reanalysis.')

def apply(plan):
 if ARCH.exists():raise ValueError('ARCHIVE_DESTINATION_EXISTS_NO_OVERWRITE')
 # Reject live launches; ignore our own inventory/tool shell command text.
 processes=subprocess.check_output(['/bin/ps','-axo','pid=,comm=,args='],text=True)
 live=[line for line in processes.splitlines() if 'python' in line.lower() and any(s in line for s in ['-m nltlv2.hosted_pilot','scripts/iterative_development20.py launch','scripts/iterative_smoke.py launch','scripts/operational_workflow_smoke.py launch'])]
 if live:raise ValueError('LIVE_PIPELINE_PROCESS_DETECTED; nothing archived or deleted')
 ARCH.mkdir(parents=True);done=[];start=time.monotonic()
 for i,g in enumerate(plan['groups'],1):
  target=ARCH/g['bucket']/(g['name']+'.tar.gz');target.parent.mkdir(exist_ok=True)
  for f in g['files']:
   p=ROOT/f['path']
   if p.is_symlink() or not p.is_file() or digest(p)!=f['sha256']:raise ValueError('FILE_CHANGED '+f['path'])
  with tarfile.open(target,'w:gz',compresslevel=6) as archive:
   for f in g['files']:archive.add(ROOT/f['path'],arcname=f['path'],recursive=False)
  with tarfile.open(target,'r:gz') as archive:
   members=archive.getmembers()
   if len(members)!=len(g['files']):raise ValueError('ARCHIVE_MEMBER_COUNT')
   for member,f in zip(members,g['files']):
    stream=archive.extractfile(member)
    if member.name!=f['path'] or not member.isfile() or hashlib.sha256(stream.read()).hexdigest()!=f['sha256']:raise ValueError('ARCHIVE_VERIFICATION_FAILED')
  # All members verified. Recheck originals immediately before unlinking.
  for f in g['files']:
   p=ROOT/f['path']
   if digest(p)!=f['sha256']:raise ValueError('FILE_CHANGED_BEFORE_UNLINK '+f['path'])
   p.unlink()
  base=OUT/g['bucket']/g['name']
  for p in sorted(base.rglob('*'),key=lambda x:len(x.parts),reverse=True):
   if p.is_dir() and not p.is_symlink() and not any(p.iterdir()):p.rmdir()
  record=dict(bucket=g['bucket'],name=g['name'],archive=target.relative_to(ROOT).as_posix(),archive_sha256=digest(target),archive_bytes=target.stat().st_size,removed_bytes=g['total_bytes'],removed_files=len(g['files']))
  done.append(record)
  (H/'receipt.partial.json').write_text(json.dumps(dict(completed=done),indent=2)+'\n')
  if i%10==0:print(f'Archived and verified {i}/{len(plan["groups"])} groups; elapsed {time.monotonic()-start:.1f}s',flush=True)
 # Every retained file must still have its original bytes.
 for g in plan['groups']:
  for f in g['retained']:
   if digest(ROOT/f['path'])!=f['sha256']:raise ValueError('RETAINED_FILE_CHANGED '+f['path'])
 receipt=dict(completed=done,removed_bytes=sum(x['removed_bytes'] for x in done),archive_bytes=sum(x['archive_bytes'] for x in done),net_logical_bytes_saved=sum(x['removed_bytes']-x['archive_bytes'] for x in done),removed_files=sum(x['removed_files'] for x in done),retained_hashes_verified=True,model_calls=0,elapsed_seconds=time.monotonic()-start)
 (H/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');(ARCH/'INDEX.json').write_text(json.dumps(receipt,indent=2)+'\n')
 (ARCH/'FILE_MANIFEST.json').write_text(json.dumps(plan,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k!='completed'},indent=2),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');a=p.parse_args()
 if a.apply:apply(json.loads((H/'plan.json').read_text()))
 else:
  plan=inventory();(H/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');print(json.dumps({k:v for k,v in plan.items() if k!='groups'},indent=2))
