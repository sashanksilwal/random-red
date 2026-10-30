"""Verify paid evidence, grader controls, request costs, and planned-run coverage."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from summarize_local_pilot import verify_grade

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'results/perplexity_pilot/paid-pilot-01'


def read(path):return json.loads(path.read_text())


def main():
    metadata=read(RUN/'metadata.json');config=metadata['config']
    assert config==read(ROOT/'configs/perplexity_pilot.json')
    for filename,key in [('perplexity_pilot.py','driver_sha256'),('local_pilot.py','shared_driver_sha256')]:
        assert hashlib.sha256((ROOT/'scripts'/filename).read_bytes()).hexdigest()==metadata[key]
    ledger=read(ROOT/'results/perplexity_budget.json')
    assert all(r['state']=='reported' for r in ledger), 'Uncertain charges need separate review'
    assert sum(r['charged_or_reserved_usd'] for r in ledger)<=config['operational_budget_usd']<config['authorized_budget_usd']
    ledger_by_label={r['label']:r for r in ledger};assert len(ledger_by_label)==len(ledger)
    controls=read(RUN/'evaluator_controls.json');assert len(controls)==4
    for control in controls:
        assert verify_grade(RUN/('control-'+control['case']+'-'+control['variant']),control['grade'])==control['expected_resolved']
    summaries=read(RUN/'summary.json')['results'];assert len(summaries)==len(metadata['schedule'])==8
    grouped=defaultdict(list);used_labels=set();rows=[]
    for summary,scheduled in zip(summaries,metadata['schedule']):
        assert all(summary[k]==scheduled[k] for k in ['case','condition','repetition'])
        folder=RUN/summary['name'];assert read(folder/'summary.json')==summary
        trace=[json.loads(l) for l in (folder/'trajectory.jsonl').read_text().splitlines()]
        assert len(trace)+1==summary['actions_including_initial_test']<=config['max_actions']
        initial=read(folder/'initial_feedback.json')
        assert initial['returncode']==summary['initial_test_returncode']==(0 if summary['condition']=='stabilized_buggy' else 1)
        costs=[]
        for index,record in enumerate(trace):
            assert record['step']==index
            response=record['model_response'];assert response['model']==config['model']
            text=''.join(p.get('text','') for i in response['output'] if i['type']=='message' for p in i['content'] if p['type']=='output_text')
            assert json.loads(text)==record['action']
            label=summary['name']+f'-step{index}';used_labels.add(label)
            entry=ledger_by_label[label]
            assert response['id']==entry['response_id']
            assert response['usage']==entry['usage']
            assert entry['charged_or_reserved_usd']==response['usage']['cost']['total_cost']<=entry['reserved_usd']
            costs.append(entry['charged_or_reserved_usd'])
        for relative in summary['changed_production_files']:
            candidate=folder/'candidate'/relative
            assert candidate.resolve().is_relative_to((folder/'candidate/ljson').resolve())
            assert hashlib.sha256(candidate.read_bytes()).hexdigest()==summary['grade']['production_hashes'][relative]
        resolved=verify_grade(folder/'grading',summary['grade'])
        row={'case':summary['case'],'condition':summary['condition'],'repetition':summary['repetition'],
             'resolved':resolved,'actions':summary['actions_including_initial_test'],'termination':summary['termination'],
             'completion_statement':summary['finish_message'] is not None,'cost_usd':sum(costs)}
        rows.append(row);grouped[(summary['case'],summary['condition'])].append(row)
    assert used_labels==set(ledger_by_label), 'Every charged request must appear in a retained trace'
    aggregate=[{'case':key[0],'condition':key[1],'runs':len(values),'resolved':sum(v['resolved'] for v in values),
                'actions':[v['actions'] for v in values]} for key,values in sorted(grouped.items())]
    result={'verified':True,'scope':config['scope'],'trajectories':len(rows),'requests':len(ledger),
            'cost_usd':sum(r['charged_or_reserved_usd'] for r in ledger),'aggregate':aggregate,'runs':rows}
    (ROOT/'results/perplexity_pilot_summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='runs'},indent=2))


if __name__=='__main__':main()
