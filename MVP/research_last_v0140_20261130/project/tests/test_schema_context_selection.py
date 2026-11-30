"""Generic schema-evidence selection; no regulation, expected answer or model."""
import unittest
from rdflib import Graph,Namespace,RDF,RDFS,OWL,Literal
from nltlv2.schema import Schema
N=Namespace('urn:selection:')
B=Namespace('https://w3id.org/nltl/vocab#').benchmarkEntity
class SchemaContextSelectionTests(unittest.TestCase):
 def schema(self):
  s=object.__new__(Schema);s.graph=Graph();g=s.graph
  for cls in [B,N.Relevant,N.Unrelated,N.DeepUnrelated,N.Value]:g.add((cls,RDF.type,OWL.Class))
  g.add((N.Relevant,RDFS.subClassOf,B));g.add((N.Unrelated,RDFS.subClassOf,B));g.add((N.DeepUnrelated,RDFS.subClassOf,N.Unrelated));g.add((N.rel,RDFS.domain,N.Relevant));g.add((N.rel,RDFS.range,B));g.add((N.choice,RDFS.range,N.Value));g.add((N.named,RDF.type,N.Value));g.add((N.named,RDFS.label,Literal('exact named value')))
  return s
 def test_generic_range_does_not_reverse_expand_unrequested_subclasses(self):
  nodes=self.schema().closure([N.rel]);self.assertIn(B,nodes);self.assertIn(N.Relevant,nodes);self.assertNotIn(N.Unrelated,nodes);self.assertNotIn(N.DeepUnrelated,nodes)
 def test_explicit_child_seed_and_all_ancestors_stay(self):
  nodes=self.schema().closure([N.rel,N.DeepUnrelated]);self.assertTrue({N.DeepUnrelated,N.Unrelated,B}<=nodes)
 def test_named_range_values_are_preserved(self):
  s=self.schema();nodes=s.closure([N.choice]);self.assertIn(N.Value,nodes);self.assertIn(N.named,nodes);self.assertEqual(str(s.graph.value(N.named,RDFS.label)),'exact named value')
 def test_subclass_mediated_named_values_remain(self):
  s=self.schema();s.graph.add((N.ChildValue,RDFS.subClassOf,N.Value));s.graph.add((N.namedChild,RDF.type,N.ChildValue));self.assertIn(N.namedChild,s.closure([N.choice]))
 def test_selection_does_not_mutate_ontology(self):
  s=self.schema();before=set(s.graph);s.closure([N.rel]);self.assertEqual(set(s.graph),before)

class InheritedRepresentationPathsTests(unittest.TestCase):
 def schema(self,extra=False):
  from nltlv2.schema import N as V
  s=object.__new__(Schema);s.graph=Graph();s.graph.add((V.ChildItem,RDFS.subClassOf,V.Item));s.bindings={'PROBE':dict(owners={'item':'Root','storage':'Item','value':'Location'},model_paths=[dict(fromOwner='Root',toOwner='ChildItem',via='item'),dict(fromOwner='Item',toOwner='Location',via='storage')],target_owner=None)}
  if extra:s.bindings['PROBE']['model_paths'].append(dict(fromOwner='OtherRoot',toOwner='OtherItem',via='other'))
  return s
 def test_inherited_edge_has_unique_root(self):self.assertEqual(self.schema().allowed_paths('PROBE')[0],'Root')
 def test_superclass_property_and_edge_are_reachable_through_subclass(self):
  from nltlv2.schema import N as V
  root,paths=self.schema().allowed_paths('PROBE');self.assertIn((str(V.item),str(V.storage),str(V.value)),paths[str(V.value)]);self.assertIn((str(V.item),str(V.storage)),paths[str(V.storage)])
 def test_disconnected_roots_remain_unresolved(self):self.assertIsNone(self.schema(True).allowed_paths('PROBE')[0])

class EquationCitationDetectionTests(unittest.TestCase):
 def test_flattened_exponent_is_not_a_ur_dependency(self):
  from nltlv2.source_context import references
  self.assertEqual(references('Pi = F0.56 ꞏ CFPV [MPa]\n'),[])
 def test_explicit_ur_is_kept_on_equation_line(self):
  from nltlv2.source_context import references
  self.assertEqual(references('Pi = reference from UR D1.23 * factor\n')[0]['document_id'],'UR D1')
 def test_citation_cue_is_kept_on_equation_line(self):
  from nltlv2.source_context import references
  self.assertEqual(references('Pi = value in I2.3.1 * factor\n')[0]['section'],'I2.3.1')

 def test_according_to_citation_is_retained(self):
  from nltlv2.source_context import references
  self.assertEqual(references('X = coefficient according to S11.5.4 * factor\n')[0]['section'],'S11.5.4')
