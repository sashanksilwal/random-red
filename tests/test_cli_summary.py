"""The CLI study summary pairs runs by task and repetition, using complete blocks only."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import summarize_cli_pilot as summary

CONDITIONS = ['stabilized', 'natural', 'natural_warning', 'natural_rerun']


def make_run(root, case, repetition, condition, resolved, termination, diff_paths=('pkg/core.py',)):
    folder = root / 'runs' / f'{case}-{condition}-r{repetition}'
    folder.mkdir(parents=True)
    (folder / 'summary.json').write_text(json.dumps({
        'name': folder.name, 'case': case, 'repository': case.split('-')[0], 'condition': condition,
        'repetition': repetition, 'termination': termination, 'actions_including_first_command': 9, 'seconds': 1,
        'finish_message': 'test_flaky fails only when repeated' if termination == 'model_finish' else None,
        'grade': {'independent_tests_resolved': resolved}}))
    (folder / 'candidate.diff').write_text(''.join(f'--- a/{p}\n+++ b/{p}\n' for p in diff_paths))
    (folder / 'trajectory.jsonl').write_text('')
    (folder / 'events.jsonl').write_text('')


def test_pairs_complete_blocks_and_counts_outcomes(tmp_path, monkeypatch):
    monkey = {'a-one': {'id': 'a-one', 'flake_node': 't.py::test_flaky'}, 'b-two': {'id': 'b-two', 'flake_node': 't.py::x'}}
    summary_root = tmp_path / 'root'; (summary_root / 'screening').mkdir(parents=True)
    (summary_root / 'screening/expanded_candidates.json').write_text(json.dumps(list(monkey.values())))
    monkeypatch.setattr(summary, 'ROOT', summary_root)
    blocks = [{'case': 'a-one', 'repetition': r, 'conditions': CONDITIONS} for r in (1, 2)]
    blocks.append({'case': 'b-two', 'repetition': 1, 'conditions': CONDITIONS})
    (tmp_path / 'metadata.json').write_text(json.dumps({'config': {'conditions': CONDITIONS, 'model': 'm'},
                                                        'cli_version': 'v', 'blocks': blocks}))
    for r in (1, 2):
        make_run(tmp_path, 'a-one', r, 'stabilized', True, 'model_finish')
        make_run(tmp_path, 'a-one', r, 'natural', False, 'model_finish')            # finished but failed
        make_run(tmp_path, 'a-one', r, 'natural_warning', True, 'action_budget')
        make_run(tmp_path, 'a-one', r, 'natural_rerun', False, 'action_budget', ('tests/test_core.py',))
    make_run(tmp_path, 'b-two', 1, 'stabilized', True, 'model_finish')               # incomplete block
    result = summary.summarize(tmp_path)
    assert result['complete_blocks'] == 2 and result['incomplete_blocks'] == [
        {'case': 'b-two', 'repetition': 1, 'completed': ['stabilized']}]
    table = result['by_condition']
    assert table['stabilized']['runs'] == 2 and table['stabilized']['resolved'] == 2
    assert table['natural']['finished_but_failed'] == 2 and table['natural_rerun']['test_only_change'] == 2
    assert table['natural_warning']['reached_action_limit'] == 2
    resolved = result['comparisons']['stabilized vs natural']['resolved']
    assert resolved['stabilized_only'] == 2 and resolved['natural_only'] == 0 and resolved['exact_mcnemar_p'] == 0.5
    assert resolved['tasks_favoring_stabilized'] == 1 and resolved['tasks_tied'] == 0
    assert result['comparisons']['natural vs natural_warning']['resolved']['natural_warning_only'] == 2
    assert result['exploratory_after_results']['by_condition']['natural'] == {
        'finish_names_designated_test': 2, 'edited_test_file': 0, 'ended_with_text_but_no_finish': 0}
    assert result['resolved_by_project'] == {'a': {'stabilized': '2/2', 'natural': '0/2',
                                                   'natural_warning': '2/2', 'natural_rerun': '0/2'}}


def test_exact_mcnemar():
    assert summary.exact_mcnemar(0, 0) is None
    assert summary.exact_mcnemar(7, 0) == 0.0156
    assert summary.exact_mcnemar(4, 2) == 0.6875
