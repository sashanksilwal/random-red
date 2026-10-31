"""Expanded experiment authorization has its own fail-closed spending ledger."""
import io
import json
import sys
from pathlib import Path

import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import expanded_pilot as pilot


def make_client(tmp_path,monkeypatch):
    (tmp_path/'tmp').mkdir();(tmp_path/'results').mkdir()
    monkeypatch.setattr(pilot,'ROOT',tmp_path)
    monkeypatch.setattr(pilot,'key_from_local',lambda:'test-placeholder')
    config=json.loads((Path(__file__).resolve().parents[1]/'configs/expanded_pilot.json').read_text())
    return pilot.Client(config)


def test_new_scope_cannot_send_an_over_budget_request(tmp_path,monkeypatch):
    client=make_client(tmp_path,monkeypatch)
    client.records=[{'charged_or_reserved_usd':6.5}]
    monkeypatch.setattr(pilot.urllib.request,'urlopen',lambda *a,**k:pytest.fail('Over-budget network request'))
    with pytest.raises(pilot.BudgetStop):client.chat([{'role':'user','content':'hello'}],'blocked')
    assert client.path.name=='expanded_budget.json'
    assert len(client.records)==1


def test_nonfinite_charge_stops_with_reservation_intact(tmp_path,monkeypatch):
    client=make_client(tmp_path,monkeypatch)
    response={'usage':{'cost':{'currency':'USD','total_cost':float('nan')}}}
    monkeypatch.setattr(pilot.urllib.request,'urlopen',lambda *a,**k:io.BytesIO(json.dumps(response).encode()))
    with pytest.raises(pilot.BudgetStop):client.chat([{'role':'user','content':'hello'}],'invalid-cost')
    r=json.loads(client.path.read_text())[0]
    assert r['state']=='unverified_cost'
    assert r['charged_or_reserved_usd']==r['reserved_usd']>0
    assert 'test-placeholder' not in client.path.read_text()
