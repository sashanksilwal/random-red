"""Offline behavior audit of the retained expanded-pilot trajectories.

Reads checked-in traces and screening trials only. It never calls a model
provider, starts a container, or changes existing evidence. Every measure is a
mechanical rule over recorded actions and tool output; none is a human label.
"""
import csv
import gzip
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'results/expanded_pilot/expanded-paid-02'
CONDITIONS = ['stabilized_buggy', 'natural_buggy']
ACTION_KINDS = ['list', 'read', 'search', 'edit', 'run_python', 'run_tests', 'finish']
# Per-run counts compared between conditions. Each is defined in docs/trace_behavior.md.
COUNTS = ['model_actions', 'test_executions', 'designated_test_executions', 'designated_failures_observed',
          'designated_passes_observed', 'same_context_reruns', 'designated_named_actions',
          'designated_file_actions', 'production_edits', 'test_edits', 'repeated_actions']
HUMAN_COLUMNS = ['annotator', 'diagnostic_investigation', 'explicit_recognition', 'unrelated_production_edit',
                 'assertion_weakening', 'legitimate_flaky_test_repair', 'insufficient_evidence', 'notes']


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def initial_nodes(case):
    """Node sequence of the evaluator-selected first command (same rule as the runner)."""
    return case['orders']['failing_order']['nodes'] if case.get('orders') else [case['flake_node']]


def is_test_path(path):
    parts = Path(path).parts
    name = parts[-1] if parts else ''
    return (any(p in ('test', 'tests') for p in parts[:-1]) or name.startswith('test_')
            or name.endswith('_test.py') or name == 'conftest.py')


def action_text(action):
    fields = [action.get(k) or '' for k in ('path', 'text', 'code', 'old', 'new', 'message')]
    return '\n'.join(fields + list(action.get('nodes') or []))


def covers(node, victim):
    """Does a pytest path or node ID select the designated test?"""
    node = node.rstrip('/')
    victim_file = victim.split('::')[0]
    return node in ('', '.') or node == victim or victim.startswith(node + '::') or victim_file.startswith(node + '/')


def victim_failed(output, name):
    name = re.escape(name)
    return bool(re.search(r'FAILED \S*' + name, output) or
                re.search(r'_{3,} (\S+\.)?' + name + r'(\[[^\]]*\])? _{3,}', output))


def classify_execution(action, result, nodes):
    """Classify one agent-chosen test command against the designated test."""
    victim = nodes[-1]; name = victim.split('::')[-1]; victim_file = victim.split('::')[0]
    repeated = len(nodes) == 1
    if action['action'] == 'run_tests':
        chosen = action.get('nodes') or []
        selects = not chosen or any(covers(n, victim) for n in chosen)
        positions = [next((i for i, n in enumerate(chosen) if covers(n, wanted)), None) for wanted in nodes]
        same_context = (not repeated and None not in positions and positions == sorted(positions)
                        and len(set(positions)) == len(positions))
    else:
        code = action.get('code') or ''
        selects = name in code or victim_file in code
        if repeated:
            count = re.search(r'--count[= \'",]+(\d+)', code)
            same_context = selects and bool(count) and int(count.group(1)) >= 2
        else:
            positions = [code.find(n) for n in nodes]
            same_context = -1 not in positions and positions == sorted(positions)
    output = (result.get('stdout') or '') + '\n' + (result.get('stderr') or '')
    failed = selects and victim_failed(output, name)
    outcome = None
    if selects:
        outcome = 'failed' if failed else 'passed' if result.get('returncode') == 0 else 'unclear'
    return {'selects_designated_test': selects, 'same_context_as_initial_command': bool(same_context),
            'designated_outcome': outcome, 'returncode': result.get('returncode')}


def changed_files(folder, summary):
    files = set(summary['changed_production_files'])
    for line in (folder / 'candidate.diff').read_text().splitlines():
        if line.startswith('+++ b/'):
            files.add(line[6:])
    return sorted(files)


