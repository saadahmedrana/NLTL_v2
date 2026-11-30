"""Twenty exposed, ready requirements using the existing iterative lifecycle.
Preparation/verification are offline; inference requires explicit launch.
"""
import json,sys
import iterative_smoke as lifecycle

lifecycle.AUDIT='outputs/audits/20261127_ITERATIVE_PLAIN_FEEDBACK_DEVELOPMENT20_N5_V1'
ORIGINAL='outputs/experiments/GPTOSS_CHECKER_DEVELOPMENT20_20261126_01/plan.frozen.json'
requirements=lifecycle.load(lifecycle.path(ORIGINAL))['requirements']
if len(requirements)!=20 or len(set(requirements))!=20:
 raise ValueError('EXACT_EXISTING_TWENTY_REQUIREMENTS_REQUIRED')
lifecycle.REQUIREMENTS=list(requirements)
lifecycle.REASONS={rid:'Reuse the existing approved source/schema/scope and unchanged evaluation-ready twenty-requirement set. Exposed development comparison, not held out. Current active-feedback workflow, n<=5 by default; no historical candidates, diagnoses, expected labels or solutions enter production requests.' for rid in requirements}

original_prepare=lifecycle.prepare
original_evaluate=lifecycle.evaluate

def prepare():
 original_prepare()
 plan_path=lifecycle.path(lifecycle.AUDIT+'/plan.json');plan=lifecycle.load(plan_path)
 plan.update(label='EXPOSED_TWENTY_REQUIREMENT_ITERATIVE_N5_DEVELOPMENT_NOT_HELD_OUT',configured_max_candidates=5,shared_initial_response=True,packet_policy='active_findings_v1',next_stage='Analyze actual operation and independent evaluation before any expansion; no automatic inference or accuracy-seeking rerun.')
 # New preparation only; never mutate an existing run or an older freeze.
 for name in plan['manifests'].values():
  m=lifecycle.load(lifecycle.path(name));m['config']['maximum_candidate_attempts']=5
  m['comparison_label']=plan['label'];m['label_note']='Twenty previously exposed requirements; n=5 maximum including shared initial candidate. Terminal assessment only at candidate limit; early supported approval allowed.'
  lifecycle.save(lifecycle.path(name),m);plan['control_files'][name]=lifecycle.sha(lifecycle.path(name))
 lifecycle.save(plan_path,plan);lifecycle.verify()
 print('Prepared and verified 20 requirements, default n=5; zero model calls.',flush=True)

def evaluate(group):
 original_evaluate(group)
 out=lifecycle.path('outputs/experiments/'+group)
 destination=out/'DEVELOPMENT20_SUMMARY.json'
 if not destination.exists():
  summary=lifecycle.load(out/'summary.json');summary['label']='EXPOSED_TWENTY_REQUIREMENT_ITERATIVE_DEVELOPMENT_NOT_HELD_OUT';summary['configured_max_candidates']=lifecycle.load(out/'plan.frozen.json')['max_candidates']
  lifecycle.save(destination,summary)
  title='GPT-OSS TWENTY-REQUIREMENT ITERATIVE DEVELOPMENT — N<='+str(summary['configured_max_candidates'])+' — NOT HELD OUT'
  report=(out/'REPORT.txt').read_text().splitlines();report[0]=title
  target=out/'DEVELOPMENT20_REPORT.txt'
  if target.exists():raise ValueError('DEVELOPMENT_REPORT_EXISTS_NO_OVERWRITE')
  target.write_text('\n'.join(report)+'\n')
 print('Development report: '+str(out/'DEVELOPMENT20_REPORT.txt'),flush=True)

lifecycle.prepare=prepare
lifecycle.evaluate=evaluate
if __name__=='__main__':
 if sys.argv[1:2]==['launch'] and not any(x=='--max-candidates' or x.startswith('--max-candidates=') for x in sys.argv):sys.argv+=['--max-candidates','5']
 lifecycle.main()
