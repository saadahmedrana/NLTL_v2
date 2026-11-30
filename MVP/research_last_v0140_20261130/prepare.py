"""Prepare fixed smoke/full profiles using the previous source/evaluation resources."""
import copy
import datetime
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'project'
BASE = HERE.parent / 'capacity_retry_20261128/project'
AUDIT = 'outputs/audits/20261130_RESEARCH_LAST_N8_V1'
SMOKE = ['I2-005', 'TRF-010', 'I2-041']

def load(path):
    return json.loads(path.read_text())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')

def main():
    if (ROOT / AUDIT).exists():
        raise ValueError('PREPARATION_ALREADY_EXISTS')
    previous = load(BASE / 'outputs/audits/20261128_CAPACITY_RETRY_N8_V1/plan.json')
    (ROOT / 'outputs/experiments').mkdir(exist_ok=True)
    freeze = AUDIT + '/dispatch.freeze.json'
    manifests = {}
    for rid, name in previous['manifests'].items():
        manifest = load(BASE / name)
        manifest['config'].update(pipeline_version='0.14.0', delivery_policy='research_last_candidate')
        manifest.update(pipeline_version='0.14.0', freeze_lock=freeze,
                        patch_snapshot='V0140_RESEARCH_LAST_N8_20261130')
        target = AUDIT + '/' + rid.replace('-', '_') + '.manifest.json'
        save(ROOT / target, manifest)
        manifests[rid] = target
    old_lock = load(BASE / previous['freeze_lock'])
    files = {name: sha(ROOT / name) for name in old_lock['files']}
    for folder, pattern in [('src/nltlv2', '*.py'), ('scripts', '*.py'), ('tests', '*.py'), ('evaluation', '*.py'), ('prompts', '*.txt')]:
        for path in (ROOT / folder).glob(pattern):
            files[str(path.relative_to(ROOT))] = sha(path)
    files.update({name: sha(ROOT / name) for name in manifests.values()})
    save(ROOT / freeze, dict(files=files, snapshot_id='V0140_RESEARCH_LAST_N8_20261130', model_calls=0))
    for profile, requirements in [('smoke', SMOKE), ('full', previous['requirements'])]:
        plan = copy.deepcopy(previous)
        plan.update(requirements=requirements,
                    manifests={rid: manifests[rid] for rid in requirements},
                    readiness={rid: previous['readiness'][rid] for rid in requirements},
                    freeze_lock=freeze, pipeline_version='0.14.0',
                    research_output_policy='research_last_candidate',
                    label='V0140_RESEARCH_LAST_' + profile.upper(),
                    prepared_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    primary_accuracy_comparison=dict(baseline='Single-shot', nltl='NLTL v2.0'),
                    selection_basis='Fixed operational smoke and unchanged242-readiness cohort; no accuracy threshold for version acceptance.')
        plan['control_files'] = {name: sha(ROOT / name) for name in list(manifests.values()) + [freeze]}
        plan['external_controls'] = {str(HERE / name): sha(HERE / name) for name in ['expanded_n8.py', 'evaluate_expanded_saved.py', 'prepare.py', 'batch.py']}
        save(ROOT / AUDIT / profile / 'plan.json', plan)
    save(HERE / 'REPETITION_PLAN.json', dict(
        version='0.14.0', repetitions=10, max_candidates=8, requirements=242,
        smoke_requirements=SMOKE, smoke_run_id='GPTOSS_V0140_SMOKE_N8_20261130_01',
        repetition_ids=[f'GPTOSS_V0140_N8_REPETITION_{i:02d}_20261130' for i in range(1, 11)],
        initial_generation='Fresh per requirement per repetition; shared exactly within pair',
        sequence='Smoke dispatch, closure, evaluation, operational verification; then each fresh repetition followed by its evaluation',
        failures='Saved outputs evaluated after closure; failed runs retained without replacement',
        version_gate='Operational integrity only, no accuracy threshold',
        research_result='Actual last candidate; approval/status retained separately',
        exposed_development=True, model_calls=0))
    print('Prepared smoke3 and full242, n<=8, ten repetitions; zero model calls.', flush=True)

if __name__ == '__main__':
    main()
