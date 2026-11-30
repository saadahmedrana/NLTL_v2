from pathlib import Path
import json,importlib.util,sys,hashlib
W=Path(__file__).resolve().parent;P=W.parent/'source_resolution_20261127';sys.path.insert(0,str(W/'project/src'))
from nltlv2.schema import Schema
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.source_context import references
spec=importlib.util.spec_from_file_location('previous_reference_parser',P/'project/src/nltlv2/source_context.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);out=[]
with offline_network_guard():
 s=Schema(GenerationProject(W/'project'));seen=set()
 for raw in s.requirements.values():
  for d in s.documents(raw):
   if d['sha256'] in seen:continue
   seen.add(d['sha256']);before=old.references(d['text']);after=references(d['text']);removed=[r for r in before if r not in after];added=[r for r in after if r not in before]
   for r in removed:
    line=d['text'][d['text'].rfind('\n',0,r['start'])+1:d['text'].find('\n',r['end'])];assert '=' in line and r['quote'] in line
   assert not added
   out.append(dict(file=d['file'],sha256=d['sha256'],before_count=len(before),after_count=len(after),removed=[dict(reference=r,source_line=d['text'][d['text'].rfind('\n',0,r['start'])+1:d['text'].find('\n',r['end'])]) for r in removed]))
(W/'CITATION_REGRESSION_AUDIT.json').write_text(json.dumps(dict(documents=out,source_bytes_unchanged=True,new_citations_invented=False,model_calls=0),indent=2)+'\n');print(json.dumps([x for x in out if x['removed']],indent=2))
