"""Spending boundaries fail closed before more requests can be sent."""
import io
import json
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import perplexity_pilot as pilot


@pytest.fixture
def client(tmp_path, monkeypatch):
    (tmp_path/'results').mkdir();(tmp_path/'tmp').mkdir()
    monkeypatch.setattr(pilot,'ROOT',tmp_path)
    monkeypatch.setattr(pilot,'key_from_local',lambda:'test-only-placeholder')
    config=json.loads((Path(__file__).resolve().parents[1]/'configs/perplexity_pilot.json').read_text())
    return pilot.Client(config)


def test_no_request_when_cost_cannot_fit(client,monkeypatch):
    client.records=[{'charged_or_reserved_usd':4.5}]
    def forbidden(*args,**kwargs):pytest.fail('An over-budget request reached the network')
    monkeypatch.setattr(pilot.urllib.request,'urlopen',forbidden)
    with pytest.raises(pilot.BudgetStop):client.chat([{'role':'user','content':'x'}],'blocked')
    assert len(client.records)==1


def test_uncertain_charge_keeps_reservation_without_retry(client,monkeypatch):
    calls=[]
    def fail(*args,**kwargs):
        calls.append(1)
        raise urllib.error.HTTPError('https://api.perplexity.ai',503,'Unavailable',{},None)
    monkeypatch.setattr(pilot.urllib.request,'urlopen',fail)
    with pytest.raises(RuntimeError):client.chat([{'role':'user','content':'x'}],'uncertain')
    saved=json.loads(client.ledger.read_text())
    assert len(calls)==1 and saved[0]['state']=='uncertain_charge'
    assert saved[0]['charged_or_reserved_usd']==saved[0]['reserved_usd']>0
    assert 'test-only-placeholder' not in client.ledger.read_text()


def test_missing_provider_cost_stops_and_retains_reservation(client,monkeypatch):
    monkeypatch.setattr(pilot.urllib.request,'urlopen',lambda *a,**k:io.BytesIO(b'{"usage":{}}'))
    with pytest.raises(pilot.BudgetStop):client.chat([{'role':'user','content':'x'}],'missing-cost')
    saved=json.loads(client.ledger.read_text())[0]
    assert saved['state']=='unverified_cost'
    assert saved['charged_or_reserved_usd']==saved['reserved_usd']>0


def test_reported_cost_reconciles_exactly(client,monkeypatch):
    response={'id':'test-response','usage':{'cost':{'currency':'USD','total_cost':0.001}},
              'output':[{'type':'message','content':[{'type':'output_text','text':'{"action":"finish","message":"done"}'}]}]}
    monkeypatch.setattr(pilot.urllib.request,'urlopen',lambda *a,**k:io.BytesIO(json.dumps(response).encode()))
    action,_=client.chat([{'role':'user','content':'x'}],'reported')
    saved=json.loads(client.ledger.read_text())[0]
    assert action['action']=='finish' and saved['state']=='reported'
    assert saved['charged_or_reserved_usd']==0.001<saved['reserved_usd']
