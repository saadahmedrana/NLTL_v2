"""Bounded smoke/repetition driver using the existing launcher and evaluator."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'project'
EXPERIMENTS = ROOT / 'outputs/experiments'
LAUNCHER = HERE / 'expanded_n8.py'
SMOKE_ID = 'GPTOSS_V0140_SMOKE_N8_20261130_01'

def load(path):
    return json.loads(path.read_text())

def save(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run_command(action, profile, run_id=None):
    command = [sys.executable, '-u', str(LAUNCHER), action, '--profile', profile]
    if run_id:
        command.extend(['--run-id', run_id])
    if action == 'launch':
        command.extend(['--allow-model-calls', '--max-candidates', '8'])
    print('Starting ' + action + ' | ' + profile + ' | ' + str(run_id), flush=True)
    return subprocess.run(command, cwd=ROOT, check=False).returncode

def cycle(profile, run_id):
    output = EXPERIMENTS / run_id
    if not output.exists():
        dispatch_code = run_command('launch', profile, run_id)
    else:
        dispatch_code = None
        print('Inspecting existing run ' + run_id + '; saved inference is never repeated.', flush=True)
    closure_path = output / 'dispatch_closed.json'
    if not closure_path.exists():
        raise RuntimeError('DISPATCH_CLOSURE_REQUIRED ' + run_id)
    closure = load(closure_path)
    if not closure['dispatch_closed'] or closure['outstanding_provider_processes'] != 0:
        raise RuntimeError('DISPATCH_STILL_OPEN ' + run_id)
    evaluation_start = time.monotonic()
    evaluation_code = run_command('evaluate', profile, run_id)
    evaluation_seconds = time.monotonic() - evaluation_start
    record = dict(run_id=run_id, dispatch_exit_code=dispatch_code,
                  evaluation_exit_code=evaluation_code, dispatch_errors=closure['errors'],
                  started=len(closure['started']), not_run=len(closure['not_run']),
                  dispatch_seconds=closure['elapsed_seconds'], evaluation_seconds=evaluation_seconds)
    usage_path = output / 'PHYSICAL_USAGE.json'
    if usage_path.exists():
        record['physical_usage'] = load(usage_path)['totals']
    if evaluation_code:
        record['evaluation_unavailable'] = True
    return record

def smoke_check():
    output = EXPERIMENTS / SMOKE_ID
    plan = load(output / 'plan.frozen.json')
    closure = load(output / 'dispatch_closed.json')
    if closure['errors'] or closure['not_run']:
        raise RuntimeError('SMOKE_DISPATCH_INCOMPLETE')
    summary = load(output / 'summary.json')
    if set(summary['arms']) != {'Single-shot', 'NLTL v2.0'}:
        raise RuntimeError('SMOKE_RESULT_POLICY_MISMATCH')
    routes = set()
    for rid, identifier in load(output / 'pair_ids.json').items():
        base = EXPERIMENTS / identifier
        pair = load(base / rid / 'pair.json')
        if not all(pair.get(key) for key in ['shared_start_equal', 'shared_raw_equal', 'initial_request_equal']):
            raise RuntimeError('SMOKE_SHARED_START_FAILURE ' + rid)
        run = pair['nltl']
        last = run.get('last_candidate')
        if not last or run['evaluation_candidate'] != last['version']:
            raise RuntimeError('SMOKE_LAST_SELECTION_FAILURE ' + rid)
        selected = load(base / 'selected_outputs.json')['workflows']['NLTL'][rid]
        if selected['version'] != last['version'] or selected['sha256'] != last['sha256']:
            raise RuntimeError('SMOKE_CLOSURE_SELECTION_FAILURE ' + rid)
        rows = load(base / 'evaluation/all_candidate_diagnostics.json')
        inventory = load(base / 'candidate_inventory.json')
        case_ids = {row['case_id'] for row in rows}
        expected = {(item['workflow'], item['version'], case) for item in inventory for case in case_ids}
        observed = {(row['workflow'], row['version'], row['case_id']) for row in rows}
        if expected != observed:
            raise RuntimeError('SMOKE_CANDIDATE_EVALUATION_GAP ' + rid)
        routes.update(run['call_counts_by_route'])
    record = dict(passed=True, run_id=SMOKE_ID, plan_sha256=sha(output / 'plan.frozen.json'),
                  closure_sha256=sha(output / 'dispatch_closed.json'),
                  summary_sha256=sha(output / 'summary.json'), profiles_version='0.14.0',
                  configured_candidates=8, routes_exercised=sorted(routes),
                  live_revision_exercised='targeted_repair' in routes,
                  live_terminal_assessment_exercised='review_final_approval' in routes,
                  unexercised_branches='Covered by offline controls; no forced rewrites or accuracy reruns',
                  criterion='Operational integrity; scores are not version acceptance criteria')
    save(HERE / 'SMOKE_OPERATIONAL_CHECK.json', record)
    return record

def update_statistics(records):
    statistics_by_arm = {}
    metric_names = ['macro_requirement_agreement', 'case_weighted_ordinary_agreement',
                    'correct', 'wrong', 'execution_no_verdict', 'original_executable']
    for arm in ['Single-shot', 'NLTL v2.0']:
        metrics = {}
        for name in metric_names + ['false_acceptances', 'false_rejections']:
            values = []
            for record in records:
                path = EXPERIMENTS / record['run_id'] / 'summary.json'
                if record['evaluation_exit_code'] or not path.exists():
                    continue
                row = load(path)['arms'][arm]
                if name == 'false_acceptances':
                    value = row['confusion']['FAIL']['PASS']
                elif name == 'false_rejections':
                    value = row['confusion']['PASS']['FAIL']
                else:
                    value = row[name]
                values.append(value)
            metrics[name] = dict(values=values, repetitions=len(values),
                                 mean=statistics.mean(values) if values else None,
                                 sample_sd=statistics.stdev(values) if len(values) > 1 else None)
        statistics_by_arm[arm] = metrics
    baseline = statistics_by_arm['Single-shot']['macro_requirement_agreement']['values']
    nltl = statistics_by_arm['NLTL v2.0']['macro_requirement_agreement']['values']
    differences = [b - a for a, b in zip(baseline, nltl)]
    result = dict(planned_repetitions=10, records=records, arms=statistics_by_arm,
                  paired_macro_difference=dict(values=differences,
                    mean=statistics.mean(differences) if differences else None,
                    sample_sd=statistics.stdev(differences) if len(differences) > 1 else None),
                  failed_evaluations=[r['run_id'] for r in records if r['evaluation_exit_code']],
                  qualification='All saved outcomes retained. Planned-case denominators include unstarted cases as coverage gaps. Failed repetitions are never replaced. SD is sample SD with denominator R-1.')
    result['run_metrics'] = {}
    for name in ['dispatch_seconds', 'evaluation_seconds', 'started', 'not_run']:
        values = [record[name] for record in records]
        result['run_metrics'][name] = dict(values=values, mean=statistics.mean(values), sample_sd=statistics.stdev(values) if len(values)>1 else None)
    for name in ['started_calls', 'input_tokens', 'output_tokens', 'total_tokens']:
        values = [record['physical_usage'][name] for record in records if 'physical_usage' in record]
        result['run_metrics'][name] = dict(values=values, mean=statistics.mean(values) if values else None, sample_sd=statistics.stdev(values) if len(values)>1 else None)
    save(HERE / 'TEN_REPETITION_SUMMARY.json', result)
    lines = ['Ten-repetition results', 'Evaluated repetitions ' + str(len(differences)) + '/10']
    for arm, metrics in statistics_by_arm.items():
        value = metrics['macro_requirement_agreement']
        lines.append(arm + ' macro mean=' + str(value['mean']) + ' sample SD=' + str(value['sample_sd']))
    lines.append('Paired macro differences ' + str(result['paired_macro_difference']))
    (HERE / 'TEN_REPETITION_SUMMARY.txt').write_text('\n'.join(lines) + '\n')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['smoke', 'smoke-check', 'week'])
    args = parser.parse_args()
    if args.action == 'smoke-check':
        print(json.dumps(smoke_check(), indent=2), flush=True)
        return
    lock = HERE / ('batch_' + args.action + '.lock')
    try:
        lock.mkdir()
    except FileExistsError:
        raise RuntimeError('BATCH_ALREADY_RUNNING_OR_INTERRUPTED ' + str(lock)) from None
    try:
        if args.action == 'smoke':
            record = cycle('smoke', SMOKE_ID)
            save(HERE / 'SMOKE_RUN_RECORD.json', record)
            if record['evaluation_exit_code']:
                raise RuntimeError('SMOKE_EVALUATION_UNAVAILABLE')
            print(json.dumps(smoke_check(), indent=2), flush=True)
            return
        smoke_check()
        repetitions = load(HERE / 'REPETITION_PLAN.json')['repetition_ids']
        for profile in ['smoke', 'full']:
            if run_command('verify', profile):
                raise RuntimeError('FROZEN_PROFILE_VERIFICATION_FAILURE')
        records = []
        for index, run_id in enumerate(repetitions, 1):
            print('Repetition ' + str(index) + '/10 | n<=8 | ' + run_id, flush=True)
            record = cycle('full', run_id)
            records.append(record)
            update_statistics(records)
        print('Ten repetitions processed. See TEN_REPETITION_SUMMARY.txt and individual saved reports.', flush=True)
    finally:
        lock.rmdir()

if __name__ == '__main__':
    main()
