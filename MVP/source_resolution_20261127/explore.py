from pathlib import Path
import sys,json,collections
W=Path(__file__).resolve().parent;R=W.parent.parent/'NLTLv2.0';sys.path.insert(0,str(R/'src'))
from nltlv2.core import GenerationProject
from nltlv2.schema import Schema,N
from rdflib import RDFS,URIRef,RDF,OWL
s=Schema(GenerationProject(R));inv=json.loads((W.parent/'expanded_n8_preparation_20261127/FINAL_READINESS.json').read_text());olds=s.bindings;globalowners=collections.defaultdict(set);refs=collections.defaultdict(list)
for rid,b in olds.items():
 for p,o in b.get('owners',{}).items():globalowners[p].add(o);refs[p].append(rid)
new={};summary=[]
for row in inv['readiness']:
 if not row['old_full_benchmark'] or row['requirement_id'] in inv['included']:continue
 rid=row['requirement_id'];b=olds[rid];props=[p for p in b['terms'] if 'Property' in s.terms.get(str(N[p]),{}).get('kind','')];suggestions=[]
 for p in props:
  if p in b['owners']:continue
  domains=sorted(str(x).removeprefix(str(N)) for x in s.graph.objects(N[p],RDFS.domain));existing=sorted(globalowners[p]);suggestions.append(dict(property=p,domains=domains,existing_explicit_owners=existing,existing_requirement_refs=refs[p],label=s.terms.get(str(N[p]),{}).get('label','')))
 new[rid]=dict(record=s.requirements[rid],existing=b,missing=suggestions,primary_blocker=row['blockers'][0],all_blockers=row['blockers'])
 summary.append(dict(requirement_id=rid,clause=s.requirements[rid]['clause'],text=s.requirements[rid]['text'],properties=suggestions,existing_root=row.get('root'),existing_owners=b['owners']))
(W/'MAPPING_CANDIDATES.json').write_text(json.dumps(new,indent=2)+'\n');(W/'SOURCE_REVIEW_QUEUE.json').write_text(json.dumps(summary,indent=2)+'\n')
print('excluded reviewed',len(new));print('missing properties',sum(len(r['missing']) for r in new.values()));print('all missing have unique existing owner',sum(bool(r['missing']) and all(len(p['existing_explicit_owners'])==1 for p in r['missing']) for r in new.values()));print('all missing have single domain',sum(bool(r['missing']) and all(len(p['domains'])==1 for p in r['missing']) for r in new.values()))
for row in summary[:35]:
 print(row['requirement_id'],row['clause'],row['text'][:220],[(p['property'],p['existing_explicit_owners'] or p['domains']) for p in row['properties']])
