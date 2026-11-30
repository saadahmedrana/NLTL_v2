"""Source and schema IDs have distinct roles; no regulatory answer insertion."""
import json,unittest
import test_general_pipeline as base
import test_binary_reviewer as binary
import test_diagnostic_review_interface as diag

def reply(q,assessment='REVISE',*,regulatory=False,technical=False,bad_source=False):
 raw=json.loads(diag.response(q,assessment,technical=technical,regulatory=regulatory));b=json.loads(q['user'])
 for x in raw['issues']:
  if x['kind']=='REGULATORY':
   x['source']=next(e['evidence_id'] for e in b['evidence_catalog']['entries'] if e['kind']==('RDF_FACT' if bad_source else 'SOURCE'));x.pop('evidence',None)
 return json.dumps(raw)
class SourceSelectorControls(unittest.TestCase):
 setUp=base.GeneralPipelineTests.setUp;tearDown=base.GeneralPipelineTests.tearDown;write=base.GeneralPipelineTests.write
 def config(self,n):
  cfg=diag.DiagnosticInterfaceControls.config(self,n);cfg['review_interface']='diagnostic_refs_v2';return cfg
 execute=binary.BinaryReviewControls.execute
 def test_source_id_is_explicit_and_source_bound(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(base.BAD_EXTRA)
   if q['route']=='review':return reply(q,regulatory=True)
   if q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return reply(q,'APPROVE')
  r,t,out=self.execute(handle);self.assertEqual(r['status'],'ACCEPTED',r);self.assertEqual(r['repair_calls'],1)
 def test_rdf_fact_cannot_be_presented_as_regulatory_source(self):
  def handle(q,i):return base.wrap(base.BAD_EXTRA) if q['route']=='generation' else reply(q,regulatory=True,bad_source=True)
  r,t,out=self.execute(handle);self.assertEqual(r['status'],'REVIEWER_FORMAT_FAILURE',r);self.assertEqual(r['repair_calls'],0)
 def test_technical_feedback_alone_is_valid(self):
  bad=base.GOOD.replace('a sh:NodeShape;','a ;')
  def handle(q,i):
   if q['route']=='generation':return base.wrap(bad)
   if q['route']=='review':return reply(q,technical=True)
   if q['route'].endswith('repair'):return base.wrap(base.GOOD)
   return reply(q,'APPROVE')
  r,t,out=self.execute(handle);self.assertEqual(r['status'],'ACCEPTED',r)
 def test_terminal_source_backed_rejection_never_revises(self):
  def handle(q,i):return base.wrap(base.BAD_EXTRA) if q['route']=='generation' else reply(q,'REJECT',regulatory=True)
  r,t,out=self.execute(handle,1);self.assertEqual(r['status'],'REJECT',r);self.assertEqual(r['repair_calls'],0);self.assertEqual(t.calls[-1]['route'],'review_final_approval')
