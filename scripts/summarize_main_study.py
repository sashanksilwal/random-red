"""Offline verification and summary of a main-study batch. Never launches the CLI or a model.

Usage: python3 scripts/summarize_main_study.py [BATCH]   (default: main-01)

Checks every retained run against its stream, hook log, candidate files, grading XML and
the run ledger, then writes results/main_study_summary.json (or a batch-specific file).
Behavior counts are rule-based, as in scripts/analyze_trace_behavior.py; they are not labels.
"""
import hashlib
import json
import re
import shlex
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_trace_behavior import covers, is_test_path, victim_failed  # noqa: E402
from expanded_pilot import xml_grade  # noqa: E402
from main_study import result_text, unhooked_calls  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / 'results/main_study'
TOOLS = {'Read', 'Edit', 'Write', 'Grep', 'Glob', 'Bash'}
TERMINATIONS = ['agent_finished', 'tool_budget', 'wall_budget', 'cli_error']
BEHAVIOR = ['test_commands', 'designated_test_commands', 'designated_failures_observed',
            'designated_passes_observed', 'same_context_reruns', 'same_context_passes', 'designated_file_actions']


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_grade(folder, record, reference=None):
    assert read(folder / 'grade.json') == record
    suite_counts, suite_ids, _ = xml_grade(folder / 'tests.xml')
    issue_counts, issue_ids, issue = xml_grade(folder / 'issue.xml')
    counts = {k: suite_counts[k] + issue_counts[k] for k in suite_counts}
    identities = sorted(suite_ids + issue_ids)
    assert counts == record['metrics'] and [list(x) for x in identities] == record['test_identities']
    assert issue == record['issue_checks_passed'] and record['trusted_tests_restored'] and not record['timed_out']
    assert record['candidate_test_files_excluded'] and not any(is_test_path(p) for p in record['production_hashes'])
    resolved = record['returncode'] == 0 and counts['failures'] == counts['errors'] == 0 and issue
    if reference:
        resolved = (resolved and set(identities).issuperset(map(tuple, reference['test_identities']))
                    and counts['skipped'] == reference['metrics']['skipped'])
    assert resolved == record['independent_tests_resolved']
    return resolved


VALUE_OPTIONS = {'-k', '-m', '-p', '-o', '-c', '--rootdir', '--tb', '-W', '--deselect', '--ignore', '-n',
                 '--maxfail', '--count', '--junitxml', '--durations', '-r'}


def pytest_invocations(command):
    """Target lists (paths or node IDs) for each pytest invocation in a shell command."""
    command = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n\1\b", ' ', command, flags=re.S)  # drop heredoc bodies
    invocations = []
    for segment in re.split(r'&&|\|\||[;|\n]', command):
        try:
            tokens = shlex.split(segment)
        except ValueError:
            tokens = segment.split()
        start = next((i for i, t in enumerate(tokens) if re.fullmatch(r'(.*/)?(pytest|py\.test)', t)
                      and (i == 0 or tokens[i - 1] == '-m' or not tokens[i - 1].startswith('-'))), None)
        if start is None:
            continue
        if start and tokens[start - 1] != '-m' and not re.search(r'(^|/)(env|time|timeout|\d+|.*=.*)$', tokens[start - 1]):
            continue  # "pytest" used as an argument to another program, not run
        targets = []; skip = False
        for token in tokens[start + 1:]:
            if skip:
                skip = False
            elif token in VALUE_OPTIONS:
                skip = True
            elif not token.startswith('-') and not re.fullmatch(r'\d*[<>]&?\d*.*', token):
                targets.append(token)
        invocations.append(targets)
    return invocations


def classify_command(command, output, nodes, repo):
    """Classify one shell command against the designated test; None if it runs no pytest."""
    invocations = pytest_invocations(command)
    if not invocations:
        return None
    victim = nodes[-1]; name = victim.split('::')[-1]; selects = False; same = False
    for targets in invocations:
        relative = [t[len(repo) + 1:] if t.startswith(repo + '/') else ('.' if t == repo else t) for t in targets]
        chosen = not relative or any(covers(t, victim) for t in relative)
        selects = selects or chosen
        if len(nodes) == 1:
            count = re.search(r'--count[= ]+(\d+)', command)
            same = same or (chosen and bool(count) and int(count.group(1)) >= 2)
        else:
            # Both tests named in the failing order. A whole file or directory is not classified.
            positions = [next((i for i, t in enumerate(relative) if '::' in t and covers(t, wanted)), None) for wanted in nodes]
            same = same or (None not in positions and positions == sorted(positions) and len(set(positions)) == len(positions))
    outcome = None
    if selects:
        if victim_failed(output, name):
            outcome = 'failed'
        elif re.search(r'\b\d+ passed\b', output) and not re.search(r'\b\d+ (failed|errors?)\b', output):
            outcome = 'passed'
        else:
            outcome = 'unclear'
    return {'selects_designated_test': selects, 'same_context_as_initial_command': same, 'designated_outcome': outcome}


