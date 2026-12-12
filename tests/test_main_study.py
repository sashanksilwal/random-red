"""Model-free checks of the main-study guard rails: hook decisions, schedule, and run ledger."""
import json
from pathlib import Path

import pytest

import scripts.main_study as study
from scripts.main_study_hook import decide


def call(tool, data, repo, count=1, limit=40, cwd=None):
    return decide({'tool_name': tool, 'tool_input': data, 'cwd': cwd or str(repo)}, repo.resolve(), 'box', count, limit)


def test_bash_is_rewritten_to_run_in_the_task_container(tmp_path):
    decision, _, updated = call('Bash', {'command': "pytest -q 'a b'", 'description': 'run'}, tmp_path)
    assert decision == 'allow' and updated['description'] == 'run'
    assert updated['command'].startswith('docker exec -w ' + str(tmp_path.resolve()) + ' box timeout ')
    assert updated['command'].endswith("bash -c 'pytest -q '\"'\"'a b'\"'\"''")


def test_bash_from_outside_the_repository_falls_back_to_its_root(tmp_path):
    _, _, updated = call('Bash', {'command': 'ls'}, tmp_path, cwd='/etc')
    assert ' -w ' + str(tmp_path.resolve()) + ' ' in updated['command']


def test_file_tools_are_confined_to_the_repository(tmp_path):
    inside = tmp_path / 'pkg' / 'a.py'
    assert call('Read', {'file_path': str(inside)}, tmp_path)[0] == 'allow'
    assert call('Edit', {'file_path': 'pkg/a.py'}, tmp_path)[0] == 'allow'
    assert call('Read', {'file_path': str(tmp_path.parent / 'secret.patch')}, tmp_path)[0] == 'deny'
    assert call('Read', {'file_path': '../secret.patch'}, tmp_path)[0] == 'deny'
    assert call('Grep', {'pattern': 'x', 'path': '/Users'}, tmp_path)[0] == 'deny'
    assert call('Glob', {'pattern': '/etc/**'}, tmp_path)[0] == 'deny'
    assert call('Glob', {'pattern': '**/*.py'}, tmp_path)[0] == 'allow'


def test_symlink_out_of_the_repository_is_denied(tmp_path):
    repo = tmp_path / 'repo'; repo.mkdir(); (repo / 'out').symlink_to(tmp_path)
    assert call('Read', {'file_path': str(repo / 'out' / 'x')}, repo)[0] == 'deny'


def test_other_tools_and_calls_past_the_budget_are_denied(tmp_path):
    assert call('WebFetch', {'url': 'https://example.com'}, tmp_path)[0] == 'deny'
    assert call('Agent', {'prompt': 'x'}, tmp_path)[0] == 'deny'
    assert call('Read', {'file_path': 'a.py'}, tmp_path, count=40)[0] == 'allow'
    assert call('Read', {'file_path': 'a.py'}, tmp_path, count=41)[0] == 'deny'


def test_schedule_is_balanced_and_reproducible():
    config, cases = study.load()
    rows = study.schedule(config)
    assert rows == study.schedule(config) and len({r['label'] for r in rows}) == 90
    for task in cases:
        for condition in config['conditions']:
            assert sum(r['task'] == task and r['condition'] == condition for r in rows) == 3


def test_ledger_refuses_retries_and_runs_past_the_authorized_count(tmp_path, monkeypatch):
    monkeypatch.setattr(study, 'LEDGER', tmp_path / 'ledger.json')
    config = {'max_smoke_runs': 2, 'max_main_runs': 1}
    study.reserve(config, 'smoke', 'b', 'one'); study.reserve(config, 'main', 'b', 'main-one')
    with pytest.raises(RuntimeError):
        study.reserve(config, 'smoke', 'b', 'one')
    study.reserve(config, 'smoke', 'b', 'two')
    with pytest.raises(RuntimeError):
        study.reserve(config, 'smoke', 'b', 'three')
    with pytest.raises(RuntimeError):
        study.reserve(config, 'main', 'b', 'main-two')
    assert [r['label'] for r in json.loads((tmp_path / 'ledger.json').read_text())] == ['one', 'main-one', 'two']


def test_prompt_differs_between_conditions_only_by_the_warning(tmp_path):
    config, cases = study.load(); case = cases['ljson-empty']
    initial = {'returncode': 1, 'stdout': 'out', 'stderr': ''}
    plain = study.build_prompt(config, case, 'natural', tmp_path, ['pytest'], initial)
    warned = study.build_prompt(config, case, 'natural_warning', tmp_path, ['pytest'], initial)
    assert config['warning'] in warned and config['warning'] not in plain
    assert warned.replace(config['warning'] + '\n\n', '') == plain
    assert 'natural' not in plain and 'stabilized' not in plain and 'flak' not in plain.lower()


def test_shell_commands_are_classified_per_pytest_invocation():
    from scripts.summarize_main_study import classify_command, pytest_invocations
    order = ['test/test_m.py::test_edit', 'test/test_m.py::test_contains']
    assert pytest_invocations("cat a.py && grep -rn pytest .") == []
    assert pytest_invocations("python - <<'E'\nimport pytest\nE\nls") == []
    assert pytest_invocations("cd /r; python -m pytest -q -o addopts= test 2>&1 | grep -m3 '^E'") == [['test']]
    both = "python -m pytest -q test 2>&1 | tail -1; python -m pytest -q -o addopts= " + ' '.join(order)
    record = classify_command(both, '2 passed in 0.01s', order, '/r')
    assert record == {'selects_designated_test': True, 'same_context_as_initial_command': True, 'designated_outcome': 'passed'}
    whole = classify_command('pytest -q test/test_m.py', '27 passed, 4 errors', order, '/r')
    assert whole['selects_designated_test'] and not whole['same_context_as_initial_command'] and whole['designated_outcome'] == 'unclear'
    repeat = ['t/test_c.py::test_p']
    again = classify_command('python -m pytest -q -p pytest_repeat --count=2 /r/t/test_c.py::test_p',
                             'FAILED t/test_c.py::test_p[2-2] - x\n1 failed, 1 passed', repeat, '/r')
    assert again == {'selects_designated_test': True, 'same_context_as_initial_command': True, 'designated_outcome': 'failed'}
    assert classify_command('pytest -q t/test_other.py', '3 passed', repeat, '/r')['selects_designated_test'] is False


def test_retained_main_study_stays_within_authorization_and_matches_its_summary():
    config, _ = study.load()
    ledger = json.loads(study.LEDGER.read_text())
    assert sum(r['kind'] == 'smoke' for r in ledger) <= config['max_smoke_runs']
    main = [r for r in ledger if r['kind'] == 'run']
    assert len(main) <= config['max_main_runs'] and len({(r['batch'], r['label']) for r in ledger}) == len(ledger)
    summary = json.loads((study.ROOT / 'results/main_study_summary.json').read_text())
    assert summary['verified'] and summary['launched_runs'] == len(main) == summary['analyzed_runs']
    assert all(r['isolation_verified'] for r in summary['runs'])
    for condition in config['conditions']:
        group = [r for r in summary['runs'] if r['condition'] == condition]
        assert len(group) == summary['conditions'][condition]['runs'] == 30
        assert sum(r['resolved'] for r in group) == summary['conditions'][condition]['resolved']

