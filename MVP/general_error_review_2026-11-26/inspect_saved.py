"""Read saved artifacts only. No pipeline imports, evaluation or model calls."""
import collections
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MVP = HERE.parent
CURRENT = MVP.parent / 'NLTLv2.0'
ROOT = CURRENT / 'outputs/experiments'
READS = {}

def read(path):
    path = path.resolve()
    data = path.read_bytes()
    READS[str(path)] = hashlib.sha256(data).hexdigest()
    return data.decode()

def load(path):
    return json.loads(read(path))

def behavior(rows):
    counts = collections.Counter()
    for row in rows:
        for role, verdict in row.get('verdicts', {}).items():
            actual = verdict.get('conforms')
            expected = row['expected'] == 'PASS' if role == 'fixture' else True
            counts['error' if actual is None else 'correct' if actual == expected else 'wrong'] += 1
    return dict(counts)

traces = []
requirements = []
categories = collections.defaultdict(set)
totals = collections.Counter()
for base in sorted(ROOT.glob('20261125_20_10_GPTOSS_*')):
    rid = base.name.removeprefix('20261125_20_10_GPTOSS_').removesuffix('_01').replace('_', '-')
    directory = base / rid / 'NLTL'
    run = load(directory / 'run.json')
    evaluation = load(base / 'evaluation/all_candidate_diagnostics.json')
    saved_changes = load(base / 'evaluation/recoveries_regressions.json')
    rows = [r for r in evaluation if r['workflow'] == 'NLTL']
    versions = sorted({r['version'] for r in rows})
    for version in versions:
        findings = load(directory / f'findings_{version:02}.json')
        if isinstance(findings, dict):
            findings = findings.get('findings', [])
        for finding in findings:
            categories[finding['category']].add(rid)
    single = base / rid / 'Single-shot/candidate_01.ttl'
    first = directory / 'candidate_01.ttl'
    requirements.append(dict(requirement=rid, delivery=run['delivery'], status=run['status'],
        same_initial_bytes=read(single) == read(first), repair_counts=run['repair_counts'],
        call_counts=run['call_counts_by_route'], token_usage=run['token_usage'],
        versions={v: behavior([r for r in rows if r['version'] == v]) for v in versions}))
    totals.update(run['call_counts_by_route'])
    for request_file in sorted(directory.glob('request_*.json')):
        if not request_file.stem.removeprefix('request_').isdigit():
            continue
        request = load(request_file)
        if request.get('route') not in {'syntax_repair', 'targeted_repair'}:
            continue
        payload = request['payload']
        before = payload['candidate_version']
        after = before + 1
        old = read(directory / f'candidate_{before:02}.ttl')
        new = read(directory / f'candidate_{after:02}.ttl')
        technical = load(directory / f'technical_{after:02}.json')
        relevant = [r for r in rows if r['version'] in {before, after}]
        observations = []
        old_rows = {r['case_id']: r for r in relevant if r['version'] == before}
        for row in [r for r in relevant if r['version'] == after]:
            prior = old_rows[row['case_id']]
            for role in row['verdicts']:
                a = prior['verdicts'].get(role, {})
                b = row['verdicts'][role]
                observations.append(dict(case_id=row['case_id'], role=role,
                    expected=(row['expected'] == 'PASS' if role == 'fixture' else True),
                    before=a, after=b, before_strict=prior.get('strict_status'),
                    after_strict=row.get('strict_status')))
        integrity_path = request_file.with_name(request_file.stem + '_integrity.json')
        traces.append(dict(requirement=rid, before_version=before, after_version=after,
            route=request['route'], repair_type=request.get('repair_type'),
            request_path=str(request_file.resolve()), request_sha256=READS[str(request_file.resolve())],
            findings_delivered=payload['current_findings'],
            full_candidate_matches=payload['previous_candidate'] == old,
            candidate_hash_matches=payload['candidate_sha256'] == hashlib.sha256(old.encode()).hexdigest(),
            after_hash_matches=technical['candidate_sha256'] == hashlib.sha256(new.encode()).hexdigest(),
            saved_integrity=load(integrity_path),
            diff_path=str((directory / f'diff_{before:02}_{after:02}.patch').resolve()),
            diff=read(directory / f'diff_{before:02}_{after:02}.patch'),
            recheck_path=str((directory / f'technical_{after:02}.json').resolve()), recheck=technical,
            behavior_before=behavior([r for r in rows if r['version'] == before]),
            behavior_after=behavior([r for r in rows if r['version'] == after]),
            observations=observations,
            saved_change_labels=[r for r in saved_changes if r['version'] == after],
            evaluation_path=str((base / 'evaluation/all_candidate_diagnostics.json').resolve()),
            delivery=run['delivery']))

old_root = MVP / 'evaluation_audit/loop_defect_investigations/20261111T000135001516Z'
static = load(old_root / 'static_findings_with_diagnostic_evidence.json')
manual = load(old_root / 'manual_confirmations.json')
old_families = collections.defaultdict(set)
old_mechanisms = collections.defaultdict(set)
shape_integrity = {}
for record in static + manual:
    old_families[record['family']].add(record['requirement_id'])
    old_mechanisms[record['mechanism']].add(record['requirement_id'])
    path = Path(record['path'])
    code = read(path)
    shape_integrity[str(path)] = hashlib.sha256(code.encode()).hexdigest() == record['sha256']
    read(Path(record['context']))