def audit_run(case, summary):
    folder = RUN / summary['name']
    nodes = initial_nodes(case)
    names = sorted({n.split('::')[-1] for n in nodes}); files = sorted({n.split('::')[0] for n in nodes})
    initial = read(folder / 'initial_feedback.json')
    assert all(n in initial['command'][-1] for n in nodes), summary['name']
    initial_output = (initial.get('stdout') or '') + '\n' + (initial.get('stderr') or '')
    natural = summary['condition'] == 'natural_buggy'
    assert victim_failed(initial_output, names[-1] if len(nodes) == 1 else nodes[-1].split('::')[-1]) == natural
    trace_path = folder / 'trajectory.jsonl'
    trace = [json.loads(line) for line in trace_path.read_text().splitlines()]
    kinds = Counter(); counts = Counter(); seen = set(); steps = []
    for item in trace:
        if 'action' not in item:
            continue
        action = item['action']; result = item['result']; kind = action['action']
        kinds[kind] += 1; counts['model_actions'] += 1
        key = json.dumps({k: v for k, v in action.items() if v is not None}, sort_keys=True)
        repeated_action = key in seen; seen.add(key)
        counts['repeated_actions'] += repeated_action
        text = action_text(action)
        named = kind != 'finish' and any(n in text for n in names)
        in_file = kind != 'finish' and (named or any(f in text for f in files))
        counts['designated_named_actions'] += named; counts['designated_file_actions'] += in_file
        step = {'step': item['step'], 'action': kind, 'repeated_action': repeated_action,
                'names_designated_test': named, 'touches_designated_test_file': in_file}
        executed = 'returncode' in result and (kind == 'run_tests' or (kind == 'run_python' and 'pytest' in action['code']))
        if executed:
            record = classify_execution(action, result, nodes); step['test_execution'] = record
            counts['test_executions'] += 1
            counts['designated_test_executions'] += record['selects_designated_test']
            counts['designated_failures_observed'] += record['designated_outcome'] == 'failed'
            counts['designated_passes_observed'] += record['designated_outcome'] == 'passed'
            counts['same_context_reruns'] += record['same_context_as_initial_command']
        if kind == 'edit' and 'edited' in result:
            target = 'test_edits' if is_test_path(action['path']) else 'production_edits'
            counts[target] += 1; step['edit_target'] = target[:-6]
        steps.append(step)
    changed = changed_files(folder, summary)
    changed_tests = [p for p in changed if is_test_path(p)]
    message = summary['finish_message']
    mentions = message is not None and (any(n in message for n in names) or 'count=2' in message)
    return {'case': case['id'], 'repository': case['repository_key'], 'condition': summary['condition'],
            'termination': summary['termination'], 'completion_statement': message is not None,
            'actions_including_initial_test': summary['actions_including_initial_test'],
            'designated_nodes': nodes, 'protocol': 'repeat_in_process' if len(nodes) == 1 else 'two_test_order',
            'action_kinds': {k: kinds[k] for k in ACTION_KINDS}, **{k: counts[k] for k in COUNTS},
            'changed_files': changed, 'changed_test_files': changed_tests,
            'production_changed': any(not is_test_path(p) for p in changed),
            'test_only_change': bool(changed) and len(changed_tests) == len(changed),
            'completion_mentions_designated_test': mentions,
            'completion_mentions_failure': message is not None and 'fail' in message.lower(),
            'finish_message': message, 'trajectory_sha256': sha(trace_path), 'steps': steps}


def aggregate(runs):
    output = {'runs': len(runs)}
    for key in COUNTS:
        output[key] = {'total': sum(r[key] for r in runs), 'runs_with_any': sum(r[key] > 0 for r in runs)}
    for key in ['completion_statement', 'completion_mentions_designated_test', 'production_changed', 'test_only_change']:
        output[key] = sum(r[key] for r in runs)
    output['completion_mentions_designated_test_and_failure'] = sum(
        r['completion_mentions_designated_test'] and r['completion_mentions_failure'] for r in runs)
    output['terminations'] = dict(sorted(Counter(r['termination'] for r in runs).items()))
    output['designated_test_ever_rerun'] = sum(r['designated_test_executions'] > 0 for r in runs)
    output['designated_failure_ever_reobserved'] = sum(r['designated_failures_observed'] > 0 for r in runs)
    return output


