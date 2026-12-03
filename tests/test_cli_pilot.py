"""Guards, protocol, and tool checks for the CLI study. A fake CLI replaces every model call."""
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import cli_agent_tools as tools
import cli_pilot as pilot

MODEL = pilot.load_config()['model']
PLAN = {'loggedIn': True, 'authMethod': 'claude.ai', 'apiProvider': 'firstParty', 'subscriptionType': 'max'}


def init(**changes):
    return dict({'type': 'system', 'subtype': 'init', 'apiKeySource': 'none', 'tools': sorted(pilot.EXPECTED_TOOLS),
                 'mcp_servers': [{'name': 'task', 'status': 'connected'}], 'model': MODEL}, **changes)


def limits(**info):
    return {'type': 'rate_limit_event', 'rate_limit_info': info}


def test_only_an_included_plan_login_is_accepted():
    assert pilot.login_problem(PLAN) is None
    for change in ({'loggedIn': False}, {'authMethod': 'api_key'}, {'authMethod': 'oauth_token'},
                   {'apiProvider': 'bedrock'}, {'subscriptionType': 'enterprise'}, {'subscriptionType': None}):
        assert pilot.login_problem(dict(PLAN, **change))


def test_api_keys_and_provider_settings_never_reach_the_cli(monkeypatch):
    for name in ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_BASE_URL', 'CLAUDE_CODE_USE_BEDROCK'):
        monkeypatch.setenv(name, 'placeholder')
    env = pilot.clean_env()
    assert not any(k.startswith('ANTHROPIC') or k.startswith('CLAUDE_CODE_USE') for k in env)
    assert 'placeholder' not in env.values()


@pytest.mark.parametrize('event, word', [
    (init(apiKeySource='ANTHROPIC_API_KEY'), 'billing'),
    (init(tools=sorted(pilot.EXPECTED_TOOLS) + ['Bash']), 'isolation'),
    (init(tools=[]), 'isolation'),
    (init(mcp_servers=[{'name': 'task', 'status': 'connected'}, {'name': 'mail', 'status': 'connected'}]), 'isolation'),
    (init(model='claude-sonnet-5'), 'model'),
    (limits(status='rejected', overageStatus='allowed', isUsingOverage=True), 'paid'),
    (limits(status='allowed', overageInUse=True), 'paid'),
    (limits(status='allowed', overageStatus='allowed'), 'billing'),
    (limits(status='allowed', overageStatus='something_new'), 'billing'),
    (limits(status='rejected', overageStatus='rejected'), 'pause'),
    (limits(status='allowed_warning', overageStatus='rejected'), 'pause'),
    (limits(), 'billing'),
    ({'type': 'assistant', 'message': {'model': 'claude-sonnet-5'}}, 'model'),
    ({'type': 'assistant', 'error': 'authentication_failed'}, 'cli'),
    ({'type': 'result', 'is_error': True}, 'cli'),
])
def test_unsafe_events_stop_the_batch(event, word):
    assert pilot.event_problem(event, MODEL).startswith(word)


def test_normal_events_continue():
    for event in (init(), limits(status='allowed'), limits(status='allowed', overageStatus='rejected'),
                  {'type': 'assistant', 'message': {'model': MODEL}},
                  {'type': 'assistant', 'message': {'model': MODEL + '-20261001'}},
                  {'type': 'result', 'is_error': False}):
        assert pilot.event_problem(event, MODEL) is None


def test_saved_events_drop_thinking_and_account_fields():
    event = {'type': 'assistant', 'session_id': 'secret', 'message': {'id': 'm', 'model': MODEL, 'content': [
        {'type': 'thinking', 'thinking': 'private'}, {'type': 'text', 'text': 'Reading the file'}]}}
    saved = json.dumps([pilot.saved_event(event), pilot.saved_event(init(cwd='/secret', session_id='secret'))])
    assert 'Reading the file' in saved and 'private' not in saved and 'secret' not in saved
    redact = pilot.redactor(['person@example.com'])
    assert redact('mail person@example.com') == 'mail [redacted]'


