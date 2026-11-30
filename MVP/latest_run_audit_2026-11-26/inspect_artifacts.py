import pathlib,json,hashlib,collections,re
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent.parent/'NLTLv2.0';EXPS=ROOT/'outputs/experiments';GROUP=EXPS/'GPTOSS_CHECKER_DEVELOPMENT20_20261126_01'
READS={}
def read(p):
 p=p.resolve();raw=p.read_bytes();READS[str(p)]=hashlib.sha256(raw).hexdigest();return raw.decode()
def load(p):return json.loads(read(p))
records=[];notes=[]
for rid,bid in load(GROUP/'pair_ids.json').items():
 b=EXPS/bid;d=b/rid/'NLTL';single=b/rid/'Single-shot';run=load(d/'run.json');history=load(d/'history.json');rows=load(b/'evaluation/all_candidate_diagnostics.json');initial=read(single/'candidate_01.ttl');shared=load(d/'shared_start.json');response=load(single/'response_001.json');request=load(single/'request_001.json');last=max(int(p.stem[-2:]) for p in d.glob('candidate_*.ttl'));code=read(d/f'candidate_{last:02d}.ttl');ctx=load(d/'context.json')
 flags=dict(initial_candidate_bytes_equal=initial==read(d/'candidate_01.ttl'),raw_response_equal=response['text']==shared['response']['text'],shared_response_object_equal=response==shared['response'],initial_request_equal=request==shared['request'],one_physical_initial_generation=load(b/rid/'pair.json')['physical_initial_generations']==1)
 findings=[]
 for p in sorted(d.glob('technical_*.json')):
  t=load(p)
  for f in t['findings']:findings.append(dict(file=str(p),**f))
 protocol=[dict(file=str(p),**load(p)) for p in sorted(d.glob('reviewer_format_failure_*.json'))]
 claims=[dict(file=str(p),entries=load(p)) for p in sorted(d.glob('reviewer_technical_reconciliation_*.json'))]
 reviews=[dict(file=str(p),**load(p)) for p in sorted(d.glob('review_validated_*.json'))]
 requests=[]
 for p in sorted(d.glob('request_*.json')):
  if re.fullmatch('request_[0-9]+.json',p.name):requests.append(dict(file=str(p),**load(p)))
 rec=dict(requirement=rid,base=str(b),identity=flags,status=run['status'],delivery=run['delivery'],repairs=run['repair_counts'],last_version=last,findings=findings,protocol=protocol,technical_claims=claims,reviews=reviews,requests=requests,history=history,evaluation=rows,requirement_text=ctx['requirement']['text'])
 records.append(rec)
 compact_findings=sorted({(f['category'],f['message'],f['excerpt'][:200],f['expected'][:200]) for f in findings})
 positives=[r for r in rows if r['workflow']=='NLTL' and r['version']==last and r['expected']=='PASS' and r.get('conforms') is not True]
 negatives=[r for r in rows if r['workflow']=='NLTL' and r['version']==last and r['expected']=='FAIL']
 notes += [f'\n### {rid}',ctx['requirement']['text'],f"STATUS {run['status']}; delivery {run['delivery']['status']} v{run['delivery']['version']}; last {last}",'TECHNICAL '+str(compact_findings),'PROTOCOL '+str([(p['file'].split('/')[-1],[(e['code'],e['path']) for e in p['validation_errors']]) for p in protocol]),'CLAIMS '+str([[ (e['disposition'],e['raw_claim']['message']) for e in p['entries']] for p in claims]),'REVIEWS '+str([(p['review'].get('decision'),[(i.get('category'),i.get('reason'),i.get('source_excerpt')) for i in p['review'].get('issues',[])]) for p in reviews]),'LAST NEGATIVE STATUSES '+str(collections.Counter(r.get('strict_status') for r in negatives)),'POSITIVE FAIL MESSAGES '+str(sorted({m for r in positives for v in r.get('verdicts',{}).values() for x in v.get('violations',[]) for m in x.get('messages',[])})),'LAST CODE\n'+code]
(HERE/'records.json').write_text(json.dumps(records,indent=2)+'\n');(HERE/'notes.txt').write_text('\n'.join(notes));(HERE/'input_hashes.json').write_text(json.dumps(READS,indent=2)+'\n')
print('Shared-start flags',len(records),all(all(r['identity'].values()) for r in records))
for r in records:print(r['requirement'],'last',r['last_version'],r['status'],'proto',len(r['protocol']),'review',len(r['reviews']),'technical',sorted({f['category'] for f in r['findings']}))
