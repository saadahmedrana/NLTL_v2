"""Exposed development checker replay only; never import independent evaluation."""
import sys,json,pathlib,hashlib,time
from nltlv2.core import Project,Candidate,offline_network_guard
from nltlv2.schema import Schema
from nltlv2.checks import check,runtime_probe,reconcile_technical_claims
from nltlv2.admission import load_admission
root=pathlib.Path(sys.argv[1]).resolve();dest=pathlib.Path(sys.argv[2]);project=Project(root);schema=Schema(project);results=[];before={}
with offline_network_guard():
 for b in sorted((root/'outputs/experiments').glob('20261125_20_10_GPTOSS_*')):
  m=json.loads((b/'manifest.frozen.json').read_text());rid=m['requirements'][0];d=b/rid/'NLTL';cfg=m['config'];admission=load_admission(project,cfg,schema,rid)['context']
  schema.context(rid)
  for f in sorted(d.glob('candidate_*.ttl')):
   code=f.read_text();h=hashlib.sha256(f.read_bytes()).hexdigest();before[str(f)]=h;c=Candidate(int(f.stem[-2:]),code,code);start=time.monotonic();fs=check(c,schema,rid,admission=admission);probe=None
   if not any(x.blocking for x in fs):
    execution,probe=runtime_probe(c,schema);fs+=execution
   claims=[]
   for review in d.glob('review_validated_*.json'):
    r=json.loads(review.read_text())
    if r.get('candidate_sha256')!=c.sha256:continue
    from nltlv2.core import Finding
    raw=[Finding(**x) for x in r.get('findings',[])];_,ledger=reconcile_technical_claims(c,raw,fs,probe or {});claims+=ledger
   results.append(dict(requirement=rid,version=c.version,sha256=h,path=str(f),findings=[x.asdict() for x in fs],probe=probe,technical_claim_reconciliation=claims,elapsed_seconds=time.monotonic()-start))
assert all(hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==h for f,h in before.items())
dest.write_text(json.dumps(dict(label='EXPOSED_SAVED_CANDIDATE_CHECKER_DIAGNOSTICS_NOT_HELD_OUT',model_calls=0,evaluation_case_reruns=0,candidates_unchanged=True,results=results),indent=2)+'\n')
print(len(results),'saved candidates checked; no generation or evaluation cases run')