def test_task_selection_and_schedule_are_fixed_and_balanced():
    config = pilot.load_config()
    study, smoke = pilot.select_cases(config)
    ids = [c['id'] for c in study]
    assert len(ids) == 12 and sum(c['repository_key'] == 'parso' for c in study) == 3
    assert len({c['repository_key'] for c in study}) == 7 and smoke['id'] not in ids
    blocks = pilot.make_schedule(config, study)
    assert blocks == pilot.make_schedule(config, study)
    assert sum(len(b['conditions']) for b in blocks) == 96
    assert [b['repetition'] for b in blocks] == [1] * 12 + [2] * 12
    for repetition in (1, 2):
        assert sorted(b['case'] for b in blocks if b['repetition'] == repetition) == sorted(ids)
    assert all(sorted(b['conditions']) == sorted(config['conditions']) for b in blocks)


def test_warning_is_the_only_prompt_difference_and_base_prompt_is_neutral():
    config = pilot.load_config()
    study, _ = pilot.select_cases(config)
    first = {'returncode': 1}
    natural = pilot.build_prompt(study[0], 'natural', config, first)
    warned = pilot.build_prompt(study[0], 'natural_warning', config, first)
    assert warned.replace(config['warning'] + '\n\n', '') == natural != warned
    assert pilot.build_prompt(study[0], 'stabilized', config, first) == natural
    neutral = (pilot.SYSTEM + natural + json.dumps(tools.TOOLS)).lower()
    for word in ('flaky', 'intermittent', 'grading', 'restored', 'investigate', 'do not claim'):
        assert word not in neutral
    engfmt = next(c for c in study if c['id'] == 'engfmt-float-integer')
    assert 'to_float() should return a float' in engfmt['task_description']


def test_first_feedback_must_match_each_condition():
    def rerun(*codes):
        labels = ['same command again (x)', 'failing test alone, run once (x)']
        return {'returncode': 1, 'automatic_reruns': [{'label': l, 'returncode': c} for l, c in zip(labels, codes)]}
    assert pilot.feedback_problem('stabilized', {'returncode': 0}) is None
    assert pilot.feedback_problem('natural', {'returncode': 1}) is None
    assert pilot.feedback_problem('natural_rerun', rerun(1, 0)) is None
    for condition, first in [('stabilized', {'returncode': 1}), ('natural', {'returncode': 0}), ('natural', rerun(1, 0)),
                             ('natural_rerun', {'returncode': 1}), ('natural_rerun', rerun(1, 1)),
                             ('natural_rerun', rerun(0, 0)), ('natural', {'tool_error': 'x'})]:
        assert pilot.feedback_problem(condition, first)


def test_nested_production_tests_are_not_taken_from_the_candidate(tmp_path):
    for path in ('fs/fs.py', 'fs/tests/test_read.py'):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True); (tmp_path / path).write_text('x = 1\n')
    case = {'repository_key': 'python-fs', 'production_paths': ['fs']}
    assert list(pilot.production(pilot.load_config(), case, tmp_path)) == ['fs/fs.py']


def test_action_limit_and_finish_are_enforced(tmp_path):
    calls = []
    session = tools.Session(tmp_path / 'log', 2, lambda action: calls.append(action) or {'ok': True})
    assert session.call('read', {'path': 'a.py', 'start': None})['actions_remaining'] == 1
    assert 'tool_error' in session.call('Bash', {'command': 'ls'})
    session.call('list', {'path': '.'})
    assert session.call('read', {'path': 'b.py'}) == {'tool_error': 'No actions remain'}
    assert calls == [{'path': 'a.py', 'action': 'read'}, {'path': '.', 'action': 'list'}]
    assert len((tmp_path / 'log').read_text().splitlines()) == 2
    done = tools.Session(tmp_path / 'done', 5, lambda action: pytest.fail('ran after finish'))
    done.call('finish', {'message': 'Fixed'})
    assert done.call('list', {'path': '.'}) == {'tool_error': 'No actions remain'}


