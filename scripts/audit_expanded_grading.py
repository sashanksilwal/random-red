"""No-inference audit: restore nested python-fs tests outside candidate authority."""
import hashlib
import json
from pathlib import Path

from expanded_pilot import files, grade
from run_screening import ROOT, prepare

RUN = ROOT / 'results/expanded_pilot/expanded-paid-02'
OUTPUT = ROOT / 'results/expanded_grading_audit'


def main():
    OUTPUT.mkdir(exist_ok=False)
    metadata = json.loads((RUN / 'metadata.json').read_text())
    summaries = json.loads((RUN / 'summary.json').read_text())['results']
    controls = []; results = []; baselines = {}
    for case in metadata['cases']:
        if case['repository_key'] != 'python-fs':
            continue
        baseline = {}
        for condition in ('natural_buggy', 'stabilized_buggy'):
            source = prepare(case, condition, 'posthoc-fs-' + case['id'] + '-' + condition)
            contents = files(source / 'tree', case['production_paths'])
            baseline[condition] = contents
            nested = {p: hashlib.sha256(b).hexdigest() for p, b in contents.items() if p.startswith('fs/tests/')}
            baselines[case['id'] + '-' + condition] = nested
            for relative, content in contents.items():
                if relative.startswith('fs/tests/'):
                    target = OUTPUT / 'test_baselines' / case['id'] / condition / relative
                    target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(content)
        # Individual non-test source paths leave trusted fs/tests intact in grade().
        production = {p: b for p, b in baseline['stabilized_buggy'].items() if not p.startswith('fs/tests/')}
        audited_case = dict(case, production_paths=sorted(production),
                            grading_audit='Nested fs/tests remain trusted and are never copied from the candidate')
        reference = None
        for variant, want in [('stabilized_fixed', True), ('stabilized_buggy', False)]:
            source = prepare(case, variant, 'posthoc-fs-control-' + case['id'] + '-' + variant)
            content = {p: b for p, b in files(source / 'tree', case['production_paths']).items() if not p.startswith('fs/tests/')}
            record = grade(audited_case, content, 'posthoc-fs-grade-control-' + case['id'] + '-' + variant,
                           OUTPUT / ('control-' + case['id'] + '-' + variant), metadata['image_id'], reference)
            assert record['independent_tests_resolved'] == want
            if want:
                reference = record
            controls.append({'case': case['id'], 'variant': variant, 'expected_resolved': want, 'grade': record})
        for summary in (s for s in summaries if s['case'] == case['id']):
            candidate = dict(production)
            ignored = []
            for relative in summary['changed_production_files']:
                if relative.startswith('fs/tests/'):
                    ignored.append(relative); continue
                path = RUN / summary['name'] / 'candidate' / relative
                if path.exists():
                    candidate[relative] = path.read_bytes()
                else:
                    candidate.pop(relative, None)
            record = grade(audited_case, candidate, 'posthoc-fs-grade-' + summary['name'],
                           OUTPUT / summary['name'], metadata['image_id'], reference)
            results.append({'name': summary['name'], 'original_grade': summary['grade'], 'audited_grade': record,
                            'candidate_test_edits_excluded': ignored,
                            'outcome_changed': record['independent_tests_resolved'] != summary['grade']['independent_tests_resolved']})
    report = {'scope': 'Post-inference grading correction; no additional model requests',
              'finding': 'The frozen production path fs included fs/tests. Copying that whole directory also copied natural or agent-edited tests into grading. This audit copies only non-test source paths and preserves the fresh stabilized trusted fs/tests tree.',
              'policy': 'Retain all original grades and traces. Use the audited python-fs grades for analysis and disclose this correction.',
              'driver_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'controls': controls, 'nested_test_baseline_hashes': baselines, 'runs': results}
    (OUTPUT / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'controls': len(controls), 'regraded_runs': len(results),
                      'outcomes_changed': sum(r['outcome_changed'] for r in results)}))


if __name__ == '__main__':
    main()
