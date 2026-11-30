from pathlib import Path
p=Path(__file__).resolve().parent/'staging/src/nltlv2/sparql_analysis.py';s=p.read_text()
s=s.replace('helper=SPARQLQueryHelper(shape,query_node,query);helper.collect_prefixes()', '''helper=SPARQLQueryHelper(shape,query_node,query)
 from rdflib.namespace import SH
 prefix_roots=set(copy.objects(query_node,SH.prefixes))
 if prefix_roots:
  roots=prefix_roots|set(copy.subjects(RDF.type,OWL.Ontology))|{copy.identifier}
  declared={}
  for root in roots:
   for dec in copy.objects(root,SH.declare):
    for prefix in copy.objects(dec,SH.prefix):
     for ns in copy.objects(dec,SH.namespace):declared.setdefault(str(prefix),set()).add(str(ns))
  if any(len(values)>1 for values in declared.values()):raise NotImplementedError('Ambiguous applicable SHACL prefix declarations: '+repr(declared))
 helper.collect_prefixes()''')
s=s.replace("init_ns=None,slot='query'):", "init_ns=None,slot='query',allowed=None):")
s=s.replace("unit=URIRef(schema.quantity_profile['unit_predicate'])", "unit=URIRef(schema.quantity_profile['unit_predicate']);all_triples=[]")
s=s.replace("  for i,(subject,predicate,obj) in enumerate(triples):", "  all_triples.extend(triples)\n  for i,(subject,predicate,obj) in enumerate(triples):")
s=s.replace("   if predicate==unit:role(obj,'unit',loc+'/unit')", """   if predicate==unit:role(obj,'unit',loc+'/unit')
   if isinstance(predicate,SequencePath):
    tail=predicate.args[-1]
    if tail==unit:role(obj,'unit',loc+'/path-unit')
    if tail==RDF.type:role(obj,'class',loc+'/path-class')
   if isinstance(predicate,InvPath):
    if predicate.arg==unit:role(subject,'unit',loc+'/inverse-unit')
    if predicate.arg==RDF.type:role(subject,'class',loc+'/inverse-class')""")
needle=" return list({f.key:f for f in out}.values())\n"
append=''' # Retain the prior explicit-owner/path safeguard using resolved BGP terms.
 # Branches, subqueries and OPTIONAL do not establish a single definite route.
 complex_query=any(node.name in {'Union','ToMultiSet','LeftJoin','Builtin_EXISTS','Builtin_NOTEXISTS'} for _,node in walk(algebra))
 if not complex_query:
  routes={Variable('this'):()}
  for _ in range(len(all_triples)+1):
   changed=False
   for subject,predicate,obj in all_triples:
    if subject not in routes or not isinstance(predicate,URIRef):continue
    route=routes[subject]+(str(predicate),)
    if allowed and str(predicate) in allowed and allowed[str(predicate)] and route not in allowed[str(predicate)]:
     emit('PATH_CONTRACT_ERROR','SPARQL path conflicts with explicit owner contract',predicate,'path','resolved-path',expected=json.dumps(allowed[str(predicate)]))
    if isinstance(obj,Variable) and obj not in routes:routes[obj]=route;changed=True
   if not changed:break
  roles={obj:('unit' if predicate==unit else 'class') for _,predicate,obj in all_triples if predicate in {unit,RDF.type} and isinstance(obj,Variable)}
  for path,node in walk(algebra):
   if node.name=='RelationalExpression':
    lhs=node.get('expr');rhs=node.get('other');values=rhs if isinstance(rhs,list) else [rhs]
    if isinstance(lhs,Variable) and lhs in roles:
     for value in values:
      if isinstance(value,(URIRef,Literal)):role(value,roles[lhs],path+'/comparison')
    if isinstance(rhs,Variable) and rhs in roles and isinstance(lhs,(URIRef,Literal)):role(lhs,roles[rhs],path+'/comparison')
 # Binding a predicate via VALUES/BIND or comparing role variables in complex
 # scopes is valid SPARQL, but needs explicit resolution instead of certification.
 elif any(isinstance(obj,Variable) and predicate in {unit,RDF.type} for _,predicate,obj in all_triples) and any(node.name in {'RelationalExpression','values','Extend'} for _,node in walk(algebra)):
  emit('UNRESOLVED_CONTEXT','Role-bearing variables in complex query scopes require reconciliation','query-local variables','role','complex-scope',unresolved=True)
'''
s=s.replace(needle,append+needle)
p.write_text(s)
p=p.with_name('checks.py');s=p.read_text().replace('init_ns=namespaces,slot=slot)','init_ns=namespaces,slot=slot,allowed=allowed)');p.write_text(s)
