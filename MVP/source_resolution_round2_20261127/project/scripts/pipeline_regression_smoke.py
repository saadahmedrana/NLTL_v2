"""Five preselected operational mechanisms, existing lifecycle, no forced repair."""
import sys
import iterative_smoke as lifecycle
lifecycle.AUDIT='outputs/audits/20261127_PLAIN_FEEDBACK_REGRESSION5_N5_V1'
lifecycle.REQUIREMENTS=['I2-066','I2-019','I2-005','I2-048','TRF-010']
lifecycle.REASONS={
 'I2-066':'Existing approved welding requirement; exercise query/namespace execution feedback and isolation of local failures. Same saved source/schema/scope, no old candidate or proposed solution supplied.',
 'I2-019':'Existing approved requirement with activation and change-to-issue protocol failure in the previous run; test whether current review can supply valid corrective feedback. No forced defect or old solution supplied.',
 'I2-005':'Existing approved numeric requirement; review material source questions and grounded correction feedback. Preserve approved scope and unchanged evaluation.',
 'I2-048':'Existing approved requirement; complete change assessment and supporting-evidence protocol previously failed. Exposed operational development control, no old feedback enters production.',
 'TRF-010':'Existing approved categorical requirement; simpler control for early acceptance and complete shared-start preservation.'}
prepare_original=lifecycle.prepare
def prepare():
 prepare_original()
 p=lifecycle.path(lifecycle.AUDIT+'/plan.json');plan=lifecycle.load(p)
 plan.update(label='FIVE_REQUIREMENT_PLAIN_FEEDBACK_OPERATIONAL_REGRESSION_N5_NOT_HELD_OUT',configured_max_candidates=5,test_purpose='Observe actual routing, bounded feedback/protocol correction and per-requirement completion. No forced failures or forced five iterations. Unexercised branches remain unexercised. No accuracy claim without separate evaluation.')
 for name in plan['manifests'].values():
  m=lifecycle.load(lifecycle.path(name));m['config']['maximum_candidate_attempts']=5;m['comparison_label']=plan['label'];lifecycle.save(lifecycle.path(name),m);plan['control_files'][name]=lifecycle.sha(lifecycle.path(name))
 lifecycle.save(p,plan);lifecycle.verify();print('Five-requirement regression smoke verified; n<=5; no model calls.',flush=True)
lifecycle.prepare=prepare
if __name__=='__main__':
 if sys.argv[1:2]==['launch'] and not any(x=='--max-candidates' or x.startswith('--max-candidates=') for x in sys.argv):sys.argv+=['--max-candidates','5']
 lifecycle.main()