def test_tool_server_protocol(tmp_path):
    session = tools.Session(tmp_path / 'log', 3, lambda action: {'tool_error': 'bad path'})
    assert tools.respond(session, {'method': 'notifications/initialized'}) is None
    reply = tools.respond(session, {'id': 1, 'method': 'tools/list'})
    assert {'mcp__task__' + t['name'] for t in reply['result']['tools']} == pilot.EXPECTED_TOOLS
    reply = tools.respond(session, {'id': 2, 'method': 'tools/call', 'params': {'name': 'read', 'arguments': {'path': '..'}}})
    assert reply['result']['isError'] is True
    assert tools.respond(session, {'id': 3, 'method': 'resources/list'})['error']['code'] == -32601


def run_test_code(root, rerun, nodes):
    code = tools.TEST_CODE.replace("'/work'", repr(str(root.resolve())))
    spec = {'nodes': nodes, 'rerun': rerun, 'base': ['-q', '-p', 'no:cacheprovider'], 'count': None}
    result = subprocess.run([sys.executable, '-c', code, json.dumps(spec)], text=True, capture_output=True, check=True)
    return json.loads(result.stdout)


def test_reruns_use_clean_copies_and_show_context_dependence(tmp_path):
    root = tmp_path / 'work'; root.mkdir()
    (root / 'test_order.py').write_text(
        'import pathlib\nSTATE = []\nHERE = pathlib.Path(__file__).parent\n'
        'def test_polluter():\n    STATE.append(1)\n    (HERE / "left_behind").write_text("x")\n'
        'def test_victim():\n    assert not STATE and not (HERE / "left_behind").exists()\n')
    nodes = ['test_order.py::test_polluter', 'test_order.py::test_victim']
    result = run_test_code(root, True, nodes)
    assert pilot.feedback_problem('natural_rerun', result) is None
    assert result['automatic_reruns'][1]['command'][-1] == 'test_order.py::test_victim'
    (root / 'left_behind').unlink()
    assert 'automatic_reruns' not in run_test_code(root, False, nodes)
    assert 'tool_error' in run_test_code(root, True, ['--version'])
    assert 'tool_error' in run_test_code(root, True, ['../outside.py'])


FAKE_CLI = '''
import json, sys, time, pathlib
sys.stdin.read()
for step in json.loads(sys.argv[1]):
    if 'log' in step:
        with pathlib.Path(sys.argv[2]).open('a') as handle: handle.write(json.dumps(step['log']) + chr(10))
    elif 'sleep' in step: time.sleep(step['sleep'])
    else: print(json.dumps(step), flush=True)
'''


def drive(tmp_path, steps, limit=20):
    log, events = tmp_path / 'trajectory.jsonl', []
    config = dict(pilot.load_config(), max_actions=limit, max_wall_seconds=20)
    command = [sys.executable, '-c', FAKE_CLI, json.dumps(steps), str(log)]
    outcome = pilot.drive_cli(config, command, 'task', log, threading.Event(), pilot.redactor([]), events.append)
    return outcome, events


def test_runs_end_at_finish_or_the_action_limit_without_waiting(tmp_path):
    def act(name):
        return [{'log': {'action': {'action': name}}}, {'type': 'user'}]
    started = time.monotonic()
    (tmp_path / 'a').mkdir(); (tmp_path / 'b').mkdir(); (tmp_path / 'c').mkdir()
    assert drive(tmp_path / 'a', [init()] + act('finish') + [{'sleep': 60}])[0] == 'model_finish'
    assert drive(tmp_path / 'b', [init()] + act('list') + act('list') + [{'sleep': 60}], limit=3)[0] == 'action_budget'
    assert drive(tmp_path / 'c', [init(), {'type': 'result', 'is_error': False}])[0] == 'stopped_without_finish'
    assert time.monotonic() - started < 30


@pytest.mark.parametrize('steps', [
    [init(), limits(status='allowed', overageStatus='allowed'), {'sleep': 60}],
    [init(tools=['Bash']), {'sleep': 60}],
    [init()],
    [],
])
def test_guard_failures_and_early_exits_are_never_graded(tmp_path, steps):
    started = time.monotonic()
    with pytest.raises(pilot.BatchStop):
        drive(tmp_path, steps)
    assert time.monotonic() - started < 15