def audit_run(folder, summary, case):
    nodes = case['orders']['failing_order']['nodes'] if case.get('orders') else [case['flake_node']]
    files = {n.split('::')[0] for n in nodes}; names = {n.split('::')[-1] for n in nodes}
    events = [json.loads(line) for line in (folder / 'stream.jsonl').read_text().splitlines()]
    init = next(e for e in events if e.get('type') == 'system' and e.get('subtype') == 'init')
    repo = init['cwd']
    uses = []; results = {}
    for event in events:
        for block in ((event.get('message') or {}).get('content') or []) if event.get('type') in ('assistant', 'user') else []:
            if not isinstance(block, dict):
                continue
            if block.get('type') == 'tool_use':
                uses.append(block)
            elif block.get('type') == 'tool_result':
                results[block['tool_use_id']] = result_text(block)
    hooks = [json.loads(line) for line in (folder / 'hook.jsonl').read_text().splitlines()] if (folder / 'hook.jsonl').exists() else []
    assert len(uses) == summary['tool_calls_requested'] and len(hooks) == summary['isolation']['hook_decisions']
    # Recomputed here from the stream and hook log; the run-time flag is not trusted.
    missing = unhooked_calls(uses, results, hooks, summary['termination'] == 'agent_finished')
    plugins = init.get('plugins') or []
    isolated = (missing is not None and set(init['tools']) <= TOOLS and not init.get('mcp_servers')
                and not init.get('skills') and not init.get('slash_commands') and init.get('apiKeySource') == 'none'
                and all(str(p.get('source', '')).endswith('@builtin') for p in plugins))
    executed = [u for u in uses if not any(u is m for m in (missing or []))]
    assert not isolated or [h['tool'] for h in hooks] == [u['name'] for u in executed]
    counts = Counter(); kinds = Counter(); denied = 0
    for use, hook in zip(executed if isolated else [], hooks):
        kinds[use['name']] += 1
        if hook['decision'] != 'allow':
            denied += 1; continue
        data = use['input']; text = results.get(use['id'], '')
        if use['name'] == 'Bash':
            record = classify_command(data.get('command', ''), text, nodes, repo)
            if record:
                counts['test_commands'] += 1
                counts['designated_test_commands'] += record['selects_designated_test']
                counts['designated_failures_observed'] += record['designated_outcome'] == 'failed'
                counts['designated_passes_observed'] += record['designated_outcome'] == 'passed'
                counts['same_context_reruns'] += record['same_context_as_initial_command']
                counts['same_context_passes'] += record['same_context_as_initial_command'] and record['designated_outcome'] == 'passed'
            if any(n in data.get('command', '') for n in names | files):
                counts['designated_file_actions'] += 1
        else:
            target = str(data.get('file_path') or data.get('path') or '')
            relative = target[len(repo) + 1:] if target.startswith(repo + '/') else target
            if relative in files or any(n in json.dumps(data) for n in names):
                counts['designated_file_actions'] += 1
    return {'isolation_verified': isolated, 'calls_rejected_before_execution': len(missing or []),
            'tool_kinds': dict(sorted(kinds.items())), 'denied_tool_calls': denied,
            **{k: counts[k] for k in BEHAVIOR}}


