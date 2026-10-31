"""Record actual broad-suite collection separately from the frozen screening summary."""
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    screening = json.loads((ROOT / 'results/expanded_screening_summary.json').read_text())
    rows = []
    for case in screening['cases']:
        path = ROOT / case['broader_evidence'] / 'runs.jsonl.gz'
        record = json.loads(gzip.open(path, 'rt').readline())
        calls = [e for e in record['events'] if e['when'] == 'call']
        issue = [e['nodeid'] for e in calls if e['nodeid'].startswith('rr_regression_test.py::')]
        skipped = [e for e in record['events'] if e['outcome'] == 'skipped']
        rows.append({'case': case['case'], 'evidence': str(path.relative_to(ROOT)),
                     'evidence_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                     'issue_ids_in_broad_profile': issue, 'issue_collected_in_broad_profile': bool(issue),
                     'skipped_or_xfailed_events': skipped})
    result = {'note': 'The frozen screening summary default suite_scope describes intended scope. Actual '
              'repository collection can omit the root-level issue file, as recorded below. The separate '
              'targeted regression phase always invokes that file explicitly. The expanded paid grader '
              'also invokes issue tests explicitly and runs the repository suite separately.', 'cases': rows}
    (ROOT / 'results/expanded_collection_review.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'broader_profiles': len(rows), 'issue_auto_collected': sum(r['issue_collected_in_broad_profile'] for r in rows)}))


if __name__ == '__main__':
    main()
