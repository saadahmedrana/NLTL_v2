"""Parsed conservative SPARQL analysis plus the locked engine's SHACL legality check.
Warnings are not proof. No query binding or regulatory solution is invented here.
"""
from rdflib import Variable,URIRef,Literal,RDF,RDFS,OWL,Graph
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parser import parseQuery
from rdflib.plugins.sparql.parserutils import CompValue
from pyparsing import ParseResults
from pyshacl.helper.sparql_query_helper import SPARQLQueryHelper
from .core import finding,digest

def children(x):
 if isinstance(x,CompValue):return [(k,v) for k,v in x.items() if k!='_vars']
 if isinstance(x,(tuple,list,ParseResults)):return list(enumerate(x))
 return []
def variables(x):
 if isinstance(x,Variable):return {str(x)}
 return set().union(*(variables(v) for _,v in children(x))) if children(x) else set()
def walk(x,path='query'):
 if isinstance(x,CompValue):yield path,x
 for k,v in children(x):yield from walk(v,path+'/'+str(k))
def parsed_bindings(graph):
 """Only plain triple bindings are guaranteed inside supported EXISTS graph groups."""
 return set().union(*(variables(node.get('triples',[])) for _,node in walk(graph) if node.name=='TriplesBlock'))
def reads(expr):
 if isinstance(expr,Variable):return {str(expr)}
 if isinstance(expr,CompValue) and expr.name in ['Builtin_BOUND','Builtin_COALESCE']:return set()
 if isinstance(expr,CompValue) and expr.name in ['Builtin_EXISTS','Builtin_NOTEXISTS']:
  graph=expr.get('graph');return variables(graph)-parsed_bindings(graph)
 return set().union(*(reads(v) for _,v in children(expr))) if children(expr) else set()
def bound(node):
 if not isinstance(node,CompValue):return set()
 name=node.name
 if name=='BGP':return variables(node.get('triples',[]))
 if name=='Join':return bound(node.get('p1'))|bound(node.get('p2'))
 if name=='Union':return bound(node.get('p1'))&bound(node.get('p2'))
 if name=='LeftJoin':return bound(node.get('p1'))
 if name in ['Project','SelectQuery']:return {str(v) for v in node.get('PV',[])} & bound(node.get('p'))
 if name=='Extend':
  b=bound(node.get('p'));return b|({str(node['var'])} if reads(node.get('expr'))<=b|{'this'} else set())
 if name=='AggregateJoin':return bound(node.get('p'))|{str(a['res']) for a in node.get('A',[]) if 'res' in a}
 if 'p' in node:return bound(node['p'])
 return set()

