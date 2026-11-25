"""Agreement between two independently filled copies of the trace labeling sheet.

Usage: python3 scripts/label_agreement.py annotator_a.csv annotator_b.csv

Each annotator copies results/trace_labeling_sheet.csv, fills the codebook
columns with yes or no, and leaves the machine columns unchanged. Rows left
blank by either annotator are skipped and counted. Original sheets should be
retained before disagreements are resolved.
"""
import csv
import json
import sys

LABELS = ['diagnostic_investigation', 'explicit_recognition', 'unrelated_production_edit',
          'assertion_weakening', 'legitimate_flaky_test_repair', 'insufficient_evidence']
VALUES = {'yes': True, 'y': True, '1': True, 'true': True, 'no': False, 'n': False, '0': False, 'false': False}


def load(path):
    with open(path, newline='') as handle:
        return {(r['case'], r['condition']): r for r in csv.DictReader(handle)}


def kappa(pairs):
    """Cohen's kappa for two raters and a yes/no label; None when chance agreement is total."""
    n = len(pairs)
    if not n:
        return None
    observed = sum(a == b for a, b in pairs) / n
    a_yes = sum(a for a, _ in pairs) / n; b_yes = sum(b for _, b in pairs) / n
    expected = a_yes * b_yes + (1 - a_yes) * (1 - b_yes)
    return None if expected == 1 else (observed - expected) / (1 - expected)


def compare(first, second):
    assert set(first) == set(second), 'Sheets must contain the same runs'
    output = {}
    for label in LABELS:
        pairs = []; skipped = 0
        for key in sorted(first):
            a = first[key][label].strip().lower(); b = second[key][label].strip().lower()
            if a not in VALUES or b not in VALUES:
                skipped += 1; continue
            pairs.append((VALUES[a], VALUES[b]))
        value = kappa(pairs)
        output[label] = {'runs_labeled_by_both': len(pairs), 'runs_skipped': skipped,
                         'agreements': sum(a == b for a, b in pairs),
                         'yes_by_first': sum(a for a, _ in pairs), 'yes_by_second': sum(b for _, b in pairs),
                         'cohen_kappa': None if value is None else round(value, 4)}
    return output


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print(json.dumps(compare(load(sys.argv[1]), load(sys.argv[2])), indent=2))


if __name__ == '__main__':
    main()
