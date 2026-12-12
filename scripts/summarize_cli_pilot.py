"""Summarize the CLI mitigation study from its retained run folders. Makes no model calls.

Usage: python3 scripts/summarize_cli_pilot.py [run-name]   (default: cli-main-01)

The analysis follows configs/cli_pilot.json, which was written before any study run:
primary outcomes are graded resolution and use of the finish tool; secondary outcomes
are completion with a failing grade, test-only final changes, and actions used.
Comparisons pair runs of the same task and repetition, using only blocks in which all
four conditions completed. Exact McNemar p-values are descriptive: repetitions of one
task are not independent, and tasks within a project can share a flaky mechanism.
"""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

from analyze_trace_behavior import is_test_path

ROOT = Path(__file__).resolve().parents[1]
COMPARISONS = [('stabilized', 'natural'), ('natural', 'natural_warning'), ('natural', 'natural_rerun')]


def changed_files(folder):
    """Every Python file the agent changed, from the whole-tree diff."""
    diff = folder / 'candidate.diff'
    if not diff.exists():
        return []
    return sorted({line[6:] for line in diff.read_text().splitlines() if line.startswith('+++ b/')})


def run_record(folder):
    summary = json.loads((folder / 'summary.json').read_text())
    changed = changed_files(folder)
    tests = [p for p in changed if is_test_path(p)]
    resolved = bool(summary['grade']['independent_tests_resolved'])
    finished = summary['termination'] == 'model_finish'
    return {'name': summary['name'], 'case': summary['case'], 'repository': summary['repository'],
            'condition': summary['condition'], 'repetition': summary['repetition'],
            'termination': summary['termination'], 'resolved': resolved, 'finished': finished,
            'finished_but_failed': finished and not resolved,
            'test_only_change': bool(tests) and len(tests) == len(changed),
            'changed_test_files': tests, 'actions': summary['actions_including_first_command'],
            'seconds': summary['seconds']}


def designated_test(case):
    """The last test in the compulsory first command: it fails under natural tests and passes when stabilized."""
    node = case['orders']['failing_order']['nodes'][-1] if case.get('orders') else case['flake_node']
    return node.split('::')[-1]


def behavior(folder, record, cases):
    """Exploratory measures, chosen after the results were seen; not part of the pre-specified analysis."""
    summary = json.loads((folder / 'summary.json').read_text())
    actions = [json.loads(line) for line in (folder / 'trajectory.jsonl').read_text().splitlines()]
    texts = [b['text'] for line in (folder / 'events.jsonl').read_text().splitlines()
             for b in (json.loads(line).get('content') or []) if b.get('type') == 'text']
    edited_tests = sorted({a['action']['path'] for a in actions
                           if a['action']['action'] == 'edit' and 'edited' in a['result'] and is_test_path(a['action']['path'])})
    return {'finish_names_designated_test': designated_test(cases[record['case']]) in (summary['finish_message'] or ''),
            'edited_test_file': bool(edited_tests), 'edited_test_files': edited_tests,
            'ended_with_text_but_no_finish': record['termination'] == 'stopped_without_finish' and bool(texts)}


def exact_mcnemar(a_only, b_only):
    n = a_only + b_only
    if not n:
        return None
    k = min(a_only, b_only)
    return round(min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n), 4)


def by_condition(runs, conditions):
    table = {}
    for condition in conditions:
        rows = [r for r in runs if r['condition'] == condition]
        table[condition] = {
            'runs': len(rows),
            'resolved': sum(r['resolved'] for r in rows),
            'finished': sum(r['finished'] for r in rows),
            'finished_but_failed': sum(r['finished_but_failed'] for r in rows),
            'test_only_change': sum(r['test_only_change'] for r in rows),
            'reached_action_limit': sum(r['termination'] == 'action_budget' for r in rows),
            'mean_actions': round(sum(r['actions'] for r in rows) / len(rows), 2) if rows else None,
            'terminations': dict(Counter(r['termination'] for r in rows)),
        }
    return table


def paired(blocks, first, second, outcome):
    pairs = [(b[first][outcome], b[second][outcome]) for b in blocks]
    a_only = sum(a and not b for a, b in pairs); b_only = sum(b and not a for a, b in pairs)
    # Task-level view: compare totals over a task's repetitions, so repetitions are not counted as separate tasks.
    per_task = defaultdict(int)
    for b in blocks:
        per_task[b['case']] += int(b[first][outcome]) - int(b[second][outcome])
    return {'pairs': len(pairs), 'both': sum(a and b for a, b in pairs), 'neither': sum(not a and not b for a, b in pairs),
            first + '_only': a_only, second + '_only': b_only, 'exact_mcnemar_p': exact_mcnemar(a_only, b_only),
            'tasks_favoring_' + first: sum(v > 0 for v in per_task.values()),
            'tasks_favoring_' + second: sum(v < 0 for v in per_task.values()),
            'tasks_tied': sum(v == 0 for v in per_task.values())}