def analyze(c,query,*,scope='SHACL-SPARQL',slot='query',value_prebound=False,extravars=(),init_ns=None,engine_context_resolved=False):
 out=[];query_hash=digest(query);report=dict(query_sha256=query_hash,slot=slot,nested_selects=[],binding_warnings=[],limits=['Conservative RDFLib algebra analysis; OPTIONAL/EXISTS/aggregates/correlation are not fully proven.','Engine legality check mirrors pySHACL 0.31.0; its regex coverage limits are retained alongside parsed nested-SELECT inspection.'])
 def emit(check_id,message,expected,suggestion,diagnostic,*,warning=False,path='query',excerpt=None):
  out.append(finding(c,'SPARQL_STATIC_WARNING' if warning else 'SPARQL_ERROR',message,query if excerpt is None else excerpt,expected=expected,evidence='Parsed RDFLib SPARQL structure and locked pySHACL 0.31.0 SHACL pre-binding contract',suggestion=suggestion,location='sh:select '+slot+' '+path,diagnostic=diagnostic,contract_id=scope,obligation_id='sparql-execution',check_id=check_id+':'+slot,query_sha256=query_hash,assessment='STATIC_WARNING' if warning else 'CONFIRMED_CANDIDATE_QUERY_ERROR',confirmed=not warning,blocking=not warning))
 try:tree=parseQuery(query)
 except Exception as e:
  emit('parse','Embedded query does not parse','Executable SPARQL','Correct the exact parser diagnostic only.',type(e).__name__+': '+str(e));return out,report
 try:algebra=prepareQuery(query,initNs=init_ns or {}).algebra
 except Exception as e:
  # Only the supported locked-engine path has complete namespace provenance.
  # Standalone/custom contexts retain uncertainty; never classify arbitrary
  # translator/runtime exceptions as model defects based on text alone.
  import re
  if engine_context_resolved and re.fullmatch(r'Unknown namespace prefix : [^\s]*',str(e)):
   report['query_context_error']=type(e).__name__+': '+str(e)
   emit('missing_execution_prefix','Query prefix is undeclared in the resolved SHACL execution context','Explicit query PREFIX or applicable sh:prefixes/sh:declare for the existing evidenced namespace','Declare the already evidenced namespace in the query or applicable SHACL prefix declarations; Turtle @prefix alone does not declare a SPARQL-string prefix. Preserve IRIs, paths and regulatory logic.',report['query_context_error'])
   return out,report
  # SHACL may supply prefix context absent from the standalone query string.
  # Translation failure after successful parsing is not automatically bad code.
  report['unresolved_static_context']=type(e).__name__+': '+str(e)
  emit('translation_context','Standalone algebra translation needs unresolved query context','Resolve explicit SHACL prefix/environment evidence before judging the query','Check the supplied SHACL prefix declarations or unsupported translation context. Do not invent a namespace or binding.',report['unresolved_static_context'],warning=True)
  return out,report
 projected={str(v) for v in algebra.get('PV',[])}
 if algebra.name=='SelectQuery' and 'this' not in projected:emit('outer_projection','SHACL SELECT must project ?this','SELECT $this ...','Project the existing pre-bound focus variable; $this and ?this are equivalent.','Outer projected variables: '+str(sorted(projected)))
 # Use the actual locked engine implementation to preserve its diagnostic verbatim.
 engine_error=None
 try:SPARQLQueryHelper.__new__(SPARQLQueryHelper).check_invalid_sparql(query,valuenode=object() if value_prebound else None,extravars=set(extravars))
 except Exception as e:engine_error=str(e)
 nested=[(path,node) for path,node in walk(tree) if node.name=='SubSelect']
 for subquery_index,(path,node) in enumerate(nested):
  projection=node.get('projection',[]);names={str(x['var'] if 'var' in x else x['evar']) for x in projection if 'var' in x or 'evar' in x}
  missing=({'this'}|set(extravars))-names
  if value_prebound:missing|={'value'}-names
  report['nested_selects'].append(dict(ast_path=path,projected=sorted(names),missing_prebound=sorted(missing),explicit_projection=bool(projection)))
  if missing:
   emit('nested_prebound_projection:subquery['+str(subquery_index)+']','Nested SELECT omits potentially pre-bound variable(s): '+','.join(sorted(missing)),'Explicitly project '+', '.join('?'+v for v in sorted(missing)), 'Keep the established focus binding in scope and explicitly project it from this nested SELECT ($this and ?this are the same variable). Do not invent an alias binding or change the regulatory arithmetic. SELECT * is not a supported substitute.',engine_error or 'Parsed nested SELECT does not explicitly project potentially pre-bound variables: '+','.join(sorted(missing)),path=path)
 if engine_error and not any(f.check_id.startswith('nested_prebound_projection:') for f in out):
  emit('engine_legality','Locked SHACL engine rejects query structure','SHACL-SPARQL executable structure','Correct the exact engine legality diagnostic without adding unsupported operands or changing source logic.',engine_error)
 # RDFLib algebra translation can consume FILTER nodes inside EXISTS graphs.
 # Inspect the separate, unmodified parse tree for branch-local reads as well.
 for path,node in walk(tree):
  if node.name!='GroupOrUnionGraphPattern' or len(node.get('graph',[]))<2:continue
  for bi,branch in enumerate(node['graph']):
   local={'this'}
   for part in branch.get('part',[]):
    if part.name=='TriplesBlock':local|=variables(part.get('triples',[]))
    elif part.name=='Bind' and reads(part.get('expr'))<=local:local.add(str(part['var']))
   for fi,part in enumerate(branch.get('part',[])):
    if part.name!='Filter':continue
    needed=reads(part.get('expr'));missing=needed-local
    if not missing:continue
    ast=path+'/graph/'+str(bi)+'/part/'+str(fi)
    record=dict(ast_path=ast,node='UNION branch filter',required=sorted(needed),guaranteed_local_bindings=sorted(local),not_guaranteed=sorted(missing),certainty='STATIC_WARNING; correlation/runtime semantics not proven')
    report['binding_warnings'].append(record)
    emit('union_scope:branch['+str(bi)+']:'+','.join(sorted(missing)),'Operand binding is not guaranteed in this UNION branch: '+','.join(sorted(missing)),'Operands bound in the scope that evaluates the branch filter','Inspect the source-backed operand paths and this branch scope. Keep the filter where established operands are bound, or bind the evidenced operands within the branch. Do not introduce a guessed alias or substitute values.',__import__('json').dumps(record),warning=True,path=ast)
 for binding_index,(path,node) in enumerate(walk(algebra)):
  if node.name not in ['Filter','Extend']:continue
  available=bound(node.get('p'))|{'this'};needed=reads(node.get('expr'))
  # BOUND intentionally interrogates absent values.
  needed-=set().union(*(variables(x.get('arg')) for _,x in walk(node.get('expr')) if x.name=='Builtin_BOUND'))
  missing=needed-available
  if not missing:continue
  record=dict(ast_path=path,node=node.name,required=sorted(needed),guaranteed_local_bindings=sorted(available),not_guaranteed=sorted(missing))
  report['binding_warnings'].append(record)
  simple=not any(x.name in ['Union','ToMultiSet','LeftJoin','AggregateJoin','Builtin_EXISTS','Builtin_NOTEXISTS'] for _,x in walk(algebra))
  emit('unbound_'+node.name.lower()+':instance['+str(binding_index)+']',('Unbound '+('BIND' if node.name=='Extend' else 'FILTER')+' operand: ' if simple else 'Operand binding is not guaranteed in this branch: ')+','.join(sorted(missing)),'Bind every comparison operand in the scope that evaluates it','Inspect the parsed branch/local bindings. Bind source-backed operands inside the applicable branch or keep the filter in their established scope; do not substitute invented bindings. Validate on approved synthetic witnesses.',__import__('json').dumps(record),warning=True,path=path)
 return out,report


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
 helper=SPARQLQueryHelper(shape,query_node,query)
 from rdflib.namespace import SH
 prefix_roots=set(copy.objects(query_node,SH.prefixes))
 if prefix_roots:
  onts=set(copy.subjects(RDF.type,OWL.Ontology));ng=set(copy.objects(copy.identifier,SH.declare));global_declarations=set(ng)
  for ont in onts:global_declarations.update(copy.objects(ont,SH.declare))
  applicable=set()
  for root in prefix_roots:
   local=set(copy.objects(root,SH.declare))
   applicable.update(local|ng if local and root in onts else local|global_declarations)
  declared={}
  for dec in applicable:
   for prefix in copy.objects(dec,SH.prefix):
    for ns in copy.objects(dec,SH.namespace):declared.setdefault(str(prefix),set()).add(str(ns))
  if any(len(values)>1 for values in declared.values()):raise NotImplementedError('Ambiguous applicable SHACL prefix declarations: '+repr(declared))
 helper.collect_prefixes()
 _,text=helper.pre_bind_variables(URIRef('urn:nltlv2:static-focus'))
 text=helper.apply_prefixes(text)
 namespaces=dict(Graph().namespaces())
 for prefix,namespace in ontology.namespaces():
  if prefix not in namespaces:namespaces[prefix]=namespace
 return text,namespaces


