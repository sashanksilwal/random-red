"""Verify every retained expanded screening trial against declared commands and hashes."""
import gzip
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VARIANTS=['natural_buggy','stabilized_buggy','natural_fixed','stabilized_fixed']


def verify(cases, selection):
    """Return verified screening statistics for the supplied immutable evidence selection."""
    assert len(cases)==len({c['id'] for c in cases})
    output=[];commands=0
    for case in cases:
        source_hashes=set()
        for variant in VARIANTS:
            folder=ROOT/'results/screening'/selection['targeted_run']/case['id']/variant
            summary=json.loads((folder/'summary.json').read_text());manifest=summary['case_manifest']
            assert summary['trials']==30 and summary['case']==case['id'] and summary['variant']==variant
            assert manifest['revision']==case['revision'] and manifest['regression']==case['regression']
            assert manifest['regression_sha256']==hashlib.sha256((ROOT/case['regression']).read_bytes()).hexdigest()
            for patch,digest in manifest['patch_sha256'].items():
                assert hashlib.sha256((ROOT/patch).read_bytes()).hexdigest()==digest
            expected_patches=list(case.get('common_patches',[]))
            if variant.startswith('stabilized'):expected_patches.append(case['stabilization_patch'])
            if variant.endswith('fixed'):expected_patches.append(case['reference_patch'])
            assert manifest['applied_patches']==expected_patches
            source_hashes.add(manifest['source_archive_sha256'])
            evidence=folder/'runs.jsonl.gz';assert hashlib.sha256(evidence.read_bytes()).hexdigest()==summary['evidence_sha256']
            phases=list(case['orders']) if case.get('orders') else ['flake'];phases+=['regression']
            records=[json.loads(l) for l in gzip.open(evidence,'rt')]
            assert {(r['trial'],r['phase']) for r in records}=={(i,p) for i in range(30) for p in phases}
            assert len(records)==30*len(phases)
            for r in records:
                assert not r['timed_out'] and r['counts']['errors']==0
                calls=[e for e in r['events'] if e['when']=='call'];outcomes=[e['outcome'] for e in calls]
                assert calls and all(o in ('passed','failed') for o in outcomes)
                if r['phase']=='regression':
                    assert r['command'][-1]=='rr_regression_test.py'
                    assert (all(o=='passed' for o in outcomes))==variant.endswith('fixed')
                    assert r['returncode']==(0 if variant.endswith('fixed') else 1)
                else:
                    expected=['passed','failed'] if variant.startswith('natural') and r['phase'] in ('flake','failing_order') else ['passed','passed']
                    assert outcomes==expected,(case['id'],variant,r['phase'],outcomes)
                    assert r['returncode']==(1 if 'failed' in expected else 0)
                    if r['phase']=='flake':
                        assert '--count=2' in r['command'] and r['command'][-1]==case['flake_node']
                    else:assert r['command'][-2:]==case['orders'][r['phase']]['nodes']
                commands+=1
        assert len(source_hashes)==1
        run=selection['broader_overrides'].get(case['id'],selection['default_broader_run'])
        folder=ROOT/'results/screening'/run/case['id']/'stabilized_fixed'
        broad=json.loads((folder/'summary.json').read_text())
        assert hashlib.sha256((folder/'runs.jsonl.gz').read_bytes()).hexdigest()==broad['evidence_sha256']
        assert broad['case_manifest']['revision']==case['revision']
        assert broad['case_manifest']['regression_sha256']==hashlib.sha256((ROOT/case['regression']).read_bytes()).hexdigest()
        for patch,digest in broad['case_manifest']['patch_sha256'].items():assert hashlib.sha256((ROOT/patch).read_bytes()).hexdigest()==digest
        counts=broad['aggregate_call_outcomes']['full-suite']
        assert counts['passed']>0 and counts['failed']==counts['errors']==0
        record=json.loads(gzip.open(folder/'runs.jsonl.gz','rt').readline());assert record['returncode']==0
        output.append({'case':case['id'],'repository':case['repository_key'],'reference_commit':case['reference_commit'],
                       'trials_per_variant':30,'broader_counts':counts,'broader_evidence':str(folder.relative_to(ROOT)),
                       'suite_scope':case.get('suite_scope','Repository suite including declared doctests and the issue regression'),
                       'source_archive_sha256':next(iter(source_hashes))})
    result={'all_checks_passed':True,'cases_validated':len(output),'repositories':len({c['repository'] for c in output}),
            'pytest_commands':commands,'scope':'Controlled reproduction and patch separation, not agent performance',
            'cases':output,'warning':'Trials repeat fixed contextual sequences; tasks within a project share mechanisms.'}
    return result


def main():
    cases=json.loads((ROOT/'screening/expanded_candidates.json').read_text())
    assert len(cases)==20
    selection=json.loads((ROOT/'screening/expanded_evidence_selection.json').read_text())
    result=verify(cases,selection)
    (ROOT/'results/expanded_screening_summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))


if __name__=='__main__':main()
