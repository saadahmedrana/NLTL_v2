import unittest,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'evaluation'))
from exact_validation_cache import ExactValidationCache
class CacheControls(unittest.TestCase):
 def test_exact_keys_reuse_raw_only_and_preserve_shape_identity(self):
  c=ExactValidationCache({'runtime':'synthetic'});calls=[];shape=object();report=object()
  self.assertIs(c.parsed_shape('shape',lambda:shape),shape);self.assertIs(c.parsed_shape('shape',lambda:None),shape)
  def compute():calls.append(1);return {'conforms':False,'violations':[{'source_shape':'stable-bnode'}]},report
  a,r=c.execute('shape','input',compute,{'arm':'A'});a['violations'].clear();b,r2=c.execute('shape','input',compute,{'arm':'B'})
  self.assertEqual(len(calls),1);self.assertTrue(b['violations']);self.assertIs(r,r2);self.assertEqual((c.hits,c.misses),(1,1))
  c.execute('different shape','input',compute,{});c.execute('shape','different input',compute,{});self.assertEqual(len(calls),3)
 def test_config_change_does_not_share_key(self):
  a=ExactValidationCache({'runtime':'one'});b=ExactValidationCache({'runtime':'two'});self.assertNotEqual(a.fingerprint,b.fingerprint)
 def test_relative_iris_change_parse_configuration_and_cannot_share(self):
  from rdflib import Graph
  c=ExactValidationCache({});text='<relative> <urn:p> <urn:o> .'
  a,_,ai=c.load_shape('same bytes',lambda:(Graph().parse(data=text,format='turtle',publicID='https://one.example/a'),None),'https://one.example/a')
  b,_,bi=c.load_shape('same bytes',lambda:(Graph().parse(data=text,format='turtle',publicID='https://two.example/a'),None),'https://two.example/a')
  self.assertNotEqual(ai,bi);self.assertNotEqual(set(a),set(b))
 def test_absolute_graph_reuses_original_shape_and_report_nodes_across_paths(self):
  from rdflib import Graph
  c=ExactValidationCache({});text='[] <urn:p> <urn:o> .'
  a,_,ai=c.load_shape('same bytes',lambda:(Graph().parse(data=text,format='turtle',publicID='https://one.example/a'),None),'https://one.example/a')
  b,_,bi=c.load_shape('same bytes',lambda:(Graph().parse(data=text,format='turtle',publicID='https://two.example/a'),None),'https://two.example/a')
  self.assertEqual(ai,bi);self.assertIs(a,b)
