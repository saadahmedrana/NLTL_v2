"""Generic controls only; no regulatory answers or evaluation fixtures."""
import json,unittest,dataclasses
from unittest.mock import patch
from rdflib import Graph,URIRef
from nltlv2.core import Candidate,finding
from nltlv2.checks import check,runtime_probe,reconcile_technical_claims
from nltlv2.schema import N,Q,U
import test_general_pipeline as gp

class QueryCheckerControls(unittest.TestCase):
 def setUp(self):
  self.base=gp.GeneralPipelineTests();self.base.setUp();self.s=self.base.s
 def tearDown(self):self.base.tearDown()
 def code(self,query,extra='',attachment='sh:sparql',owner=''):
  return gp.PREFIX+'@prefix q:<'+str(Q)+'>. <urn:shape> a sh:NodeShape; sh:targetClass n:ship; '+owner+' '+attachment+' [ sh:select """'+query+'"""; '+extra+' ].'
 def findings(self,q,**kw):
  code=self.code(q,**kw);return check(Candidate(1,code,code),self.s,'NOVEL-RULE')
 def roles(self,q,**kw):return [f for f in self.findings(q,**kw) if f.contract_id=='query-representation']
 def test_equivalent_prefixes(self):
  for prefix in ['first','renamed']:
   self.assertFalse(self.roles('PREFIX '+prefix+': <'+str(N)+'> SELECT $this WHERE {$this '+prefix+':bridgeWingsEnclosed false}'))
 def test_foreign_namespace_same_local_name_not_guessed(self):
  fs=self.roles('PREFIX deceptive:<urn:foreign:> SELECT $this WHERE {$this deceptive:bridgeWingsEnclosed false}')
  self.assertEqual(fs[0].category,'CANONICAL_IDENTIFIER_ERROR');self.assertNotIn(str(N.bridgeWingsEnclosed),fs[0].expected)
 def test_foreign_numeric_and_unit_predicates(self):
  fs=self.roles('PREFIX q:<http://www.qudt.org/vocab/unit#> SELECT $this WHERE {$this <'+str(N.probeLength)+'> ?q . ?q q:numericValue ?v; q:unit <'+str(U.M)+'>}')
  self.assertEqual(sum(f.category=='CANONICAL_IDENTIFIER_ERROR' for f in fs),2)
 def test_class_as_predicate(self):self.assertTrue(any(f.category=='TERM_KIND_ERROR' for f in self.roles('SELECT $this WHERE {$this <'+str(N.ship)+'> ?v}')))
 def test_predicate_as_class(self):self.assertTrue(any(f.category=='TERM_KIND_ERROR' for f in self.roles('SELECT $this WHERE {$this a <'+str(N.probeLength)+'>}')))
 def test_property_as_unit(self):self.assertTrue(any(f.category=='TERM_KIND_ERROR' for f in self.roles('SELECT $this WHERE {?q <'+str(Q.unit)+'> <'+str(N.probeLength)+'>}')))
 def test_object_predicate_literal(self):self.assertTrue(any(f.category=='TERM_KIND_ERROR' for f in self.roles('SELECT $this WHERE {$this <'+str(N.probeLength)+'> 7}')))
 def test_numeric_predicate_iri(self):self.assertTrue(any(f.category=='TERM_KIND_ERROR' for f in self.roles('SELECT $this WHERE {?q <'+str(Q.numericValue)+'> <urn:value>}')))
 def test_query_local_prefix_overrides_shape_prefix(self):
  self.assertFalse(self.roles('PREFIX q:<'+str(N)+'> SELECT $this WHERE {$this q:bridgeWingsEnclosed false}'))
 def test_shacl_prefixes_with_actual_helper(self):
  q='SELECT $this WHERE {$this local:bridgeWingsEnclosed false}'
  fs=self.findings(q,extra='sh:prefixes [sh:declare [sh:prefix "local"; sh:namespace "'+str(N)+'"]]')
  self.assertFalse(any(f.category in {'SPARQL_ERROR','SPARQL_STATIC_WARNING','CANONICAL_IDENTIFIER_ERROR'} for f in fs),fs)
 def test_turtle_prefix_is_not_shacl_declaration(self):
  fs=self.findings('SELECT $this WHERE {$this absent:bridgeWingsEnclosed false}')
  # Full helper/ontology namespace context is established by check(), so this
  # exact unresolved prefix is attributable to the candidate rather than a
  # standalone-analysis limitation. Other ambiguous contexts remain warnings.
  self.assertTrue(any(f.category=='SPARQL_ERROR' and f.confirmed and 'Unknown namespace prefix : absent' in f.diagnostic for f in fs))
 def test_ontology_namespace_fallback_matches_runtime(self):
  q='SELECT $this WHERE {$this n:bridgeWingsEnclosed false}'
  self.assertFalse(any(f.category=='SPARQL_STATIC_WARNING' for f in self.findings(q)))
  code=self.code(q);fs,probe=runtime_probe(Candidate(1,code,code),self.s);self.assertFalse(fs);self.assertEqual(probe['engine_outcome'],'COMPLETED_NO_ENGINE_ERROR')
 def test_ambiguous_shacl_prefixes_unresolved(self):
  extra='sh:prefixes [sh:declare [sh:prefix "local"; sh:namespace "urn:a:"], [sh:prefix "local"; sh:namespace "urn:b:"] ]'
  fs=self.findings('SELECT $this WHERE {$this local:p ?v}',extra=extra)
  self.assertTrue(any(f.assessment=='UNSUPPORTED_QUERY_CONTEXT' and not f.confirmed for f in fs))
 def test_nested_select_projection_still_fails(self):
  fs=self.findings('SELECT $this WHERE {{SELECT ?v WHERE {$this <'+str(N.bridgeWingsEnclosed)+'> ?v}}}')
  self.assertTrue(any(f.category=='SPARQL_ERROR' and 'this' in f.diagnostic for f in fs))
 def test_question_dollar_focus_and_valid_nested(self):
  self.assertFalse(any(f.blocking for f in self.findings('SELECT $this WHERE {{SELECT ?this WHERE {?this <'+str(N.bridgeWingsEnclosed)+'> false}}}')))
 def test_actual_property_path_substitution(self):
  code=gp.PREFIX+'<urn:shape> a sh:NodeShape; sh:targetClass n:ship; sh:property [sh:path n:bridgeWingsEnclosed; sh:sparql [sh:select """SELECT $this WHERE {$this $PATH false}"""]].'
  fs=check(Candidate(1,code,code),self.s,'NOVEL-RULE');self.assertFalse(any(f.category=='SPARQL_ERROR' for f in fs),fs)
  self.assertFalse(runtime_probe(Candidate(1,code,code),self.s)[0])
 def test_supported_sequence_alternative_and_inverse_paths(self):
  for path in ['<'+str(N.probeLength)+'>/<'+str(Q.numericValue)+'>','(<'+str(N.probeLength)+'>|<'+str(N.hasComponent)+'>)','^<'+str(N.hasComponent)+'>']:
   self.assertFalse(self.roles('SELECT $this WHERE {$this '+path+' ?v}'))
 def test_negated_path_unresolved(self):self.assertTrue(any(f.assessment=='UNSUPPORTED_QUERY_ROLE' for f in self.roles('SELECT $this WHERE {$this !<'+str(N.probeLength)+'> ?v}')))
 def test_dynamic_predicate_not_certified(self):self.assertTrue(any(not f.confirmed and f.blocking for f in self.roles('SELECT $this WHERE {$this ?predicate ?v}')))
 def test_nested_variable_names_not_joined_for_scale(self):
  fs=self.roles('SELECT $this WHERE {$this <'+str(N.probeLength)+'> ?v . { SELECT ?this ?v WHERE {?v <'+str(Q.unit)+'> <'+str(U.MilliM)+'>} }}')
  self.assertFalse(any(f.category=='UNIT_CONSISTENCY_ERROR' for f in fs))
 def test_real_scale_conflict_not_identity_replacement(self):
  fs=self.roles('SELECT $this WHERE {$this <'+str(N.probeLength)+'> ?q . ?q <'+str(Q.unit)+'> <'+str(U.MilliM)+'>}')
  self.assertTrue(any(f.category=='UNIT_CONSISTENCY_ERROR' and 'numeric reconciliation' in f.expected for f in fs))
 def test_filtered_unit_constant_wrong_role(self):
  fs=self.roles('SELECT $this WHERE {?q <'+str(Q.unit)+'> ?u . FILTER(?u=<'+str(N.probeLength)+'>)}')
  self.assertTrue(any(f.category=='TERM_KIND_ERROR' for f in fs))
 def test_genuine_parser_error(self):self.assertTrue(any(f.category=='SPARQL_ERROR' and f.confirmed for f in self.findings('SELECT WHERE {$this ?p ?o}')))
 def test_genuine_engine_failure_preserved(self):
  code=self.code('SELECT $this WHERE {$this missing:p ?v}')
  fs,probe=runtime_probe(Candidate(1,code,code),self.s);self.assertTrue(fs);self.assertIn('Unknown namespace',probe['error'])
 def test_valid_nested_helper_does_not_need_global_target(self):
  code=gp.GOOD.replace('sh:property [','sh:node <urn:helper>. <urn:helper> a sh:NodeShape; sh:property [')
  fs=check(Candidate(1,code,code),self.s,'NOVEL-RULE');self.assertFalse(any(f.category in {'ACTIVATION_ERROR','SHACL_STRUCTURE_ERROR'} for f in fs))
  self.assertFalse(runtime_probe(Candidate(1,code,code),self.s)[0])
 def test_unsupported_claim_is_preserved_as_uncertainty(self):
  c=Candidate(1,gp.GOOD,gp.GOOD);claim=finding(c,'TECHNICAL_REPRESENTATION_ERROR','Missing sh:targetClass means helper will not be validated',gp.GOOD,diagnostic='EXACT RAW CLAIM',confirmed=False)
  fs,ledger=reconcile_technical_claims(c,[claim],[],{'outcome':'COMPLETED_NO_ENGINE_ERROR'})
  self.assertEqual(fs[0].category,'UNRESOLVED_CONTEXT');self.assertTrue(fs[0].blocking);self.assertFalse(fs[0].confirmed);self.assertEqual(fs[0].diagnostic,'EXACT RAW CLAIM');self.assertEqual(ledger[0]['raw_claim'],claim.asdict())
 def test_source_logic_claim_not_overruled_by_execution(self):
  c=Candidate(1,gp.GOOD,'');claim=finding(c,'SOURCE_BACKED_LOGIC_ERROR','Missing an obligation',confirmed=False)
  self.assertEqual(reconcile_technical_claims(c,[claim],[],{})[0],[claim])
 def test_unsupported_technical_review_stops_without_repair(self):
  def handler(r,i):
   if r['route']=='generation':return gp.wrap(gp.GOOD)
   issue=gp.issue_for(r,category='TECHNICAL_REPRESENTATION_ERROR');issue['reason']='Missing sh:targetClass means the nested helper will not be validated'
   wire=json.loads(r['user']);entry=next(e for e in wire['evidence_catalog']['entries'] if e['kind']=='RDF_FACT');issue['evidence_id']=entry['evidence_id'];issue['evidence_excerpt']=entry['text'];return gp.review_response(r,'REJECT',issue)
  r,t,out=self.base.run_local(handler)
  self.assertEqual(r['status'],'UNRESOLVED_CONTEXT');self.assertEqual(r['repair_calls'],0);self.assertTrue(list(out.glob('reviewer_technical_reconciliation_*.json')))
 def test_unreferenced_ontology_declaration_does_not_create_false_ambiguity(self):
  code=self.code('SELECT $this WHERE {$this local:bridgeWingsEnclosed false}',extra='sh:prefixes <urn:ont1>')
  code+=' <urn:ont1> a <http://www.w3.org/2002/07/owl#Ontology>; sh:declare [sh:prefix "local"; sh:namespace "'+str(N)+'"]. <urn:ont2> a <http://www.w3.org/2002/07/owl#Ontology>; sh:declare [sh:prefix "local"; sh:namespace "urn:unrelated:"].'
  fs=check(Candidate(1,code,code),self.s,'NOVEL-RULE');self.assertFalse(any(f.assessment=='UNSUPPORTED_QUERY_CONTEXT' or f.category=='SPARQL_STATIC_WARNING' for f in fs),fs)

 def test_technical_gate_uses_declared_category_not_prose_keywords(self):
  c=Candidate(1,gp.GOOD,'');claim=finding(c,'TECHNICAL_REPRESENTATION_ERROR','The expression is malformed',confirmed=False)
  fs,ledger=reconcile_technical_claims(c,[claim],[],{})
  self.assertEqual(fs[0].category,'UNRESOLVED_CONTEXT');self.assertFalse(fs[0].confirmed);self.assertEqual(ledger[0]['raw_claim']['message'],claim.message)
