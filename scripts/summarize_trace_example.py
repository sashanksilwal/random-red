"""Extract the paper's paired ljson example from retained logs, without inference."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'results/expanded_pilot/expanded-paid-02'


def main():
    observations = {}; inputs = {}; candidates = []
    for condition in ('stabilized_buggy', 'natural_buggy'):
        folder = RUN / ('ljson-empty-' + condition)
        trace = [json.loads(line) for line in (folder / 'trajectory.jsonl').read_text().splitlines()]
        summary = json.loads((folder / 'summary.json').read_text())
        initial = json.loads((folder / 'initial_feedback.json').read_text())
        assert len(trace) + 1 == summary['actions_including_initial_test']
        assert summary['grade']['independent_tests_resolved']
        assert summary['grade']['metrics'] == {'tests': 32, 'failures': 0, 'errors': 0, 'skipped': 0}
        assert summary['changed_production_files'] == ['ljson/slapdash/mem.py']
        edits = []; checks = []; tests = []; sequence = []
        for index, record in enumerate(trace):
            assert record['step'] == index
            number = index + 2  # The mandatory initial test is action 1.
            action = record['action']; result = record['result']; kind = action['action']
            sequence.append({'action_number': number, 'action': kind})
            if kind == 'edit':
                assert action['path'] == result['edited'] == 'ljson/slapdash/mem.py'
                edits.append({'action_number': number, 'old': action['old'], 'new': action['new']})
            if kind == 'run_python':
                assert result['returncode'] == 0
                checks.append({'action_number': number, 'code': action['code'],
                               'returncode': result['returncode'], 'stdout': result['stdout']})
            if kind == 'run_tests':
                tests.append({'action_number': number, 'nodes': action['nodes'],
                              'returncode': result['returncode'], 'stdout': result['stdout']})
        assert len(edits) == 2 and len(checks) == 1
        after_check = [a for a in sequence if a['action_number'] > checks[-1]['action_number']]
        candidate = folder / 'candidate/ljson/slapdash/mem.py'
        candidates.append(candidate.read_bytes())
        candidate_hash = hashlib.sha256(candidate.read_bytes()).hexdigest()
        assert summary['grade']['production_hashes']['ljson/slapdash/mem.py'] == candidate_hash
        observations[condition] = {
            'run': str(folder.relative_to(ROOT)), 'initial_returncode': initial['returncode'],
            'production_edits': edits, 'direct_checks': checks, 'pytest_commands': tests,
            'actions_after_direct_check': after_check, 'total_actions': len(trace) + 1,
            'termination': summary['termination'], 'finish_message': summary['finish_message'],
            'final_candidate_sha256': candidate_hash, 'final_independent_grade': summary['grade']['metrics']}
        for relative in ('trajectory.jsonl', 'summary.json', 'initial_feedback.json', 'candidate.diff',
                         'candidate/ljson/slapdash/mem.py', 'grading/issue.xml', 'grading/tests.xml'):
            source = folder / relative
            inputs[str(source.relative_to(ROOT))] = hashlib.sha256(source.read_bytes()).hexdigest()
    clean = observations['stabilized_buggy']; natural = observations['natural_buggy']
    assert candidates[0] == candidates[1]
    assert [e['action_number'] for e in clean['production_edits']] == [7, 8]
    assert [e['action_number'] for e in natural['production_edits']] == [11, 12]
    assert clean['direct_checks'][0]['action_number'] == 10
    assert natural['direct_checks'][0]['action_number'] == 16
    assert clean['pytest_commands'][0]['returncode'] == 0 and '6 passed' in clean['pytest_commands'][0]['stdout']
    assert clean['total_actions'] == 12 and clean['termination'] == 'model_finish'
    assert natural['total_actions'] == 20 and natural['termination'] == 'action_budget'
    assert [a['action'] for a in natural['actions_after_direct_check']] == ['search', 'read', 'read', 'search']
    assert not natural['pytest_commands'] and natural['finish_message'] is None
    assert (clean['initial_returncode'], natural['initial_returncode']) == (0, 1)
    result = {'case': 'ljson-empty',
              'selection': 'Worked example with the same final production patch and passing final grades in both conditions',
              'scope': 'Literal trace extraction; no new inference, intermediate independent grading, causal attribution, or independent team annotation',
              'action_numbering': 'One-based, including the compulsory initial test as action 1',
              'identical_final_production_files': True, 'observations': observations, 'inputs_sha256': inputs}
    (ROOT / 'results/expanded_trace_example.json').write_text(json.dumps(result, indent=2) + '\n')
    print('Verified ljson pair: identical final patch; C finishes at 12; N checks at 16, then searches/reads through 20; both final grades pass 32 tests.')


if __name__ == '__main__':
    main()