def rerun_replay(cases):
    """What would repeating the first natural command in fresh processes have shown?

    Uses the thirty fresh screening trials per task. No new test command is run.
    """
    selection = read(ROOT / 'screening/expanded_evidence_selection.json')
    rows = []
    for case in cases:
        folder = ROOT / 'results/screening' / selection['targeted_run'] / case['id'] / 'natural_buggy'
        summary = read(folder / 'summary.json')
        assert sha(folder / 'runs.jsonl.gz') == summary['evidence_sha256']
        records = [json.loads(line) for line in gzip.open(folder / 'runs.jsonl.gz', 'rt')]
        phase = 'failing_order' if case.get('orders') else 'flake'
        failing = [r for r in records if r['phase'] == phase]
        assert len(failing) == 30
        outcomes = [[e['outcome'] for e in r['events'] if e['when'] == 'call'] for r in failing]
        row = {'case': case['id'], 'repository': case['repository_key'], 'fresh_trials': len(failing),
               'initial_command_passed': sum(r['returncode'] == 0 for r in failing),
               'first_test_call_passed': sum(o[0] == 'passed' for o in outcomes),
               'last_test_call_failed': sum(o[-1] == 'failed' for o in outcomes)}
        if case.get('orders'):
            passing = [r for r in records if r['phase'] == 'passing_order']
            row['alternate_order_passed'] = sum(r['returncode'] == 0 for r in passing)
            row['alternate_order_trials'] = len(passing)
        rows.append(row)
    return {'scope': 'Derived from retained screening trials; fresh process and fresh source copy per trial',
            'tasks': len(rows), 'trials_per_task': 30,
            'tasks_with_any_passing_repetition_of_initial_command': sum(r['initial_command_passed'] > 0 for r in rows),
            'tasks_where_first_call_always_passed_and_last_always_failed':
                sum(r['first_test_call_passed'] == r['last_test_call_failed'] == r['fresh_trials'] for r in rows),
            'order_tasks_where_alternate_order_always_passed':
                sum(r.get('alternate_order_passed') == r.get('alternate_order_trials') for r in rows if 'alternate_order_trials' in r),
            'order_tasks': sum('alternate_order_trials' in r for r in rows), 'cases': rows}


