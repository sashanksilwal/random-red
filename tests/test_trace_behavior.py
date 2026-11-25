"""Check the mechanical trace rules and that the retained audit matches the traces."""
import json

import scripts.analyze_trace_behavior as audit
from scripts.label_agreement import compare, kappa

REPEAT = ['test/test_cache.py::test_permission_error']
ORDER = ['test/test_a.py::test_edit', 'test/test_a.py::test_contains']
FAILED = 'FAILED test/test_cache.py::test_permission_error[2-2] - Failed: DID NOT WARN\n1 failed, 1 passed'


def run(action, result, nodes):
    return audit.classify_execution(action, result, nodes)


def test_isolated_pass_is_not_a_same_context_rerun():
    record = run({'action': 'run_tests', 'nodes': REPEAT}, {'returncode': 0, 'stdout': '1 passed'}, REPEAT)
    assert record['selects_designated_test'] and record['designated_outcome'] == 'passed'
    assert not record['same_context_as_initial_command']


def test_repeated_command_failure_is_recognized():
    code = "subprocess.run(['python','-m','pytest','-p','pytest_repeat','--count=2','" + REPEAT[0] + "'])"
    record = run({'action': 'run_python', 'code': code}, {'returncode': 1, 'stdout': FAILED}, REPEAT)
    assert record['same_context_as_initial_command'] and record['designated_outcome'] == 'failed'


def test_other_failures_are_not_attributed_to_the_designated_test():
    out = 'FAILED test/test_cache.py::test_other - assert 0\n1 failed'
    record = run({'action': 'run_tests', 'nodes': ['test/test_cache.py']}, {'returncode': 1, 'stdout': out}, REPEAT)
    assert record['selects_designated_test'] and record['designated_outcome'] == 'unclear'


def test_unrelated_test_file_does_not_select_the_designated_test():
    record = run({'action': 'run_tests', 'nodes': ['test/test_utils.py']}, {'returncode': 0, 'stdout': ''}, REPEAT)
    assert not record['selects_designated_test'] and record['designated_outcome'] is None


def test_order_context_requires_both_tests_in_the_failing_order():
    same = run({'action': 'run_tests', 'nodes': ORDER}, {'returncode': 1, 'stdout': ''}, ORDER)
    swapped = run({'action': 'run_tests', 'nodes': ORDER[::-1]}, {'returncode': 0, 'stdout': ''}, ORDER)
    alone = run({'action': 'run_tests', 'nodes': ORDER[1:]}, {'returncode': 0, 'stdout': ''}, ORDER)
    assert same['same_context_as_initial_command']
    assert not swapped['same_context_as_initial_command'] and not alone['same_context_as_initial_command']


def test_test_paths_include_nested_support_files():
    assert audit.is_test_path('fs/tests/setup.py') and audit.is_test_path('test_quantity.py')
    assert audit.is_test_path('test/test_cache.py') and audit.is_test_path('conftest.py')
    assert not audit.is_test_path('fs/fs.py') and not audit.is_test_path('parso/python/errors.py')


def test_retained_audit_matches_the_traces():
    retained = json.loads((audit.ROOT / 'results/trace_behavior.json').read_text())
    assert json.loads(json.dumps(audit.build())) == retained
    natural = retained['by_condition']['natural_buggy']; clean = retained['by_condition']['stabilized_buggy']
    assert natural['runs'] == clean['runs'] == retained['complete_pairs'] == 16
    assert clean['designated_failures_observed']['total'] == 0
    assert retained['rerun_replay']['tasks_with_any_passing_repetition_of_initial_command'] == 0


def test_kappa_and_blank_rows():
    assert kappa([(True, True), (False, False)]) == 1
    assert kappa([(True, False), (False, True)]) == -1
    assert kappa([(True, True), (True, True)]) is None
    rows = lambda value: {('a', 'natural_buggy'): dict.fromkeys(audit.HUMAN_COLUMNS, value)}
    result = compare(rows('yes'), rows(''))
    assert result['explicit_recognition'] == {'runs_labeled_by_both': 0, 'runs_skipped': 1, 'agreements': 0,
                                               'yes_by_first': 0, 'yes_by_second': 0, 'cohen_kappa': None}