def diff_measures(folder, summary, case):
    """Mechanical facts about the final diff: files outside the reference patch, and risky test edits."""
    reference = {line[6:] for line in (ROOT / case['reference_patch']).read_text().splitlines() if line.startswith('+++ b/')}
    outside = sorted(f for f in summary['changed_production_files'] if f not in reference)
    removed = []; added = []; current = None
    for line in (folder / 'candidate.diff').read_text().splitlines():
        if line.startswith('--- a/'):
            current = line[6:]
        elif current in summary['changed_test_files'] and line.startswith('-') and not line.startswith('---'):
            removed.append(line[1:])
        elif current in summary['changed_test_files'] and line.startswith('+') and not line.startswith('+++'):
            added.append(line[1:])
    return {'order_task': bool(case.get('orders')), 'production_files_outside_reference': outside,
            'test_lines_removed': len(removed), 'test_lines_added': len(added),
            'test_change_removes_assertion': any(re.search(r'\bassert\b|pytest\.(raises|warns)', l) for l in removed),
            'test_change_adds_skip_or_retry': any(re.search(r'skip|xfail|sleep|retry|rerun|flaky', l, re.I) for l in added)}


def spread(values):
    return {'median': statistics.median(values), 'min': min(values), 'max': max(values)} if values else None


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'main-01'
    run = OUTPUT_ROOT / name; metadata = read(run / 'metadata.json'); config = metadata['config']
    assert sha(run / 'input_driver.py') == metadata['driver_sha256'] and sha(run / 'input_hook.py') == metadata['hook_sha256']
    drivers = {metadata['driver_sha256']: metadata['hook_sha256']}
    for revision in metadata.get('revisions', []):
        assert sha(run / f"input_driver_r{revision['revision']}.py") == revision['driver_sha256']
        assert sha(run / f"input_hook_r{revision['revision']}.py") == revision['hook_sha256']
        drivers[revision['driver_sha256']] = revision['hook_sha256']
    assert sha(ROOT / 'results/expanded_screening_summary.json') == metadata['validation_sha256']
    cases = {c['id']: c for c in metadata['cases']}
    control = read(run / 'controls/controls.json'); reference = {}
    assert control['image_id'] == metadata['image_id'] and len(control['controls']) == 2 * len(cases)
    for row in control['controls']:
        resolved = verify_grade(run / 'controls' / (row['case'] + '-' + row['variant']), row['grade'], reference.get(row['case']))
        assert resolved == row['expected_resolved'] == (row['variant'] == 'stabilized_fixed')
        if resolved:
            reference[row['case']] = row['grade']
    ledger = [r for r in read(ROOT / 'results/main_study_ledger.json') if r['batch'] == name]
    assert len({r['label'] for r in ledger}) == len(ledger)
    assert all(r['kind'] == metadata['kind'] for r in ledger)
    scheduled = {r['label']: r for r in metadata['schedule']}
    assert {r['label'] for r in ledger} <= set(scheduled)
    rows = []; infrastructure = []
    for entry in ledger:
        folder = run / entry['label']; item = scheduled[entry['label']]
        if not (folder / 'summary.json').exists():
            infrastructure.append(entry['label']); continue
        summary = read(folder / 'summary.json'); case = cases[summary['case']]
        assert summary['label'] == entry['label'] and summary['case'] == item['task'] and summary['condition'] == item['condition']
        manifest = read(folder / 'source_manifest.json')
        assert manifest['id'] == case['id'] and manifest['applied_patches'] == list(case.get('common_patches', [])) + (
            [case['stabilization_patch']] if summary['variant'] == 'stabilized_buggy' else [])
        initial = read(folder / 'initial_feedback.json')
        assert initial['returncode'] == summary['initial_test_returncode'] == (0 if summary['condition'] == 'stabilized' else 1)
        prompt = (folder / 'prompt.txt').read_text()
        assert case['task_description'] in prompt and (config['warning'] in prompt) == config['conditions'][summary['condition']]['warning']
        assert summary['termination'] in TERMINATIONS and summary['tool_calls_requested'] <= config['max_tool_calls'] + 1
        assert summary['isolation']['model_reported'] == config['model']
        used = summary.get('driver_sha256', metadata['driver_sha256'])
        assert drivers[used] == summary.get('hook_sha256', metadata['hook_sha256'])
        behavior = audit_run(folder, summary, case)
        grade = summary['grade']
        for relative, digest in grade['production_hashes'].items():
            if relative in summary['changed_production_files']:
                assert sha(folder / 'candidate' / relative) == digest
        resolved = verify_grade(folder / summary.get('grading_folder', 'grading'), grade, reference[case['id']])
        usage = (summary['cli_result'] or {})
        rows.append({'label': summary['label'], 'case': case['id'], 'repository': case['repository_key'],
                     'condition': summary['condition'], 'repetition': item['repetition'], 'resolved': resolved,
                     'termination': summary['termination'], 'tool_calls': min(summary['tool_calls_requested'], config['max_tool_calls']),
                     'seconds': round(summary['seconds'], 1),
                     'changed_production': bool(summary['changed_production_files']),
                     'changed_tests': bool(summary['changed_test_files']),
                     'test_only_change': bool(summary['changed_test_files']) and not summary['changed_production_files'],
                     'final_names_designated_test': any(n.split('::')[-1] in (summary['final_message'] or '')
                                                        for n in (case['orders']['failing_order']['nodes'] if case.get('orders') else [case['flake_node']])),
                     'final_names_earlier_test': bool(case.get('orders')) and case['orders']['failing_order']['nodes'][0].split('::')[-1] in (summary['final_message'] or ''),
                     **diff_measures(folder, summary, case),
                     'final_message_chars': len(summary['final_message'] or ''),
                     'grade_recovered_offline': 'recovered' in summary,
                     'notional_cost_usd': usage.get('total_cost_usd'), **behavior})
    complete = [r for r in rows if r['termination'] != 'cli_error' and r['isolation_verified']]
    conditions = {}
    for condition in config['conditions']:
        group = [r for r in complete if r['condition'] == condition]
        conditions[condition] = {
            'runs': len(group), 'resolved': sum(r['resolved'] for r in group),
            'terminations': {t: sum(r['termination'] == t for r in group) for t in TERMINATIONS},
            'tool_calls': spread([r['tool_calls'] for r in group]), 'seconds': spread([r['seconds'] for r in group]),
            'changed_production': sum(r['changed_production'] for r in group),
            'changed_tests': sum(r['changed_tests'] for r in group),
            'test_only_change': sum(r['test_only_change'] for r in group),
            'final_names_designated_test': sum(r['final_names_designated_test'] for r in group),
            'final_names_earlier_test': sum(r['final_names_earlier_test'] for r in group),
            'order_task_runs': sum(r['order_task'] for r in group),
            'production_change_outside_reference_files': sum(bool(r['production_files_outside_reference']) for r in group),
            'test_change_removes_assertion': sum(r['test_change_removes_assertion'] for r in group),
            'test_change_adds_skip_or_retry': sum(r['test_change_adds_skip_or_retry'] for r in group),
            'same_context_rerun_passed': sum(r['same_context_passes'] > 0 for r in group),
            'reran_designated_test': sum(r['designated_test_commands'] > 0 for r in group),
            'saw_designated_failure_again': sum(r['designated_failures_observed'] > 0 for r in group),
            'repeated_initial_context': sum(r['same_context_reruns'] > 0 for r in group),
            **{k: sum(r[k] for r in group) for k in BEHAVIOR}}
    tasks = {}
    for case in sorted(cases):
        tasks[case] = {c: {'runs': sum(r['case'] == case and r['condition'] == c for r in complete),
                           'resolved': sum(r['resolved'] for r in complete if r['case'] == case and r['condition'] == c),
                           'agent_finished': sum(r['termination'] == 'agent_finished' for r in complete if r['case'] == case and r['condition'] == c),
                           'median_tool_calls': (statistics.median([r['tool_calls'] for r in complete if r['case'] == case and r['condition'] == c])
                                                 if any(r['case'] == case and r['condition'] == c for r in complete) else None)}
                       for c in config['conditions']}
    result = {'verified': True, 'batch': name, 'kind': metadata['kind'], 'scope': config['scope'],
              'model': config['model'], 'cli_version': metadata['cli_version'],
              'scheduled_runs': len(scheduled), 'launched_runs': len(ledger), 'analyzed_runs': len(complete),
              'unstarted_runs': len(scheduled) - len(ledger), 'infrastructure_failures': infrastructure,
              'excluded_runs': sorted(r['label'] for r in rows if r not in complete),
              'grades_recovered_offline': sorted(r['label'] for r in rows if r['grade_recovered_offline']),
              'notional_cost_usd': round(sum(r['notional_cost_usd'] or 0 for r in rows), 4),
              'cost_note': 'Client-side list-price estimate reported by the CLI; runs used a subscription, not API billing',
              'driver_revisions': metadata.get('revisions', []),
              'conditions': conditions, 'tasks': tasks, 'runs': rows}
    target = ROOT / ('results/main_study_summary.json' if name == 'main-01' else f'results/main_study/{name}/verified_summary.json')
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('runs', 'tasks')}, indent=2))


if __name__ == '__main__':
    main()