lock = load(ROOT / '20261125_20_10_GPTOSS_TRF_035_01/freeze_lock.json')
code_identity = {}
for name, sha in lock['files'].items():
    if name.startswith(('src/', 'prompts/', 'schema/')):
        read(CURRENT / name)
        code_identity[name] = READS[str((CURRENT / name).resolve())] == sha

result = dict(scope='Saved GPTOSS20 run only; no GPT55 mixing; no rerun or rescoring',
    requirements=requirements, traces=traces, counts=dict(repairs=len(traces),
    repaired_requirements=len({r['requirement'] for r in traces}), calls=dict(totals)),
    current_finding_categories={k: sorted(v) for k, v in categories.items()},
    old_families={k: sorted(v) for k, v in old_families.items()},
    old_mechanisms={k: sorted(v) for k, v in old_mechanisms.items()},
    old_shape_hash_checks=shape_integrity, frozen_source_identity=code_identity)
(HERE / 'evidence.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
lines = ['ALL 18 SAVED REPAIR CHAINS',
    'No validation reruns. C/W/E aggregate originals and repaired counterparts.',
    'Full verbatim diagnostic/evidence payloads are retained in evidence.json and original request paths.', '']
for i, trace in enumerate(traces, 1):
    lines += [f"{i:02}. {trace['requirement']} v{trace['before_version']} -> v{trace['after_version']} ({trace['repair_type']})",
        'Actual feedback packet: ' + trace['request_path'],
        'Packet SHA256: ' + trace['request_sha256'],
        'Full prior candidate / prior SHA / resulting SHA verified: ' + str((trace['full_candidate_matches'], trace['candidate_hash_matches'], trace['after_hash_matches']))]
    for finding in trace['findings_delivered']:
        lines += [f"Finding: {finding['category']} | {finding['message']}",
            '  Assessment: ' + str(finding.get('assessment')) + '; confirmed=' + str(finding.get('confirmed')),
            '  Location: ' + str(finding.get('location')),
            '  Actual excerpt: ' + str(finding.get('excerpt', '')),
            '  Expected: ' + str(finding.get('expected', '')),
            '  Delivered suggestion: ' + str(finding.get('suggestion', ''))]
    lines += ['Code diff: ' + trace['diff_path'], trace['diff'],
        'Saved recheck: ' + trace['recheck_path'],
        'Qualifies: ' + str(trace['recheck']['qualifies']) + '; runtime complete: ' + str(trace['recheck']['runtime_complete'])]
    for finding in trace['recheck']['findings']:
        lines += ['  Recheck finding: ' + finding['category'] + ' | ' + finding['message']]
    lines += ['Saved before: ' + str(trace['behavior_before']) + '; saved after: ' + str(trace['behavior_after']),
        'Saved evaluation: ' + trace['evaluation_path']]
    for observation in trace['observations']:
        a, b = observation['before'], observation['after']
        lines += [f"  {observation['case_id']} {observation['role']}: expected={observation['expected']}, before={a.get('conforms')}, after={b.get('conforms')}; strict {observation['before_strict']} -> {observation['after_strict']}"]
        for label, verdict in [('before', a), ('after', b)]:
            if verdict.get('error'):
                lines += ['    ' + label + ' execution error: ' + verdict['error']]
            for violation in verdict.get('violations', []):
                lines += ['    ' + label + ' violation: ' + json.dumps(violation, ensure_ascii=False)]
    lines += ['Official delivery: ' + json.dumps({k: trace['delivery'].get(k) for k in ['status', 'version', 'final_review', 'terminal_reason']}), '']
lines += ['COUNTS BY DISTINCT REQUIREMENT — FAMILIES OVERLAP']
for label, families in [('Current observed finding categories', result['current_finding_categories']),
                         ('Old supported families', result['old_families']),
                         ('Old exact mechanisms', result['old_mechanisms'])]:
    lines += [label]
    for family, ids in sorted(families.items()):
        lines += [f"  {family}: {len(ids)} requirements: {', '.join(ids)}"]
(HERE / 'repair_trace.txt').write_text('\n'.join(lines) + '\n')
assert len(traces) == 18
assert all(t['full_candidate_matches'] and t['candidate_hash_matches'] and t['after_hash_matches'] for t in traces)
assert all(r['same_initial_bytes'] for r in requirements)
assert all(shape_integrity.values()) and all(code_identity.values())
(HERE / 'preservation_manifest.json').write_text(json.dumps(dict(read_only_inputs=READS,
    verification='All recorded inputs rehashed after analysis; no generation or validation executed',
    unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in READS.items())), indent=2) + '\n')
print(json.dumps(result['counts']))
for t in traces:
    print(t['requirement'], f"{t['before_version']}->{t['after_version']}", t['repair_type'], t['behavior_before'], t['behavior_after'])