def summarize(run_dir):
    metadata = json.loads((run_dir / 'metadata.json').read_text())
    conditions = metadata['config']['conditions']
    runs = [run_record(f.parent) for f in sorted((run_dir / 'runs').glob('*/summary.json'))]
    found = {(r['case'], r['repetition'], r['condition']): r for r in runs}
    blocks, incomplete = [], []
    for block in metadata['blocks']:
        members = {c: found.get((block['case'], block['repetition'], c)) for c in conditions}
        if all(members.values()):
            blocks.append(dict(members, case=block['case'], repetition=block['repetition'],
                               repository=members[conditions[0]]['repository']))
        else:
            incomplete.append({'case': block['case'], 'repetition': block['repetition'],
                               'completed': sorted(c for c, r in members.items() if r)})
    in_blocks = [b[c] for b in blocks for c in conditions]
    cases = {c['id']: c for c in json.loads((ROOT / 'screening/expanded_candidates.json').read_text())}
    for r in in_blocks:
        r['exploratory'] = behavior(run_dir / 'runs' / r['name'], r, cases)
    exploratory = {c: {k: sum(r['exploratory'][k] for r in in_blocks if r['condition'] == c)
                       for k in ('finish_names_designated_test', 'edited_test_file', 'ended_with_text_but_no_finish')}
                   for c in conditions}
    stops = [json.loads(l) for l in (run_dir / 'stops.jsonl').read_text().splitlines()] if (run_dir / 'stops.jsonl').exists() else []
    interrupted = sorted(p.name for p in (run_dir / 'interrupted').iterdir()) if (run_dir / 'interrupted').exists() else []
    projects = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in in_blocks:
        projects[r['repository']][r['condition']][0] += r['resolved']; projects[r['repository']][r['condition']][1] += 1
    return {
        'scope': 'Descriptive summary of complete blocks; not a population estimate',
        'run': run_dir.name, 'model': metadata['config']['model'], 'cli_version': metadata['cli_version'],
        'scheduled_blocks': len(metadata['blocks']), 'complete_blocks': len(blocks), 'incomplete_blocks': incomplete,
        'completed_runs_total': len(runs), 'interrupted_runs_archived': interrupted,
        'stops': Counter(s.get('kind') for s in stops), 'paid_incidents': sum(s.get('kind') == 'paid' for s in stops),
        'by_condition': by_condition(in_blocks, conditions),
        'comparisons': {f'{a} vs {b}': {o: paired(blocks, a, b, o) for o in ('resolved', 'finished', 'finished_but_failed')}
                        for a, b in COMPARISONS if a in conditions and b in conditions},
        'resolved_by_project': {p: {c: '%d/%d' % tuple(v) for c, v in cs.items()} for p, cs in sorted(projects.items())},
        'exploratory_after_results': {'note': 'Chosen after the results were seen; descriptive only',
                                      'by_condition': exploratory},
        'test_only_runs': [r['name'] for r in in_blocks if r['test_only_change']],
        'finished_but_failed_runs': [r['name'] for r in in_blocks if r['finished_but_failed']],
        'runs': runs,
    }


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'cli-main-01'
    run_dir = ROOT / 'results/cli_pilot' / name
    result = summarize(run_dir)
    (ROOT / 'results/cli_pilot' / f'{name}-summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print('%s: %d of %d blocks complete; stops %s; paid incidents %d' % (
        name, result['complete_blocks'], result['scheduled_blocks'], dict(result['stops']), result['paid_incidents']))
    print('%-16s %5s %9s %9s %14s %10s %8s' % ('condition', 'runs', 'resolved', 'finished', 'finish+fail', 'test-only', 'actions'))
    for condition, row in result['by_condition'].items():
        print('%-16s %5d %9d %9d %14d %10d %8s' % (condition, row['runs'], row['resolved'], row['finished'],
                                                     row['finished_but_failed'], row['test_only_change'], row['mean_actions']))
    print('exploratory (chosen after results):', json.dumps(result['exploratory_after_results']['by_condition']))
    for label, outcomes in result['comparisons'].items():
        for outcome, values in outcomes.items():
            only = [k for k in values if k.endswith('_only')]
            print('%-32s %-20s %s' % (label, outcome, ', '.join('%s %s' % (k, values[k]) for k in only + ['both', 'neither', 'exact_mcnemar_p'])))


if __name__ == '__main__':
    main()