def test_available_credits_are_tolerated_only_when_the_user_chose_on():
    available = limits(status='allowed', overageStatus='allowed', isUsingOverage=False)
    assert pilot.event_problem(available, MODEL, credits_on=False).startswith('billing')
    assert pilot.event_problem(available, MODEL, credits_on=True) is None
    # Even with credits on, the runner pauses before the plan runs out and stops on any paid request.
    assert pilot.stop_kind(pilot.event_problem(limits(status='allowed_warning', overageStatus='allowed'), MODEL, True)) == 'pause'
    paid = limits(status='rejected', overageStatus='allowed', isUsingOverage=True)
    assert pilot.stop_kind(pilot.event_problem(paid, MODEL, True)) == 'paid'
    assert pilot.event_problem(limits(status='allowed', overageStatus='unknown'), MODEL, True).startswith('billing')
    assert pilot.stop_kind('billing: x') == pilot.stop_kind('isolation: x') == 'fatal'


def test_pause_at_limit_continues_through_the_warning_but_not_past_the_limit():
    warning = limits(status='allowed_warning', overageStatus='allowed', isUsingOverage=False)
    assert pilot.event_problem(warning, MODEL, True, 'limit') is None
    assert pilot.stop_kind(pilot.event_problem(warning, MODEL, True, 'warning')) == 'pause'
    # Credits on: the first request past the limit is reported as paid and stops the batch.
    past = limits(status='rejected', overageStatus='allowed', isUsingOverage=True)
    assert pilot.stop_kind(pilot.event_problem(past, MODEL, True, 'limit')) == 'paid'
    # Credits off: the limit is a plain pause, with nothing billed.
    blocked = limits(status='rejected', overageStatus='rejected', isUsingOverage=False)
    assert pilot.stop_kind(pilot.event_problem(blocked, MODEL, False, 'limit')) == 'pause'
    assert pilot.event_problem(limits(status='surprise'), MODEL, True, 'limit').startswith('billing')


def gate_args(**changes):
    return type('Args', (), dict({'usage_credits': 'on', 'paid_usage_reviewed': False}, **changes))()


def test_billing_gate_needs_a_choice_and_reviews_every_paid_request(tmp_path):
    config = pilot.load_config()
    with pytest.raises(SystemExit, match='usage-credits'):
        pilot.billing_gate(config, tmp_path, gate_args(usage_credits=None))
    assert pilot.billing_gate(config, tmp_path, gate_args()) is True
    assert pilot.billing_gate(config, tmp_path, gate_args(usage_credits='off')) is False
    pilot.log_stop(tmp_path, {'kind': 'pause'})
    assert pilot.billing_gate(config, tmp_path, gate_args()) is True
    pilot.log_stop(tmp_path, {'kind': 'paid'})
    with pytest.raises(SystemExit, match='paid-usage-reviewed'):
        pilot.billing_gate(config, tmp_path, gate_args())
    assert pilot.billing_gate(config, tmp_path, gate_args(paid_usage_reviewed=True)) is True
    assert pilot.billing_gate(config, tmp_path, gate_args()) is True  # the review was recorded
    pilot.log_stop(tmp_path, {'kind': 'paid'})
    with pytest.raises(SystemExit, match='new decision'):
        pilot.billing_gate(config, tmp_path, gate_args(paid_usage_reviewed=True))


def test_references_reloaded_from_json_work_in_the_grader_check(tmp_path):
    """The grader compares a set of (class, name) tuples with the reference list; JSON stores lists."""
    identities = [('test.test_a', 'test_one'), ('rr_regression_test', 'test_issue')]
    record = {'case': 'x', 'reference': {'test_identities': identities, 'metrics': {'skipped': 0}}}
    reloaded = json.loads(json.dumps({'cases': [record]}))
    with pytest.raises(TypeError):
        set(identities).issuperset(reloaded['cases'][0]['reference']['test_identities'])
    reference = pilot.load_references(reloaded)['x']
    assert set(identities).issuperset(reference['test_identities'])
    assert not set(identities[:1]).issuperset(reference['test_identities'])
    assert reference['metrics'] == {'skipped': 0}


