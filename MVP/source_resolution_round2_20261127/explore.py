from pathlib import Path
import json,sys,collections
W=Path(__file__).resolve().parent;P=W.parent/'source_resolution_20261127';R=W/'project';sys.path.insert(0,str(R/'src'))
from nltlv2.core import GenerationProject
from nltlv2.schema import Schema,N
from rdflib import RDF,RDFS,OWL
s=Schema(GenerationProject(R));a=json.loads((P/'FINAL_READINESS.json').read_text());left=[r['requirement_id'] for r in a['readiness'] if r['old_full_benchmark'] and not r.get('included')];lines=[];owners=collections.defaultdict(set)
for rid,b in s.bindings.items():
 for p,o in b['owners'].items():owners[p].add(o)
for rid in left:
 raw=s.requirements[rid];b=s.bindings[rid];lines+=['\n'+rid+' | '+raw['clause']+' | '+raw['text'], 'BINDING '+json.dumps(b)]
 unbound=[p for p in b['terms'] if 'Property' in s.terms.get(str(N[p]),{}).get('kind','') and p not in b['owners']]
 for p in unbound:lines+=['UNBOUND '+p+' | elsewhere='+','.join(sorted(owners[p]))+' | range='+','.join(str(x).removeprefix(str(N)) for x in s.graph.objects(N[p],RDFS.range))]
(W/'REMAINING_SOURCE_BINDINGS.txt').write_text('\n'.join(lines)+'\n')
# Existing relationship vocabulary is a candidate catalogue, not inferred law.
edges=[]
for p in s.graph.subjects(RDF.type,OWL.ObjectProperty):
 for d in s.graph.objects(p,RDFS.domain):
  for r in s.graph.objects(p,RDFS.range):
   if str(d).startswith(str(N)) and str(r).startswith(str(N)):edges.append(dict(via=str(p).removeprefix(str(N)),fromOwner=str(d).removeprefix(str(N)),toOwner=str(r).removeprefix(str(N))))
(W/'EXISTING_RELATIONSHIP_CATALOG.json').write_text(json.dumps(edges,indent=2)+'\n');print('Remaining source/binding report:',len(left),'requirements;',len(edges),'existing RDF relationships.')
