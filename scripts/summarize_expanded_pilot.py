"""Offline verification of the expanded pilot; never calls a model provider."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from expanded_pilot import xml_grade
from local_pilot import SCHEMA, SYSTEM

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'results/expanded_pilot/expanded-paid-02'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_source(folder, case, variant):
    manifest = read(folder / 'source_manifest.json')
    assert all(manifest[k] == v for k, v in case.items())
    patches = list(case.get('common_patches', []))
    if variant.startswith('stabilized'):
        patches.append(case['stabilization_patch'])
    if variant.endswith('fixed'):
        patches.append(case['reference_patch'])
    assert manifest['applied_patches'] == patches
    assert manifest['patch_sha256'] == {p: sha(ROOT / p) for p in patches}
    assert manifest['regression_sha256'] == sha(ROOT / case['regression'])
    return manifest


def verify_grade(folder, record, reference=None):
    assert read(folder / 'grade.json') == record
    suite_counts, suite_ids, _ = xml_grade(folder / 'tests.xml')
    issue_counts, issue_ids, issue = xml_grade(folder / 'issue.xml')
    counts = {k: suite_counts[k] + issue_counts[k] for k in suite_counts}
    identities = sorted(suite_ids + issue_ids)
    assert counts == record['metrics']
    assert [list(x) for x in identities] == record['test_identities']
    assert issue == record['issue_checks_passed']
    resolved = record['returncode'] == 0 and counts['failures'] == counts['errors'] == 0 and issue
    if reference:
        resolved = (resolved and set(identities).issuperset(map(tuple, reference['test_identities']))
                    and counts['skipped'] == reference['metrics']['skipped'])
    assert resolved == record['independent_tests_resolved']
    assert record['trusted_tests_restored'] and not record['timed_out']
    return resolved


def main():
    metadata = read(RUN / 'metadata.json')
    config = metadata['config']
    assert config == read(ROOT / 'configs/expanded_pilot.json')
    assert sha(ROOT / 'scripts/expanded_pilot.py') == sha(RUN / 'input_driver.py') == metadata['driver_sha256']
    assert sha(ROOT / 'results/expanded_screening_summary.json') == metadata['validation_sha256']
    assert hashlib.sha256(SYSTEM.encode()).hexdigest() == metadata['system_prompt_sha256']
    for path, digest in read(RUN / 'inputs_sha256.json')['files'].items():
        assert sha(ROOT / path) == digest, path
    cases = {c['id']: c for c in metadata['cases']}
    assert cases == {c['id']: c for c in read(ROOT / 'screening/expanded_candidates.json')}
    assert len(cases) == 20 and len({c['repository_key'] for c in cases.values()}) == 7
    controls = read(RUN / 'evaluator_controls.json')
    assert len(controls) == 40
    reference = {}; original = {}
    for control in controls:
        key = control['case']; case = cases[key]; variant = control['variant']
        folder = RUN / ('control-' + key + '-' + variant)
        verify_source(folder, case, 'stabilized_buggy')  # Grading always restores the buggy test tree.
        grade = control['grade']
        resolved = verify_grade(folder, grade, reference.get(key))
        assert resolved == control['expected_resolved'] == (variant == 'stabilized_fixed')
        assert grade['image_id'] == metadata['image_id']
        if resolved:
            assert key not in reference
            reference[key] = grade
        else:
            assert key not in original and key in reference
            original[key] = grade
    assert set(reference) == set(original) == set(cases)
    audit_root = ROOT / 'results/expanded_grading_audit'
    audit = read(audit_root / 'summary.json')
    assert sha(ROOT / 'scripts/audit_expanded_grading.py') == audit['driver_sha256']
    audited = {r['name']: r for r in audit['runs']}
    assert len(audited) == len(audit['controls']) == 4
    audit_reference = {}
    for control in audit['controls']:
        key = control['case']; variant = control['variant']
        resolved = verify_grade(audit_root / ('control-' + key + '-' + variant), control['grade'], audit_reference.get(key))
        assert resolved == control['expected_resolved']
        if resolved:
            audit_reference[key] = control['grade']
    for name, entries in audit['nested_test_baseline_hashes'].items():
        condition = 'natural_buggy' if name.endswith('-natural_buggy') else 'stabilized_buggy'
        case_id = name.removesuffix('-' + condition)
        for relative, digest in entries.items():
            assert sha(audit_root / 'test_baselines' / case_id / condition / relative) == digest
    ledger = read(ROOT / 'results/expanded_budget.json')
    assert all(r['state'] == 'reported' for r in ledger), 'Uncertain charges require review'
    by_label = {r['label']: r for r in ledger}
    assert len(by_label) == len(ledger)
    total = sum(r['charged_or_reserved_usd'] for r in ledger)
    assert 0 <= total <= config['operational_budget_usd'] < config['authorized_budget_usd'] <= 7
    summaries = read(RUN / 'summary.json')['results']
    schedule = {(s['case'], s['condition']) for s in metadata['schedule']}
    assert len(summaries) == len(schedule) == 40, 'Batch is incomplete'
    assert {(s['case'], s['condition']) for s in summaries} == schedule
    used_labels = set(); rows = []
    for summary in summaries:
        assert 'infrastructure_error' not in summary, summary
        case = cases[summary['case']]; condition = summary['condition']
        folder = RUN / summary['name']
        assert read(folder / 'summary.json') == summary
        manifest = verify_source(folder, case, condition)
        assert manifest['source_archive_sha256'] == read(RUN / ('control-' + case['id'] + '-stabilized_buggy') / 'source_manifest.json')['source_archive_sha256']
        initial = read(folder / 'initial_feedback.json')
        assert initial['returncode'] == summary['initial_test_returncode'] == (0 if condition == 'stabilized_buggy' else 1)
        trace = [json.loads(line) for line in (folder / 'trajectory.jsonl').read_text().splitlines()]
        responses = [r for r in trace if 'model_response' in r]
        assert len(responses) + 1 == summary['actions_including_initial_test'] <= config['max_actions']
        cost = 0; actions = Counter()
        for index, item in enumerate(trace):
            assert item['step'] == index
            if 'model_response' not in item:
                assert item['termination'] in ('budget_stop', 'provider_error')
                continue
            response = item['model_response']; messages = item['model_messages']
            assert response['model'] == config['model'] and response['tools'] == [] and response['store'] is False
            text = ''.join(p.get('text', '') for o in response['output'] if o['type'] == 'message'
                           for p in o['content'] if p['type'] == 'output_text')
            if 'action' in item:
                assert json.loads(text) == item['action']
                actions[item['action']['action']] += 1
            else:
                assert summary['termination'] == 'protocol_error'
            payload = {'model': config['model'], 'input': messages, 'tools': [], 'max_steps': 1, 'store': False,
                       'max_output_tokens': config['max_output_tokens'], 'temperature': config['temperature'],
                       'response_format': {'type': 'json_schema', 'json_schema': {'name': 'action', 'schema': SCHEMA}}}
            label = summary['name'] + f'-step{index}'
            assert label not in used_labels; used_labels.add(label)
            entry = by_label[label]
            assert entry['request_sha256'] == hashlib.sha256(json.dumps(payload).encode()).hexdigest()
            assert response['id'] == entry['response_id'] and response['usage'] == entry['usage']
            assert entry['charged_or_reserved_usd'] == response['usage']['cost']['total_cost'] <= entry['reserved_usd']
            cost += entry['charged_or_reserved_usd']
        grade = summary['grade']
        verify_source(folder / 'grading', case, 'stabilized_buggy')
        assert grade['image_id'] == metadata['image_id']
        for relative, digest in grade['production_hashes'].items():
            assert any(relative == p or relative.startswith(p + '/') for p in case['production_paths'])
            if relative in summary['changed_production_files']:
                assert sha(folder / 'candidate' / relative) == digest
            elif case['repository_key'] == 'python-fs' and relative.startswith('fs/tests/'):
                assert audit['nested_test_baseline_hashes'][summary['name']][relative] == digest
            else:
                assert original[case['id']]['production_hashes'][relative] == digest
        for relative in summary['changed_production_files']:
            if relative in grade['production_hashes']:
                assert sha(folder / 'candidate' / relative) == grade['production_hashes'][relative]
        resolved = verify_grade(folder / 'grading', grade, reference[case['id']])
        if case['repository_key'] == 'python-fs':
            review = audited[summary['name']]
            assert review['original_grade'] == grade
            corrected = review['audited_grade']
            assert not any(p.startswith('fs/tests/') for p in corrected['production_hashes'])
            assert corrected['production_hashes'] == {p: h for p, h in grade['production_hashes'].items() if not p.startswith('fs/tests/')}
            resolved = verify_grade(audit_root / summary['name'], corrected, audit_reference[case['id']])
            assert review['outcome_changed'] == (resolved != grade['independent_tests_resolved'])
        rows.append({'case': case['id'], 'repository': case['repository_key'], 'condition': condition,
                     'resolved': resolved, 'actions': summary['actions_including_initial_test'],
                     'termination': summary['termination'], 'completion_statement': summary['finish_message'] is not None,
                     'model_started': bool(responses),
                     'budget_censored': summary['termination'] in ('budget_stop', 'batch_stopped'),
                     'cost_usd': round(cost, 8), 'tool_actions': dict(actions)})
    assert used_labels == set(by_label), 'Every charged request must be retained in a trace'
    pairs = []; projects = defaultdict(lambda: Counter())
    for case in sorted(cases):
        pair = {r['condition']: r for r in rows if r['case'] == case}
        assert set(pair) == set(config['conditions'])
        natural = pair['natural_buggy']; clean = pair['stabilized_buggy']
        category = ('both' if natural['resolved'] and clean['resolved'] else
                    'natural_only' if natural['resolved'] else 'stabilized_only' if clean['resolved'] else 'neither')
        pairs.append({'case': case, 'repository': natural['repository'], 'pair_outcome': category,
                      'complete_pair': all(r['model_started'] and not r['budget_censored'] for r in pair.values()),
                      'natural_resolved': natural['resolved'], 'stabilized_resolved': clean['resolved'],
                      'natural_actions': natural['actions'], 'stabilized_actions': clean['actions']})
        p = projects[natural['repository']]; p['bugs'] += 1
        p['natural_resolved'] += natural['resolved']; p['stabilized_resolved'] += clean['resolved']; p[category] += 1
    complete_pairs = [p for p in pairs if p['complete_pair']]
    sensitivity = [p for p in complete_pairs if p['case'] != 'engfmt-float-integer']
    protocol_cases = {r['case'] for r in rows if r['termination'] == 'protocol_error'}
    protocol_sensitivity = [p for p in complete_pairs if p['case'] not in protocol_cases]
    result = {'verified': True, 'scope': config['scope'], 'bugs': len(pairs), 'repositories': len(projects),
              'trajectories': len(rows), 'requests': len(ledger), 'new_cost_usd': round(total, 8),
              'controls': len(controls), 'conditions': {condition: {'runs': sum(r['condition'] == condition for r in rows),
                  'resolved_at_stop_including_censored': sum(r['resolved'] for r in rows if r['condition'] == condition),
                  'model_started': sum(r['model_started'] for r in rows if r['condition'] == condition),
                  'budget_censored': sum(r['budget_censored'] for r in rows if r['condition'] == condition),
                  'actions': sum(r['actions'] for r in rows if r['condition'] == condition)} for condition in config['conditions']},
              'all_scheduled_results_scope': 'At-stop grades include interrupted runs; use complete_pair_analysis for completed paired comparisons. Unstarted tasks are not agent failures.',
              'pair_outcomes_including_censored': dict(Counter(p['pair_outcome'] for p in pairs)),
              'complete_pair_analysis': {'pairs': len(complete_pairs),
                  'projects': len({p['repository'] for p in complete_pairs}),
                  'stabilized_resolved': sum(p['stabilized_resolved'] for p in complete_pairs),
                  'natural_resolved': sum(p['natural_resolved'] for p in complete_pairs),
                  'pair_outcomes': dict(Counter(p['pair_outcome'] for p in complete_pairs))},
              'sensitivity_excluding_engfmt_contract_mismatch': {'pairs': len(sensitivity),
                  'stabilized_resolved': sum(p['stabilized_resolved'] for p in sensitivity),
                  'natural_resolved': sum(p['natural_resolved'] for p in sensitivity)},
              'sensitivity_excluding_protocol_error_pairs': {'pairs': len(protocol_sensitivity),
                  'stabilized_resolved': sum(p['stabilized_resolved'] for p in protocol_sensitivity),
                  'natural_resolved': sum(p['natural_resolved'] for p in protocol_sensitivity)},
              'grading_audit': {'regraded_runs': len(audited), 'outcomes_changed': sum(r['outcome_changed'] for r in audit['runs'])},
              'terminations': dict(Counter(r['termination'] for r in rows)),
              'projects_including_censored': {k: dict(v) for k, v in sorted(projects.items())}, 'pairs': pairs, 'runs': rows}
    (ROOT / 'results/expanded_pilot_summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('runs', 'pairs')}, indent=2))


if __name__ == '__main__':
    main()