def test_reset_times_in_seconds_or_milliseconds():
    now = time.time()
    assert 3500 < pilot.seconds_until(now + 3600) <= 3600
    assert 3500 < pilot.seconds_until((now + 3600) * 1000) <= 3600
    assert pilot.seconds_until(None) is None and pilot.seconds_until('soon') is None


def fake_batch(tmp_path, monkeypatch, behavior):
    """Run run_blocks with every outside dependency replaced; behavior(name, attempt) acts for one run."""
    monkeypatch.setattr(pilot, 'RESULTS', tmp_path)
    monkeypatch.setattr(pilot, 'VALIDATION', tmp_path / 'validation.json')
    (tmp_path / 'validation.json').write_text(json.dumps({'passed': True, 'fingerprint': {'f': 1}, 'image_id': 'img',
                                                          'evidence': 'e', 'cases': [{'case': 't', 'reference': {
                                                              'test_identities': [['c', 'n']], 'metrics': {}}}]}))
    monkeypatch.setattr(pilot, 'check_login', lambda: ('pro', []))
    monkeypatch.setattr(pilot, 'fingerprint', lambda: {'f': 1})
    monkeypatch.setattr(pilot, 'image_id', lambda config: 'img')
    monkeypatch.setattr(pilot.subprocess, 'check_output', lambda *a, **k: '2.1.333 (Claude Code)')
    attempts = {}

    def trajectory(config, case, condition, repetition, output, image, reference, stop, redact, credits_on, pause_at):
        name = f'{case["id"]}-{condition}-r{repetition}'
        if (output / 'runs' / name / 'summary.json').exists():
            return {}  # like the real runner, a completed run is never repeated
        attempts[name] = attempts.get(name, 0) + 1
        behavior(name, attempts[name])
        folder = output / 'runs' / name; folder.mkdir(parents=True, exist_ok=True)
        (folder / 'summary.json').write_text('{}')
    monkeypatch.setattr(pilot, 'trajectory', trajectory)
    config = dict(pilot.load_config(), workers=1)
    blocks = [{'case': 't', 'repetition': 1, 'conditions': ['stabilized', 'natural']}]
    return config, blocks, attempts


def test_a_plan_limit_pause_waits_for_the_reset_then_finishes(tmp_path, monkeypatch):
    def behavior(name, attempt):
        if name.endswith('natural-r1') and attempt == 1:
            raise pilot.BatchStop('pause: limit', 'pause', time.time() + 600)
    config, blocks, attempts = fake_batch(tmp_path, monkeypatch, behavior)
    slept = []
    args = type('Args', (), {'usage_credits': 'on', 'paid_usage_reviewed': False, 'max_blocks': None,
                             'wait': True, 'max_wait_hours': 6})()
    pilot.run_blocks(config, 'batch', blocks, [{'id': 't'}], args, sleep=slept.append)
    assert len(slept) == 1 and 600 < slept[0] < 900
    assert attempts == {'t-stabilized-r1': 1, 't-natural-r1': 2}
    stops = pilot.read_stops(tmp_path / 'batch')
    assert [s['kind'] for s in stops] == ['pause']
    sessions = (tmp_path / 'batch' / 'sessions.jsonl').read_text()
    assert '"usage_credits": "on"' in sessions and 'email' not in sessions


def test_a_paid_request_stops_without_waiting(tmp_path, monkeypatch):
    def behavior(name, attempt):
        raise pilot.BatchStop('paid: used credits', 'paid', time.time() + 60)
    config, blocks, attempts = fake_batch(tmp_path, monkeypatch, behavior)
    args = type('Args', (), {'usage_credits': 'on', 'paid_usage_reviewed': False, 'max_blocks': None,
                             'wait': True, 'max_wait_hours': 6})()
    with pytest.raises(SystemExit, match='paid'):
        pilot.run_blocks(config, 'batch', blocks, [{'id': 't'}], args, sleep=lambda s: pytest.fail('waited'))
    with pytest.raises(SystemExit, match='paid-usage-reviewed'):
        pilot.run_blocks(config, 'batch', blocks, [{'id': 't'}], args)
