"""Verify both benchmark cohorts before publishing the combined 25-case manifest."""
import json

from summarize_expanded_screening import ROOT, verify


def load(relative_path):
    return json.loads((ROOT / relative_path).read_text())


def save(relative_path, value):
    (ROOT / relative_path).write_text(json.dumps(value, indent=2) + '\n')


def main():
    original = load('screening/expanded_candidates.json')
    challenge = load('screening/challenge_candidates.json')
    assert len(original) == 20 and len(challenge) == 5
    assert len({case['id'] for case in original + challenge}) == 25
    assert len({case['reference_commit'] for case in original + challenge}) == 25
    original_summary = verify(original, load('screening/expanded_evidence_selection.json'))
    selection = load('screening/challenge_evidence_selection.json')
    challenge_summary = verify(challenge, selection)
    controls = load(selection['grading_controls'])['cases']
    assert {row['case'] for row in controls} == {case['id'] for case in challenge}
    for row in controls:
        assert not row['problems'], row
        assert row['controls'] == {'stabilized_fixed': True, 'stabilized_buggy': False}, row
        assert row['reference']['metrics']['tests'] > 0
        assert row['reference']['metrics']['failures'] == row['reference']['metrics']['errors'] == 0
    summary = {
        'benchmark_tasks': 25,
        'original_tasks': original_summary['cases_validated'],
        'challenge_tasks': challenge_summary['cases_validated'],
        'challenge_characterization_commands': challenge_summary['pytest_commands'],
        'challenge_grading_controls': selection['grading_controls'],
        'challenge_results': challenge_summary['cases'],
        'scope': 'Reproduction and independent grading controls. Difficulty is based on the repair requirements.',
    }
    benchmark = [dict(case, status='VALIDATED') for case in original]
    benchmark.extend(dict(case, difficulty='challenge', status='VALIDATED') for case in challenge)
    save('screening/benchmark25.json', benchmark)
    save('results/challenge_screening_summary.json', summary)
    print(f"Verified {summary['benchmark_tasks']} cases, including {summary['challenge_tasks']} challenge cases.")


if __name__ == '__main__':
    main()