def query_role_checks(c,query,schema,*,init_ns=None,slot='query',allowed=None):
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
 unit=URIRef(schema.quantity_profile['unit_predicate']);all_triples=[]
 for path,node in walk(algebra):
  if node.name not in {'BGP','TriplesBlock'}:continue
  triples=node.get('triples',[])
  if node.name=='TriplesBlock':
   triples=[tuple(row[i:i+3]) for row in triples for i in range(0,len(row),3)]
  all_triples.extend(triples)
  for i,(subject,predicate,obj) in enumerate(triples):
   loc=path+'/triple/'+str(i);predicates(predicate,loc+'/predicate')
   if predicate==RDF.type:role(obj,'class',loc+'/class')
   if predicate==unit:role(obj,'unit',loc+'/unit')
   if isinstance(predicate,SequencePath):
    tail=predicate.args[-1]
    if tail==unit:role(obj,'unit',loc+'/path-unit')
    if tail==RDF.type:role(obj,'class',loc+'/path-class')
   if isinstance(predicate,InvPath):
    if predicate.arg==unit:role(subject,'unit',loc+'/inverse-unit')
    if predicate.arg==RDF.type:role(subject,'class',loc+'/inverse-class')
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
 # Retain the prior explicit-owner/path safeguard using resolved BGP terms.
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
   if node.name=='Extend' and node.get('var') in roles and isinstance(node.get('expr'),(URIRef,Literal)):
    role(node['expr'],roles[node['var']],path+'/binding')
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
 return list({f.key:f for f in out}.values())
