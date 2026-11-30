from pathlib import Path
import json,sys,collections
W=Path(__file__).resolve().parent;M=W.parent;sys.path[:0]=[str(W/'project/src'),str(W/'project/evaluation')]
from nltlv2.schema import Schema,N
from nltlv2.core import GenerationProject,offline_network_guard
from nltlv2.evidence import literal_identity
from expanded_development import representation_graph
from rdflib import Graph,RDF,URIRef,BNode
load=lambda p:json.loads(p.read_text());a=load(W/'FINAL_READINESS.json');auth=load(M/'evaluation_audit/authoritative_run.json');paths={r['case_id']:Path(auth['current_fixture_revision'])/r['rdf_path'] for r in load(Path(auth['run_dir'])/'retained_rows.json') if r['condition']=='NO_SEMANTIC'};out=[]
with offline_network_guard():
 s=Schema(GenerationProject(W/'project'))
 for r in a['readiness']:
  if 'INPUT_POPULATION_UNRESOLVED' not in r['blockers']:continue
  records=[]
  for err in r['input_errors']:
   f=paths[err['case_id']]
   with literal_identity():g=Graph().parse(f)
   rep=representation_graph(g,s.graph);nodes=set(rep.subjects(RDF.type,N[r['root']]))
   records.append(dict(case_id=err['case_id'],source_fixture=str(f),selected_root=r['root'],class_members=len(nodes),iri_members=sum(isinstance(n,URIRef) for n in nodes),blank_members=sum(isinstance(n,BNode) for n in nodes),asserted_subject_classes=sorted({str(o) for o in g.objects(None,RDF.type) if str(o).startswith(str(N))})))
  out.append(dict(requirement_id=r['requirement_id'],root=r['root'],cases=records))
(W/'UNRESOLVED_POPULATION_AUDIT.json').write_text(json.dumps(dict(requirements=out,expected_labels_or_model_outputs_read=False,model_calls=0),indent=2)+'\n');print(json.dumps([dict(requirement_id=r['requirement_id'],root=r['root'],cases=len(r['cases']),nonempty_cases=sum(c['class_members']>0 for c in r['cases']),blank_member_cases=sum(c['blank_members']>0 for c in r['cases'])) for r in out],indent=2))