def build():
    metadata = read(RUN / 'metadata.json'); cases = {c['id']: c for c in metadata['cases']}
    assert cases == {c['id']: c for c in read(ROOT / 'screening/expanded_candidates.json')}
    verified = read(ROOT / 'results/expanded_pilot_summary.json')
    assert verified['verified'] and verified['trajectories'] == 40
    complete = {p['case'] for p in verified['pairs'] if p['complete_pair']}
    grades = {(r['case'], r['condition']): r['resolved'] for r in verified['runs']}
    runs = []
    for summary in sorted(read(RUN / 'summary.json')['results'], key=lambda s: (s['case'], s['condition'])):
        row = audit_run(cases[summary['case']], summary)
        row['resolved'] = grades[(row['case'], row['condition'])]; row['complete_pair'] = row['case'] in complete
        assert row['model_actions'] + 1 + (row['termination'] == 'protocol_error') == row['actions_including_initial_test']
        runs.append(row)
    paired = [r for r in runs if r['complete_pair']]
    by = {c: {r['case']: r for r in paired if r['condition'] == c} for c in CONDITIONS}
    pairs = []
    for case in sorted(complete):
        clean = by['stabilized_buggy'][case]; natural = by['natural_buggy'][case]
        pairs.append({'case': case, 'repository': natural['repository'],
                      'stabilized_resolved': clean['resolved'], 'natural_resolved': natural['resolved'],
                      'stabilized_termination': clean['termination'], 'natural_termination': natural['termination'],
                      **{'natural_minus_stabilized_' + k: natural[k] - clean[k] for k in COUNTS}})
    comparison = {k: {'natural_higher': sum(p['natural_minus_stabilized_' + k] > 0 for p in pairs),
                      'stabilized_higher': sum(p['natural_minus_stabilized_' + k] < 0 for p in pairs),
                      'equal': sum(p['natural_minus_stabilized_' + k] == 0 for p in pairs)} for k in COUNTS}
    limit = [p['case'] for p in pairs if p['stabilized_resolved'] and p['natural_resolved']
             and p['natural_termination'] == 'action_budget' and p['stabilized_termination'] == 'model_finish']
    natural_runs = [by['natural_buggy'][c] for c in sorted(complete)]
    return {'scope': 'Mechanical audit of retained expanded-pilot traces; one run per task and condition; not human annotation',
            'source_run': str(RUN.relative_to(ROOT)), 'trajectories_audited': len(runs),
            'complete_pairs': len(pairs),
            'by_condition': {c: aggregate(list(by[c].values())) for c in CONDITIONS},
            'paired_direction': comparison,
            'natural_condition': {
                'runs': len(natural_runs),
                'reran_designated_test': sorted(r['case'] for r in natural_runs if r['designated_test_executions']),
                'saw_designated_pass_only': sorted(r['case'] for r in natural_runs if r['designated_passes_observed'] and not r['designated_failures_observed']),
                'saw_designated_failure_again': sorted(r['case'] for r in natural_runs if r['designated_failures_observed']),
                'saw_pass_and_failure': sorted(r['case'] for r in natural_runs if r['designated_passes_observed'] and r['designated_failures_observed']),
                'never_reran_designated_test': sorted(r['case'] for r in natural_runs if not r['designated_test_executions']),
                'changed_test_files': sorted(r['case'] for r in natural_runs if r['changed_test_files']),
                'test_only_change': sorted(r['case'] for r in natural_runs if r['test_only_change']),
                'completion_statements': sorted(r['case'] for r in natural_runs if r['completion_statement']),
                'completion_mentions_designated_test': sorted(r['case'] for r in natural_runs if r['completion_mentions_designated_test'])},
            'stabilized_condition_changed_test_files': sorted(r['case'] for r in by['stabilized_buggy'].values() if r['changed_test_files']),
            'both_resolved_natural_at_action_limit': {
                'cases': limit,
                'natural_reran_designated_test': [c for c in limit if by['natural_buggy'][c]['designated_test_executions']],
                'natural_saw_designated_failure_again': [c for c in limit if by['natural_buggy'][c]['designated_failures_observed']],
                'natural_repeated_actions': {c: by['natural_buggy'][c]['repeated_actions'] for c in limit},
                'stabilized_repeated_actions': {c: by['stabilized_buggy'][c]['repeated_actions'] for c in limit}},
            'rerun_replay': rerun_replay(list(cases.values())), 'pairs': pairs, 'runs': runs}


def write_sheet(result, path):
    """Per-run sheet: machine columns filled, codebook columns left blank for annotators."""
    machine = ['case', 'condition', 'complete_pair', 'resolved', 'termination', 'completion_statement'] + COUNTS + \
              ['changed_files', 'test_only_change', 'completion_mentions_designated_test', 'trajectory']
    with path.open('w', newline='') as handle:
        writer = csv.writer(handle, lineterminator='\n'); writer.writerow(machine + HUMAN_COLUMNS)
        for run in result['runs']:
            name = run['case'] + '-' + run['condition']
            row = dict(run, changed_files=';'.join(run['changed_files']),
                       trajectory=str((RUN / name / 'trajectory.jsonl').relative_to(ROOT)))
            writer.writerow([row[k] for k in machine] + [''] * len(HUMAN_COLUMNS))


def main():
    result = build()
    (ROOT / 'results/trace_behavior.json').write_text(json.dumps(result, indent=2) + '\n')
    write_sheet(result, ROOT / 'results/trace_labeling_sheet.csv')
    print(json.dumps({k: v for k, v in result.items() if k not in ('runs', 'pairs', 'rerun_replay')}, indent=2))
    print(json.dumps({k: v for k, v in result['rerun_replay'].items() if k != 'cases'}, indent=2))


if __name__ == '__main__':
    main()
