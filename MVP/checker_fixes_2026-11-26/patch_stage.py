from pathlib import Path
root=Path(__file__).resolve().parent/'staging/src/nltlv2'
p=root/'sparql_analysis.py'
s=p.read_text().replace('from rdflib import Variable','from rdflib import Variable,URIRef,Literal,RDF,RDFS,OWL,Graph')
s=s.replace("value_prebound=False,extravars=()):", "value_prebound=False,extravars=(),init_ns=None):")
s=s.replace('algebra=prepareQuery(query).algebra','algebra=prepareQuery(query,initNs=init_ns or {}).algebra')
s += '''

def engine_query_context(graph, owner, query_node, query, ontology):
 """Use the locked engine helper, including sh:prefixes, $PATH and prebinding.
 Namespace fallback matches its empty-data runtime probe: RDFLib defaults, then
 only missing ontology bindings. Turtle shape prefixes are not query prefixes.
 No candidate code or schema graph is mutated.
 """
 from pyshacl.shapes_graph import ShapesGraph
 from pyshacl.shape import Shape
 copy=Graph()
 for triple in graph:copy.add(triple)
 for prefix,namespace in graph.namespaces():copy.bind(prefix,namespace)
 sg=ShapesGraph(copy);path=copy.value(owner,__import__('rdflib').namespace.SH.path)
 shape=Shape(sg,owner,p=path is not None,path=path)
 helper=SPARQLQueryHelper(shape,query_node,query);helper.collect_prefixes()
 _,text=helper.pre_bind_variables(URIRef('urn:nltlv2:static-focus'))
 text=helper.apply_prefixes(text)
 namespaces=dict(Graph().namespaces())
 for prefix,namespace in ontology.namespaces():
  if prefix not in namespaces:namespaces[prefix]=namespace
 return text,namespaces


def query_role_checks(c,query,schema,*,init_ns=None,slot='query'):
 """Resolve RDF roles from parsed algebra, never from matching local names.
 Supported paths are inspected recursively. Dynamic predicates/negated paths
 and role-bearing variable constants outside one BGP remain unresolved.
 """
 import json
 from rdflib.paths import SequencePath,AlternativePath,InvPath,MulPath
 out=[]
 def emit(category,message,value,role,path,*,unresolved=False,expected='Declared '+ 'RDF role'):
  out.append(finding(c,category,message,str(value),expected=expected,
   evidence=json.dumps(dict(role=role,term=schema.terms.get(str(value)),namespace_environment={str(k):str(v) for k,v in (init_ns or {}).items()})),
   suggestion='Resolve this exact RDF role against supplied declarations. Preserve obligations and numeric values; do not infer an alias, conversion or mapping.',
   location='SPARQL '+slot+' '+path,confirmed=not unresolved,blocking=True,
   contract_id='query-representation',obligation_id=role+':'+str(value),check_id=slot+':'+path,
   query_sha256=digest(query),assessment='UNSUPPORTED_QUERY_ROLE' if unresolved else 'CONFIRMED_REPRESENTATION_ERROR'))
 try:algebra=prepareQuery(query,initNs=init_ns or {}).algebra
 except Exception:return out # analyze() retains the original translation diagnostic.
 def role(value,kind,path):
  if isinstance(value,Variable):return
  if not isinstance(value,URIRef):
   emit('TERM_KIND_ERROR','SPARQL '+kind+' role requires an IRI',value,kind,path);return
  iri=str(value);term=schema.terms.get(iri,{})
  builtin_properties={RDF.type,RDF.first,RDF.rest,RDF.value,RDFS.label,RDFS.comment,RDFS.subClassOf,RDFS.subPropertyOf,RDFS.domain,RDFS.range}
  if kind=='predicate':valid=term.get('kind') in {'ObjectProperty','DatatypeProperty','QuantityProperty','Property'} or value in builtin_properties or (value,RDF.type,RDF.Property) in schema.graph
  elif kind=='class':valid=term.get('kind')=='Class' or value==URIRef(schema.quantity_profile['quantity_class']) or (value,RDF.type,OWL.Class) in schema.graph or (value,RDF.type,RDFS.Class) in schema.graph
  else:valid=iri in schema.units
  if valid:return
  known=iri in schema.canonical
  emit('TERM_KIND_ERROR' if known else 'CANONICAL_IDENTIFIER_ERROR',
   'SPARQL identifier has wrong '+kind+' role' if known else 'SPARQL '+kind+' identifier absent from supplied declarations',value,kind,path)
 def predicates(value,path):
  if isinstance(value,URIRef):role(value,'predicate',path);return
  if isinstance(value,Variable):
   emit('UNRESOLVED_CONTEXT','Dynamic SPARQL predicate role cannot be certified',value,'predicate',path,unresolved=True);return
  if isinstance(value,(SequencePath,AlternativePath)):
   for index,arg in enumerate(value.args):predicates(arg,path+'/'+str(index))
  elif isinstance(value,InvPath):predicates(value.arg,path+'/inverse')
  elif isinstance(value,MulPath):predicates(value.path,path+'/repeat')
  else:emit('UNRESOLVED_CONTEXT','Unsupported SPARQL property path role',value,'predicate',path,unresolved=True)
 unit=URIRef(schema.quantity_profile['unit_predicate'])
 for path,node in walk(algebra):
  if node.name not in {'BGP','TriplesBlock'}:continue
  triples=node.get('triples',[])
  if node.name=='TriplesBlock':
   triples=[tuple(row[i:i+3]) for row in triples for i in range(0,len(row),3)]
  for i,(subject,predicate,obj) in enumerate(triples):
   loc=path+'/triple/'+str(i);predicates(predicate,loc+'/predicate')
   if predicate==RDF.type:role(obj,'class',loc+'/class')
   if predicate==unit:role(obj,'unit',loc+'/unit')
   term=schema.terms.get(str(predicate),{})
   if term.get('kind') in {'QuantityProperty','ObjectProperty'} and isinstance(obj,Literal):
    emit('TERM_KIND_ERROR','Object-valued SPARQL predicate compared with a literal',obj,'object',loc)
   if term.get('kind')=='DatatypeProperty' and isinstance(obj,URIRef):
    emit('TERM_KIND_ERROR','Literal-valued SPARQL predicate compared with an IRI',obj,'object',loc)
   # Unit compatibility is established only for explicit quantity->unit joins
   # in this BGP. Never mix similarly named variables from nested/UNION scopes.
   if term.get('unitIri'):
    for qs,qp,qo in triples:
     if qs==obj and qp==unit and isinstance(qo,URIRef) and str(qo)!=term['unitIri']:
      emit('UNIT_CONSISTENCY_ERROR','SPARQL quantity unit conflicts with declared numeric scale',qo,'unit',loc,expected=term['unitIri']+'; numeric reconciliation required, never rename the unit')
  # Query-local unit/class variables are valid reads. Do not propagate them to
  # another query scope or infer a constant's role from its local name.
 return list({f.key:f for f in out}.values())
'''
p.write_text(s)
p=root/'checks.py';s=p.read_text();s=s.replace("value_prebound=False,extravars=()):", "value_prebound=False,extravars=(),init_ns=None):")
s=s.replace('value_prebound=value_prebound,extravars=extravars)[0]','value_prebound=value_prebound,extravars=extravars,init_ns=init_ns)[0]')
start=s.index('  text=str(q);out+=sparql_checks')
end=s.index(' if any(g.objects(None,SH.js))',start)
s=s[:start]+'''  text=str(q);slot="query["+str(qi)+"]"
  owners=list(g.subjects(SH.sparql,query_node))
  from .sparql_analysis import engine_query_context,query_role_checks
  if not custom and predicate==SH.select and len(owners)==1:
   try:
    prepared,namespaces=engine_query_context(g,owners[0],query_node,text,schema.graph)
   except Exception as e:
    # The same locked helper supplies the same legality diagnostic at runtime.
    unresolved=isinstance(e,NotImplementedError)
    out.append(finding(c,'UNRESOLVED_CONTEXT' if unresolved else 'SPARQL_ERROR','SHACL query context could not be established',text,
     expected='Executable supported SHACL query environment',evidence='pySHACL SPARQLQueryHelper with actual owner/path/prefix declarations',
     suggestion='Resolve the exact engine context diagnostic; do not guess prefixes, bindings or paths.',location='SPARQL '+slot,
     diagnostic=type(e).__name__+': '+str(e),confirmed=not unresolved,assessment='UNSUPPORTED_QUERY_CONTEXT' if unresolved else 'CONFIRMED_CANDIDATE_QUERY_ERROR'))
    continue
   out+=sparql_checks(c,prepared,scope="SHACL-SPARQL:"+rid,slot=slot,init_ns=namespaces)
   out+=query_role_checks(c,prepared,schema,init_ns=namespaces,slot=slot)
  else:
   out+=sparql_checks(c,text,scope="SHACL-SPARQL:"+rid,slot=slot,value_prebound=custom,extravars=parameters)
   out.append(finding(c,'UNRESOLVED_CONTEXT','Custom/ambiguous query execution context is outside resolved role checking',text,
    expected='Explicit validator kind, parameter and prebinding environment',evidence='Actual query graph attachment; no guessed execution environment',
    suggestion='Resolve this execution form before technical certification.',location='SPARQL '+slot,confirmed=False,assessment='UNSUPPORTED_QUERY_CONTEXT'))
''' +s[end:]
s+='''

def reconcile_technical_claims(c,findings,deterministic,execution):
 """Technical model claims need specific deterministic corroboration.
 Keep raw claims intact in diagnostics. Absence of an error is not correctness
 proof; unsupported claims become blocking uncertainty, never repair authority.
 Regulatory/representation interpretation is left to the existing source review.
 """
 import dataclasses
 result=[];ledger=[]
 technical_words=re.compile(r"parse|prefix|syntax|sh:targetClass|nested\\s+sh:property|SHACL\\s+(?:does not allow|forbids)|(?:will|would)\\s+not\\s+be\\s+validated|no\\s+target",re.I)
 for claim in findings:
  if claim.category!='TECHNICAL_REPRESENTATION_ERROR' or not technical_words.search(claim.message):
   result.append(claim);continue
  # A broad code excerpt is not a specific diagnosis. Model evidence references
  # do not authorize structural corrections or contradict executable nesting.
  matches=[f for f in deterministic if f.confirmed and f.blocking and f.category in {'PARSE_ERROR','SHACL_STRUCTURE_ERROR','SPARQL_ERROR','ACTIVATION_ERROR'} and claim.excerpt and claim.excerpt!=c.code and f.excerpt and (claim.excerpt==f.excerpt)]
  disposition='CORROBORATED_MODEL_CLAIM' if matches else 'UNSUPPORTED_OR_CONTRADICTED_TECHNICAL_CLAIM'
  support=dict(raw_claim=claim.asdict(),deterministic_keys=[f.key for f in matches],execution=execution,disposition=disposition,does_not_certify_regulatory_correctness=True)
  ledger.append(support)
  if matches:result.append(dataclasses.replace(claim,confirmed=False,assessment=disposition))
  else:result.append(dataclasses.replace(claim,category='UNRESOLVED_CONTEXT',message='Technical reviewer claim lacks applicable deterministic support: '+claim.message,
   expected='Resolve the preserved technical claim against engine-context diagnostics; no code revision authorized by this claim',
   suggestion='Preserve current code and resolve this uncertainty. Valid nested shapes may be reached without independent global targets. Execution success does not prove regulatory correctness.',
   evidence=json.dumps(support),confirmed=False,assessment=disposition,blocking=True))
 return result,ledger
'''
p.write_text(s)
p=root/'runner.py';s=p.read_text();needle="    if self.contract_version==4:\n     self.context_questions=remember_question_review"
s=s.replace(needle,"    from .checks import reconcile_technical_claims\n    fs,technical_claims=reconcile_technical_claims(c,fs,warnings,execution)\n    write(self.output/f'reviewer_technical_reconciliation_{self.sequence:03d}.json',technical_claims)\n"+needle)
# Stop on technical uncertainty; do not convert it into a code repair, even if
# model's otherwise valid decision says REJECT. Preserve raw validated review.
needle="   last_valid=obj;last_semantic=list(semantic)\n"
s=s.replace(needle,needle+"   if any(f.assessment=='UNSUPPORTED_OR_CONTRADICTED_TECHNICAL_CLAIM' for f in semantic):\n    self.transition(c,'UNRESOLVED_CONTEXT',reason='Technical model claim lacks deterministic support; code unchanged')\n    return context,base+semantic,obj,None,[],'UNRESOLVED_CONTEXT'\n")
p.write_text(s)
