"""Local query failures are feedback, not automatic batch-wide failure."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
import test_general_pipeline as base
import test_binary_reviewer as binary
import test_source_selector_review as source
import test_iterative_workflow as protocol
from nltlv2.core import Candidate,finding
from nltlv2.checks import check
from nltlv2.schema import Schema
from nltlv2.sparql_analysis import analyze

BAD='''@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix localOnly: <https://w3id.org/nltl/vocab#> .
<urn:generic:shape> a sh:NodeShape; sh:targetClass localOnly:ship;
sh:sparql [ sh:select """SELECT $this WHERE { $this a localOnly:ship . FILTER(false) }""" ].
'''
GOOD=BAD.replace('SELECT $this','PREFIX localOnly: <https://w3id.org/nltl/vocab#>\nSELECT $this')

class QueryFailureRoutingControls(unittest.TestCase):
 setUp=base.GeneralPipelineTests.setUp;tearDown=base.GeneralPipelineTests.tearDown;write=base.GeneralPipelineTests.write
 def config(self,n):
  cfg=source.SourceSelectorControls.config(self,n);cfg['packet_policy']='active_findings_v1';return cfg
 execute=binary.BinaryReviewControls.execute
 def test_missing_prefix_in_resolved_context_is_confirmed_query_feedback(self):
  self.config(2);c=Candidate(1,BAD,'');fs=check(c,Schema(self.p),'NOVEL-RULE')
  errors=[f for f in fs if f.category=='SPARQL_ERROR' and 'Unknown namespace prefix : localOnly' in f.diagnostic]
  self.assertEqual(len(errors),1);self.assertTrue(errors[0].confirmed);self.assertTrue(errors[0].blocking)
  self.assertEqual(errors[0].assessment,'CONFIRMED_CANDIDATE_QUERY_ERROR')
 def test_standalone_unresolved_context_remains_warning(self):
  q='SELECT $this WHERE { $this a localOnly:ship }';fs,_=analyze(Candidate(1,q,''),q)
  self.assertTrue(fs);self.assertTrue(all(not f.confirmed and not f.blocking for f in fs))
 def test_real_inline_and_shacl_prefix_declarations_are_not_rejected(self):
  self.config(2);schema=Schema(self.p)
  declared=BAD.replace('sh:select','sh:prefixes <urn:prefixes>; sh:select')+'\n<urn:prefixes> sh:declare [sh:prefix "localOnly"; sh:namespace "https://w3id.org/nltl/vocab#"].\n'
  for code in [GOOD,declared]:
   with self.subTest(code=code):self.assertFalse(any(f.blocking for f in check(Candidate(1,code,''),schema,'NOVEL-RULE')))
 def test_missing_prefix_goes_to_reviewer_then_same_generator_then_approver(self):
  def handle(q,i):
   if q['route']=='generation':return base.wrap(BAD)
   if q['route']=='review':
    b=json.loads(q['user']);self.assertTrue(any('Unknown namespace prefix : localOnly' in f['diagnostic'] for f in b['technical_finding_options']))
    return source.reply(q,technical=True)
   if q['route'].endswith('repair'):
    self.assertEqual(q['payload']['previous_candidate'],BAD);self.assertTrue(any('Unknown namespace prefix : localOnly' in f['diagnostic'] for f in q['payload']['current_findings']));self.assertEqual(q['model'],'SCRIPTED-OFFLINE');return base.wrap(GOOD)
   return source.reply(q,'APPROVE')
  r,t,out=self.execute(handle,2);self.assertEqual(r['status'],'ACCEPTED',r)
  self.assertEqual([q['route'] for q in t.calls],['generation','review','targeted_repair','review_final_approval'])
  self.assertTrue((out/'technical_01.json').exists());self.assertTrue((out/'diff_01_02.patch').exists())
 def probe(self,c,kind):
  return [finding(c,'RESOURCE_UNCERTAIN' if kind=='RESOURCE_UNCERTAIN' else 'INFRASTRUCTURE_ERROR','Synthetic local execution unavailable',expected='Executable candidate',suggestion='Review exact observation; do not invent an environmental fix.',confirmed=False,diagnostic='TimeoutError: synthetic local probe limit' if kind=='RESOURCE_UNCERTAIN' else 'Exception: synthetic unclassified local engine error',assessment=kind)],dict(candidate_version=c.version,candidate_sha256=c.sha256,engine_outcome='ENGINE_ERROR',failure_kind=kind,error='Synthetic local execution failure',stdout='',stderr='')
 def test_unknown_local_execution_is_uncertainty_feedback_not_early_stop(self):
  def handle(q,i):
   if q['route']=='generation' or q['route'].endswith('repair'):
    if q['route'].endswith('repair'):
     self.assertEqual(q['payload']['previous_candidate'],base.GOOD)
     self.assertTrue(any(f['assessment']=='INFRASTRUCTURE_OR_UNKNOWN' and not f['confirmed'] for f in q['payload']['current_findings']))
    return base.wrap(base.GOOD)
   self.assertEqual(json.loads(q['user'])['technical_finding_options'],[])
   return protocol.reply(q,'HUMAN_REVIEW_REQUIRED' if q['route'].startswith('review_final') else 'REVISE',questions=True)
  with patch('nltlv2.iterative.runtime_probe',side_effect=lambda c,s:self.probe(c,'INFRASTRUCTURE_OR_UNKNOWN')):r,t,out=self.execute(handle,2)
  self.assertEqual(r['candidate_attempts'],2,r);self.assertEqual(r['repair_calls'],1);self.assertEqual(r['status'],'HUMAN_REVIEW_REQUIRED',r);self.assertEqual(r['repair_counts']['uncertainty'],1)
 def test_actual_resource_limit_is_local_unavailability_after_reviewer(self):
  def handle(q,i):return base.wrap(base.GOOD) if q['route']=='generation' else protocol.reply(q,'REVISE',questions=True)
  with patch('nltlv2.iterative.runtime_probe',side_effect=lambda c,s:self.probe(c,'RESOURCE_UNCERTAIN')):r,t,out=self.execute(handle,5)
  self.assertEqual(r['status'],'LOCAL_EXECUTION_UNAVAILABLE',r);self.assertEqual(r['repair_calls'],0);self.assertEqual([q['route'] for q in t.calls],['generation','review']);self.assertFalse(r['delivery']['correctness_certified']);self.assertIsNone(r['operational_failure'])

class QueryBatchIsolationControls(unittest.TestCase):
 def run_batch(self,status):
  scripts=pathlib.Path(__file__).resolve().parents[1]/'scripts'
  with patch.object(sys,'path',[str(scripts)]+sys.path):import iterative_smoke as launcher
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve();(root/'outputs/experiments').mkdir(parents=True);ids=['GENERIC-A','GENERIC-B'];manifests={rid:rid+'.json' for rid in ids}
   for name in manifests.values():(root/name).write_text(json.dumps(dict(config=dict(maximum_candidate_attempts=5))))
   plan=dict(requirements=ids,manifests=manifests);audit=root/launcher.AUDIT;audit.mkdir(parents=True);(audit/'plan.json').write_text(json.dumps(plan));started=[]
   def child(command,logfile,base,rid,*args):
    started.append(rid);p=base/rid/'NLTL';p.mkdir(parents=True);state=status if rid==ids[0] else 'ACCEPTED'
    (p/'run.json').write_text(json.dumps(dict(status=state,stop_reason=state,candidate_attempts=1)));return 0
   def close(base):
    base.mkdir(parents=True,exist_ok=True);r=dict(physical_calls=0,errors=[]);(base/'dispatch_closed.json').write_text(json.dumps(r));return r
   with patch.object(launcher,'ROOT',root),patch.object(launcher.lifecycle,'ROOT',root),patch.object(launcher,'verify',return_value=plan),patch.object(launcher,'credential_path',return_value=None),patch.object(launcher,'tee_child',side_effect=child),patch.object(launcher.lifecycle,'close_pair',side_effect=close),patch('builtins.print'):
    try:launcher.launch('GENERIC_BATCH',True,5)
    except SystemExit:pass
   closure=json.loads((root/'outputs/experiments/GENERIC_BATCH/dispatch_closed.json').read_text());return started,closure
 def test_local_execution_failure_does_not_stop_next_requirement(self):
  started,closure=self.run_batch('LOCAL_EXECUTION_UNAVAILABLE');self.assertEqual(started,['GENERIC-A','GENERIC-B']);self.assertEqual(closure['not_run'],[]);self.assertTrue(closure['dispatch_closed'])
 def test_transport_failure_still_stops_dispatch(self):
  started,closure=self.run_batch('INFRASTRUCTURE_FAILURE');self.assertEqual(started,['GENERIC-A']);self.assertEqual(len(closure['not_run']),1);self.assertTrue(closure['errors'])
