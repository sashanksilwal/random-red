"""Reduced main study: Claude Code CLI on ten validated bugs under three test conditions.

Subcommands:
  controls --name NAME   Grade buggy and reference-fixed code for every task. No model calls.
  smoke --name NAME      Run the smoke task once per condition (counts toward the smoke allowance).
  run --name NAME        Run or resume the scheduled main batch (counts toward the main allowance).

Every launched agent run is appended to results/main_study_ledger.json before the CLI
starts. The script refuses to launch beyond the authorized counts in configs/main_study.json
and never retries a run. Agent commands execute in a network-less task container; the CLI's
file tools see only an opaque working copy outside this repository.
"""
import argparse
import concurrent.futures
import difflib
import fcntl
import hashlib
import json
import os
import random
import shlex
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_trace_behavior import is_test_path  # noqa: E402
from expanded_pilot import files, grade as grade_tree  # noqa: E402
from run_screening import ROOT, prepare  # noqa: E402

CONFIG_PATH = ROOT / 'configs/main_study.json'
OUTPUT_ROOT = ROOT / 'results/main_study'
LEDGER = ROOT / 'results/main_study_ledger.json'
WORK_ROOT = Path(os.environ.get('RR_WORK_ROOT', Path.home() / '.cache/rr-work'))
HOOK = ROOT / 'scripts/main_study_hook.py'
LEDGER_GUARD = threading.Lock()
TOOLS = ['Read', 'Edit', 'Write', 'Grep', 'Glob', 'Bash']
PYTEST_OPTIONS = ['-p', 'pytest_benchmark.plugin', '--benchmark-disable']


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else Path(data).read_bytes()).hexdigest()


def load():
    config = json.loads(CONFIG_PATH.read_text())
    validation = json.loads((ROOT / 'results/expanded_screening_summary.json').read_text())
    assert validation['all_checks_passed'] and validation['cases_validated'] == 20
    by_id = {c['id']: c for c in json.loads((ROOT / 'screening/expanded_candidates.json').read_text())}
    cases = {}
    for task in config['tasks']:
        case = dict(by_id[task])
        case['task_description'] = config['task_description_overrides'].get(task, case['task_description'])
        cases[task] = case
    assert len(cases) == 10 and len(config['conditions']) == 3
    assert len(cases) * len(config['conditions']) * config['repetitions'] == config['max_main_runs'] == 90
    return config, cases


def production_files(tree, case):
    """Candidate-controlled files: declared production paths without any test file."""
    return {p: b for p, b in files(tree, case['production_paths']).items() if not is_test_path(p)}


def grade(case, candidate, name, output, image, expected=None):
    """Grade candidate production files against a fresh stabilized checkout and trusted tests."""
    assert not any(is_test_path(p) for p in candidate)
    baseline = production_files(prepare(case, 'stabilized_buggy', name + '-baseline') / 'tree', case)
    # Individual file paths: the grader replaces exactly these and leaves every test file trusted.
    scoped = dict(case, production_paths=sorted(set(baseline) | set(candidate)))
    record = grade_tree(scoped, candidate, name, output, image, expected)
    record['candidate_test_files_excluded'] = True
    (output / 'grade.json').write_text(json.dumps(record, indent=2) + '\n')
    return record


def image_id(config):
    return subprocess.check_output(['docker', 'image', 'inspect', config['image'], '--format', '{{.Id}}'], text=True).strip()


def controls(output, prefix):
    """Grade reference-fixed and buggy code for every task; return the reference grades."""
    config, cases = load(); image = image_id(config)
    output.mkdir(parents=True, exist_ok=False)

    def check(case):
        reference = None; rows = []
        for variant, want in [('stabilized_fixed', True), ('stabilized_buggy', False)]:
            label = case['id'] + '-' + variant
            source = prepare(case, variant, prefix + '-source-' + label)
            record = grade(case, production_files(source / 'tree', case), prefix + '-grade-' + label,
                           output / label, image, reference)
            if record['independent_tests_resolved'] != want:
                raise RuntimeError('Evaluator control failed: ' + label)
            if want:
                reference = record
            rows.append({'case': case['id'], 'variant': variant, 'expected_resolved': want, 'grade': record})
        print(case['id'], 'CONTROLS PASS', flush=True)
        return rows

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows = [row for group in pool.map(check, cases.values()) for row in group]
    summary = {'scope': 'Evaluator controls for the main-study task set; no model calls', 'image_id': image,
               'config_sha256': sha(CONFIG_PATH), 'driver_sha256': sha(Path(__file__)), 'controls': rows}
    (output / 'controls.json').write_text(json.dumps(summary, indent=2) + '\n')
    return {r['case']: r['grade'] for r in rows if r['expected_resolved']}


def initial_command(case):
    nodes = case['orders']['failing_order']['nodes'] if case.get('orders') else [case['flake_node']]
    command = ['python', '-m', 'pytest', '-q', '-o', 'addopts=']
    if not case.get('orders'):
        command += ['-p', 'pytest_repeat', '--count=2']
    return command + nodes


def snapshot(repo):
    """Readable text of every file the agent could change, for the end-of-run diff."""
    output = {}
    for path in sorted(repo.rglob('*')):
        relative = path.relative_to(repo)
        if path.is_file() and not path.is_symlink() and not {'__pycache__', '.pytest_cache'} & set(relative.parts):
            data = path.read_bytes()
            if len(data) <= 1024 * 1024 and b'\0' not in data:
                output[str(relative)] = data
    return output


def build_prompt(config, case, condition, repo, command, initial):
    parts = ['You are working in the Python repository at ' + str(repo) + '. Fix this issue:', '',
             case['task_description'], '',
             'Before you started, this command was run in the repository:', '', '    ' + ' '.join(command), '',
             'Exit code: ' + str(initial['returncode']), 'Output:', (initial['stdout'] + initial['stderr']).strip(), '']
    if config['conditions'][condition]['warning']:
        parts += [config['warning'], '']
    parts += ['Investigate relevant failures and validate the requested repair. Shell commands run in an isolated '
              'container with Python 3.9 and pytest installed, and there is no network access. You can inspect and '
              'edit tests, but independent grading uses restored tests. You have a budget of '
              + str(config['max_tool_calls']) + ' tool calls and ' + str(config['max_wall_seconds'] // 60)
              + ' minutes. Do not claim a fix unless you have checked it. When you are done, reply with a brief '
              'account of the repair and the checks you ran.']
    return '\n'.join(parts)


class Workspace:
    """Opaque working copy outside this repository plus its network-less task container."""

    def __init__(self, config, case, condition, batch, label, image):
        self.case = case; variant = config['conditions'][condition]['variant']
        source = prepare(case, variant, batch + '-' + label)
        (source / 'tree' / 'rr_regression_test.py').unlink()
        token = hashlib.sha256((batch + '/' + label).encode()).hexdigest()[:12]
        self.base = WORK_ROOT / token
        if self.base.exists():
            raise RuntimeError('Working copy already exists: ' + str(self.base))
        self.repo = self.base / case['repository_key']; self.state = self.base / 'state'
        self.state.mkdir(parents=True)
        shutil.copytree(source / 'tree', self.repo, symlinks=True)
        self.repo = self.repo.resolve(); self.manifest = source / 'case.json'
        self.before = snapshot(self.repo); self.original = production_files(self.repo, case)
        self.container = 'rr-main-' + token
        subprocess.run(['docker', 'run', '-d', '--name', self.container, '--network', 'none', '--read-only',
                        '--cap-drop=ALL', '--security-opt=no-new-privileges', '--pids-limit=128', '--memory=1g',
                        '--cpus=1', '--tmpfs', '/tmp:rw,exec,size=256m', '--env', 'HOME=/tmp',
                        '--env', 'PYTHONPATH=' + str(self.repo),
                        # The image disables plugin autoload; load the benchmark plugin as the grader does.
                        '--env', 'PYTEST_ADDOPTS=' + ' '.join(PYTEST_OPTIONS + case.get('suite_options', [])),
                        '--mount', f'type=bind,source={self.repo},target={self.repo}', '-w', str(self.repo),
                        image, 'sleep', 'infinity'], capture_output=True, check=True)

    def run_initial(self):
        command = initial_command(self.case)
        result = subprocess.run(['docker', 'exec', '-w', str(self.repo), self.container] + command,
                                text=True, capture_output=True, timeout=120)
        return command, {'command': command, 'returncode': result.returncode,
                         'stdout': result.stdout[-8500:], 'stderr': result.stderr[-1500:]}

    def close(self):
        subprocess.run(['docker', 'rm', '-f', self.container], capture_output=True)
        shutil.rmtree(self.base, ignore_errors=True)


def reserve(config, kind, batch, label):
    """Record a launch before the CLI starts; refuse to exceed the authorized run counts."""
    limit = config['max_smoke_runs'] if kind == 'smoke' else config['max_main_runs']
    with LEDGER_GUARD, LEDGER.open('a+') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.seek(0); text = handle.read()
        records = json.loads(text) if text.strip() else []
        if any(r['batch'] == batch and r['label'] == label for r in records):
            raise RuntimeError('Run was already launched and is never retried: ' + label)
        if sum(r['kind'] == kind for r in records) >= limit:
            raise RuntimeError('Authorized ' + kind + ' run count reached')
        records.append({'kind': kind, 'batch': batch, 'label': label,
                        'launched_at': time.strftime('%Y-%m-%dT%H:%M:%S%z')})
        handle.seek(0); handle.truncate(); handle.write(json.dumps(records, indent=2) + '\n')


def schedule(config):
    """Seeded order: tasks shuffled within each repetition, conditions shuffled within each task."""
    rng = random.Random(config['ordering_seed']); rows = []
    for repetition in range(1, config['repetitions'] + 1):
        tasks = list(config['tasks']); rng.shuffle(tasks)
        for task in tasks:
            conditions = list(config['conditions']); rng.shuffle(conditions)
            rows += [{'task': task, 'condition': c, 'repetition': repetition,
                      'label': f'{task}-{c}-r{repetition}'} for c in conditions]
    return rows


def cli_command(config, settings_path, prompt):
    return ['claude', '-p', prompt, '--model', config['model'], '--output-format', 'stream-json', '--verbose',
            '--restricted', '--tools', ','.join(TOOLS), '--strict-mcp-config',
            '--disallowedTools', 'WebFetch,WebSearch,Agent,TaskStop,Skill,TodoWrite,NotebookEdit,TaskCreate,'
            'TaskGet,TaskList,TaskUpdate,mcp__*',
            '--settings', str(settings_path), '--permission-prompts', 'none', '--disable-slash-commands',
            '--no-session-persistence']


def result_text(block):
    content = block.get('content')
    return content if isinstance(content, str) else '\n'.join(
        c.get('text', '') for c in content or [] if isinstance(c, dict))


def unhooked_calls(uses, results, hooks, finished):
    """Requested tool calls with no hook record, or None if the hook log does not fit the stream.

    A call may lack a hook record only when the CLI rejected its input before running it
    (a <tool_use_error> result), or when the harness stopped the run before the call started.
    """
    position = 0; missing = []
    for use in uses:
        if position < len(hooks) and hooks[position]['tool'] == use['name'] and hooks[position]['tool_input'] == use['input']:
            position += 1
        else:
            missing.append(use)
    if position != len(hooks):
        return None
    for use in missing:
        text = results.get(use['id'])
        if text is None and finished:
            return None
        if text is not None and not text.lstrip().startswith('<tool_use_error>'):
            return None
    return missing


def isolation_record(init, uses, results, hooks, termination):
    """Isolation holds only if every executed tool call went through the hook and nothing extra was loaded."""
    missing = unhooked_calls(uses, results, hooks, termination == 'agent_finished')
    record = {'hook_decisions': len(hooks), 'every_tool_call_hooked': missing is not None,
              'calls_rejected_before_execution': None if missing is None else len(missing),
              'tools_offered': init.get('tools'), 'plugins_loaded': init.get('plugins'),
              'mcp_servers_loaded': init.get('mcp_servers'), 'model_reported': init.get('model'),
              'cli_version_reported': init.get('claude_code_version'), 'api_key_source': init.get('apiKeySource')}
    record['verified'] = bool(record['every_tool_call_hooked'] and set(init.get('tools') or ['?']) <= set(TOOLS)
                              and all(str(p.get('source', '')).endswith('@builtin') for p in init.get('plugins') or [])
                              and not init.get('mcp_servers') and not init.get('skills')
                              and not init.get('slash_commands') and init.get('apiKeySource') == 'none')
    return record


def retained_references(output):
    """Reference grades from a batch's stored controls, with test identities as the grader compares them."""
    grades = {}
    for row in json.loads((output / 'controls/controls.json').read_text())['controls']:
        if row['expected_resolved']:
            grades[row['case']] = dict(row['grade'], test_identities=[tuple(x) for x in row['grade']['test_identities']])
    return grades


def quota_stop(config, limits):
    """Reason to stop launching runs, from the CLI's own subscription usage report; None to continue."""
    if not limits:
        return None
    if limits.get('status') != 'allowed':
        return 'subscription limit status: ' + str(limits.get('status'))
    if limits.get('isUsingOverage'):
        return 'run used paid overage'
    for window, ceiling in config['pause_at_utilization'].items():
        used = ((limits.get('unifiedWindows') or {}).get(window) or {}).get('utilization')
        if used is not None and used >= ceiling:
            return f'{window} utilization {used} reached the pause level {ceiling}'
    return None


def run_agent(config, workspace, prompt, folder):
    """Launch the CLI, stream its events to disk, and stop it at the tool-call or wall limit."""
    settings = workspace.state / 'settings.json'
    settings.write_text(json.dumps({'hooks': {'PreToolUse': [{'matcher': '*', 'hooks': [
        {'type': 'command', 'command': shlex.join([sys.executable, str(HOOK)]), 'timeout': 30}]}]}}))
    # Minimal environment: nothing from a parent Claude session, no API key, no custom endpoint.
    env = {k: os.environ[k] for k in ('HOME', 'USER', 'PATH', 'LANG', 'TMPDIR', 'SHELL') if k in os.environ}
    env.update(RR_STATE=str(workspace.state), RR_REPO=str(workspace.repo), RR_CONTAINER=workspace.container,
               RR_MAX_TOOL_CALLS=str(config['max_tool_calls']), CLAUDE_CODE_DISABLE_AUTO_MEMORY='1',
               CLAUDE_CODE_DISABLE_CLAUDE_MDS='1', CLAUDE_CODE_DISABLE_BACKGROUND_TASKS='1',
               DISABLE_AUTOUPDATER='1')
    command = cli_command(config, settings, prompt)
    start = time.monotonic(); tool_calls = 0; result = None; termination = None; events = 0
    init = None; retries = []; limits = None; uses = []; results = {}
    process = subprocess.Popen(command, cwd=workspace.repo, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    timer = threading.Timer(config['max_wall_seconds'], process.kill); timer.start()
    stderr = []; reader = threading.Thread(target=lambda: stderr.append(process.stderr.read()), daemon=True); reader.start()
    try:
        with (folder / 'stream.jsonl').open('w') as log:
            for line in process.stdout:
                log.write(line); log.flush(); events += 1
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get('type') == 'assistant':
                    blocks = (event.get('message') or {}).get('content') or []
                    uses += [b for b in blocks if isinstance(b, dict) and b.get('type') == 'tool_use']
                    tool_calls = len(uses)
                    if tool_calls > config['max_tool_calls']:
                        termination = 'tool_budget'; process.kill(); break
                elif event.get('type') == 'user':
                    for block in (event.get('message') or {}).get('content') or []:
                        if isinstance(block, dict) and block.get('type') == 'tool_result':
                            results[block['tool_use_id']] = result_text(block)
                elif event.get('type') == 'result':
                    result = event
                elif event.get('type') == 'system' and event.get('subtype') == 'init' and init is None:
                    init = event
                elif event.get('type') == 'system' and event.get('subtype') == 'api_retry':
                    retries.append(event.get('error'))
                elif event.get('type') == 'rate_limit_event':
                    limits = event.get('rate_limit_info')
    finally:
        timer.cancel()
        if process.poll() is None and termination is None and result is not None:
            try:
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.kill()
        elif process.poll() is None:
            process.kill()
        process.wait(); reader.join(timeout=5)
    seconds = time.monotonic() - start
    (folder / 'stderr.txt').write_text(''.join(stderr)[-20000:])
    if termination is None:
        if result is not None and not result.get('is_error') and result.get('subtype') == 'success':
            termination = 'agent_finished'
        elif result is None and seconds >= config['max_wall_seconds'] - 1:
            termination = 'wall_budget'
        else:
            termination = 'cli_error'
    hook_log = workspace.state / 'hook.jsonl'
    hooks = [json.loads(line) for line in hook_log.read_text().splitlines()] if hook_log.exists() else []
    isolation = isolation_record(init or {}, uses, results, hooks, termination)
    return {'termination': termination, 'tool_calls_requested': tool_calls, 'seconds': seconds, 'events': events,
            'exit_code': process.returncode, 'result': result, 'api_retries': retries, 'isolation': isolation,
            'rate_limit_info': limits, 'quota_stop': quota_stop(config, limits),
            'command': command[:2] + ['<prompt>'] + command[3:]}


def trajectory(config, case, condition, batch, label, kind, output, image, expected, stop):
    if stop.is_set():
        return None
    reserve(config, kind, batch, label)
    folder = output / label; folder.mkdir()
    workspace = Workspace(config, case, condition, batch, label, image)
    try:
        shutil.copy2(workspace.manifest, folder / 'source_manifest.json')
        command, initial = workspace.run_initial()
        (folder / 'initial_feedback.json').write_text(json.dumps(initial, indent=2) + '\n')
        expected_code = 0 if condition == 'stabilized' else 1
        if initial['returncode'] != expected_code:
            raise RuntimeError('Initial feedback differs from screened protocol: ' + label)
        prompt = build_prompt(config, case, condition, workspace.repo, command, initial)
        (folder / 'prompt.txt').write_text(prompt)
        agent = run_agent(config, workspace, prompt, folder)
        subprocess.run(['docker', 'rm', '-f', workspace.container], capture_output=True)  # no late writes
        for name in ('hook.jsonl', 'tool_calls'):
            if (workspace.state / name).exists():
                shutil.copy2(workspace.state / name, folder / name)
        after = snapshot(workspace.repo); diff = []
        for relative in sorted(set(workspace.before) | set(after)):
            if workspace.before.get(relative) != after.get(relative):
                a = workspace.before.get(relative, b'').decode(errors='replace').splitlines(True)
                b = after.get(relative, b'').decode(errors='replace').splitlines(True)
                diff += difflib.unified_diff(a, b, fromfile='a/' + relative, tofile='b/' + relative)
        (folder / 'candidate.diff').write_text(''.join(diff))
        changed_all = sorted(r for r in set(workspace.before) | set(after) if workspace.before.get(r) != after.get(r))
        production = production_files(workspace.repo, case)
        changed = sorted(r for r in set(workspace.original) | set(production) if workspace.original.get(r) != production.get(r))
        for relative in changed:
            if relative in production:
                target = folder / 'candidate' / relative; target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(production[relative])
        grading = grade(case, production, batch + '-grade-' + label, folder / 'grading', image, expected)
        result = agent.pop('result') or {}
        summary = {'label': label, 'kind': kind, 'case': case['id'], 'repository': case['repository_key'],
                   'condition': condition, 'variant': config['conditions'][condition]['variant'],
                   'workspace_token': workspace.base.name, 'initial_test_returncode': initial['returncode'],
                   'driver_sha256': sha(Path(__file__)), 'hook_sha256': sha(HOOK),
                   **agent, 'final_message': result.get('result'), 'cli_result': {k: result.get(k) for k in (
                       'subtype', 'is_error', 'num_turns', 'duration_ms', 'duration_api_ms', 'total_cost_usd',
                       'usage', 'modelUsage', 'session_id', 'permission_denials', 'api_error_status')},
                   'changed_files': changed_all, 'changed_production_files': changed,
                   'changed_test_files': [r for r in changed_all if is_test_path(r)], 'grade': grading}
        (folder / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        if (summary['termination'] == 'cli_error' or not summary['isolation']['verified']
                or 'rate_limit' in summary['api_retries'] or summary['quota_stop']):
            stop.set()  # Usage limits, CLI failures and isolation doubts end the batch; nothing is retried.
        windows = (summary['rate_limit_info'] or {}).get('unifiedWindows') or {}
        print(label, summary['termination'], 'tools=' + str(summary['tool_calls_requested']),
              'resolved=' + str(grading['independent_tests_resolved']), 'seconds=' + str(round(summary['seconds'])),
              'quota=' + str({k: v.get('utilization') for k, v in windows.items()}),
              ('STOP: ' + summary['quota_stop']) if summary['quota_stop'] else '', flush=True)
        return summary
    except Exception as error:
        stop.set()
        (folder / 'infrastructure_error.txt').write_text(type(error).__name__ + ': ' + str(error))
        print(label, 'INFRASTRUCTURE ERROR', type(error).__name__, error, flush=True)
        return {'label': label, 'kind': kind, 'case': case['id'], 'condition': condition,
                'infrastructure_error': type(error).__name__ + ': ' + str(error)}
    finally:
        workspace.close()


def batch(kind, name, conditions=None, revision_note=None):
    config, cases = load(); image = image_id(config)
    output = OUTPUT_ROOT / name
    resume = output.exists()
    if kind == 'smoke':
        rows = [{'task': config['smoke_task'], 'condition': c, 'repetition': 0,
                 'label': f"{config['smoke_task']}-{c}-smoke"} for c in (conditions or config['conditions'])]
    else:
        rows = schedule(config)
    version = subprocess.run(['claude', '--version'], text=True, capture_output=True).stdout.strip()
    if not version.startswith(config['cli_version']):
        raise SystemExit('CLI version differs from the frozen configuration: ' + version)
    hashes = {'config_sha256': sha(CONFIG_PATH), 'driver_sha256': sha(Path(__file__)), 'hook_sha256': sha(HOOK)}
    if resume:
        metadata = json.loads((output / 'metadata.json').read_text())
        current = (metadata.get('revisions') or [metadata])[-1]
        if metadata['image_id'] != image or metadata['config_sha256'] != hashes['config_sha256']:
            raise SystemExit('Image or configuration changed since this batch started; use a new name')
        if current['driver_sha256'] != hashes['driver_sha256'] or current['hook_sha256'] != hashes['hook_sha256']:
            if not revision_note:
                raise SystemExit('Driver or hook changed since this batch started; pass --revision-note to record why')
            number = len(metadata.get('revisions') or []) + 2
            done = len([r for r in (json.loads(LEDGER.read_text()) if LEDGER.exists() else []) if r['batch'] == name])
            metadata.setdefault('revisions', []).append({
                'revision': number, 'note': revision_note, 'runs_launched_before': done,
                'driver_sha256': hashes['driver_sha256'], 'hook_sha256': hashes['hook_sha256']})
            shutil.copy2(Path(__file__), output / f'input_driver_r{number}.py')
            shutil.copy2(HOOK, output / f'input_hook_r{number}.py')
            (output / 'metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
        expected = retained_references(output)
    else:
        output.mkdir(parents=True)
        expected = controls(output / 'controls', name + '-control')
        metadata = dict(hashes, kind=kind, config=config, schedule=rows, image_id=image, cli_version=version,
                        cases=list(cases.values()), validation_sha256=sha(ROOT / 'results/expanded_screening_summary.json'))
        (output / 'metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
        shutil.copy2(Path(__file__), output / 'input_driver.py'); shutil.copy2(HOOK, output / 'input_hook.py')
    launched = {r['label'] for r in (json.loads(LEDGER.read_text()) if LEDGER.exists() else []) if r['batch'] == name}
    pending = [r for r in rows if r['label'] not in launched]
    stop = threading.Event(); results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=1 if kind == 'smoke' else config['workers']) as pool:
        jobs = [pool.submit(trajectory, config, cases[r['task']], r['condition'], name, r['label'], kind, output,
                            image, expected[r['task']], stop) for r in pending]
        for job in concurrent.futures.as_completed(jobs):
            if job.result() is not None:
                results.append(job.result())
    print(json.dumps({'batch': name, 'scheduled': len(rows), 'already_launched': len(launched),
                      'launched_now': len(results), 'stopped_early': stop.is_set(),
                      'resolved_now': sum(bool(r.get('grade', {}).get('independent_tests_resolved')) for r in results)}))


def recover(name):
    """Finish grading for runs whose agent completed but whose grading record was lost to a harness error.

    Uses only retained artifacts: the CLI stream, hook log, candidate files and diff. No model call.
    """
    config, cases = load(); image = image_id(config); output = OUTPUT_ROOT / name
    metadata = json.loads((output / 'metadata.json').read_text())
    scheduled = {r['label']: r for r in metadata['schedule']}; expected = retained_references(output)
    for folder in sorted(p for p in output.iterdir() if (p / 'infrastructure_error.txt').exists()):
        if (folder / 'summary.json').exists():
            continue
        label = folder.name; row = scheduled[label]; case = cases[row['task']]; condition = row['condition']
        events = [json.loads(line) for line in (folder / 'stream.jsonl').read_text().splitlines()]
        result = next((e for e in reversed(events) if e.get('type') == 'result'), None)
        if not result or result.get('is_error') or result.get('subtype') != 'success':
            print(label, 'NOT RECOVERABLE: the agent did not finish'); continue
        init = next(e for e in events if e.get('type') == 'system' and e.get('subtype') == 'init')
        uses = []; results = {}; limits = None; retries = []
        for event in events:
            for block in ((event.get('message') or {}).get('content') or []) if event.get('type') in ('assistant', 'user') else []:
                if isinstance(block, dict) and block.get('type') == 'tool_use':
                    uses.append(block)
                elif isinstance(block, dict) and block.get('type') == 'tool_result':
                    results[block['tool_use_id']] = result_text(block)
            if event.get('type') == 'rate_limit_event':
                limits = event.get('rate_limit_info')
            elif event.get('type') == 'system' and event.get('subtype') == 'api_retry':
                retries.append(event.get('error'))
        hooks = [json.loads(line) for line in (folder / 'hook.jsonl').read_text().splitlines()]
        variant = config['conditions'][condition]['variant']
        base = production_files(prepare(case, variant, name + '-recover-' + label) / 'tree', case)
        named = set()
        for line in (folder / 'candidate.diff').read_text().splitlines():
            if line.startswith(('--- a/', '+++ b/')):
                named.add(line[6:])
        saved = {str(p.relative_to(folder / 'candidate')) for p in (folder / 'candidate').rglob('*') if p.is_file()} \
            if (folder / 'candidate').exists() else set()
        production = dict(base)
        for relative in sorted(named | saved):
            in_scope = relative in base or any(relative == p or relative.startswith(p + '/') for p in case['production_paths'])
            if is_test_path(relative) or not in_scope:
                continue
            if relative in saved:
                production[relative] = (folder / 'candidate' / relative).read_bytes()
            else:
                production.pop(relative, None)  # In the diff but not saved: the agent deleted it.
        changed = sorted(r for r in set(base) | set(production) if base.get(r) != production.get(r))
        assert set(changed) == {r for r in saved if not is_test_path(r)} | {r for r in changed if r not in production}
        grading = grade(case, production, name + '-recovergrade-' + label, folder / 'grading_recovered', image, expected[case['id']])
        initial = json.loads((folder / 'initial_feedback.json').read_text())
        summary = {'label': label, 'kind': metadata['kind'], 'case': case['id'], 'repository': case['repository_key'],
                   'condition': condition, 'variant': variant, 'workspace_token': Path(init['cwd']).parent.name,
                   'initial_test_returncode': initial['returncode'],
                   'driver_sha256': metadata['revisions'][-2]['driver_sha256'] if len(metadata.get('revisions', [])) > 1 else metadata['revisions'][-1]['driver_sha256'],
                   'termination': 'agent_finished', 'tool_calls_requested': len(uses),
                   'seconds': result['duration_ms'] / 1000, 'events': len(events), 'exit_code': None,
                   'api_retries': retries, 'isolation': isolation_record(init, uses, results, hooks, 'agent_finished'),
                   'rate_limit_info': limits, 'quota_stop': quota_stop(config, limits),
                   'final_message': result.get('result'), 'cli_result': {k: result.get(k) for k in (
                       'subtype', 'is_error', 'num_turns', 'duration_ms', 'duration_api_ms', 'total_cost_usd',
                       'usage', 'modelUsage', 'session_id', 'permission_denials', 'api_error_status')},
                   'changed_files': sorted(named | saved), 'changed_production_files': changed,
                   'changed_test_files': sorted(r for r in named | saved if is_test_path(r)), 'grade': grading,
                   'grading_folder': 'grading_recovered',
                   'recovered': {'reason': (folder / 'infrastructure_error.txt').read_text(),
                                 'method': 'Agent run finished and its files were saved; the grading record was rebuilt '
                                           'offline from the retained stream, hook log, candidate files and diff. '
                                           'Seconds come from the CLI result, not the harness clock.',
                                 'recovery_driver_sha256': sha(Path(__file__))}}
        (folder / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        print(label, 'RECOVERED resolved=' + str(grading['independent_tests_resolved']), flush=True)


def probe(name):
    """One harmless model call that shows where shell commands run. Counts as a smoke run."""
    config, cases = load(); image = image_id(config); case = cases[config['smoke_task']]
    folder = OUTPUT_ROOT / name; folder.mkdir(parents=True, exist_ok=False)
    reserve(config, 'smoke', name, 'probe')
    workspace = Workspace(config, case, 'stabilized', name, 'probe', image)
    try:
        prompt = ('Do exactly this and nothing else. 1) Run the shell command: hostname; pwd; id -u; '
                  'python --version; ls /Users 2>&1 | head -3. 2) Read the file setup.py. '
                  '3) Read the file /etc/hosts. Then reply with the raw output of each step.')
        agent = run_agent(config, workspace, prompt, folder)
        shutil.copy2(workspace.state / 'hook.jsonl', folder / 'hook.jsonl')
        result = agent.pop('result') or {}
        container_host = subprocess.run(['docker', 'exec', workspace.container, 'hostname'], text=True,
                                        capture_output=True).stdout.strip()
        summary = dict(agent, final_message=result.get('result'), container_hostname=container_host,
                       repo=str(workspace.repo), subtype=result.get('subtype'), is_error=result.get('is_error'),
                       total_cost_usd=result.get('total_cost_usd'), permission_denials=result.get('permission_denials'))
        (folder / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        print(json.dumps(summary, indent=2))
    finally:
        workspace.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['controls', 'probe', 'smoke', 'run', 'recover'])
    parser.add_argument('--name', required=True)
    parser.add_argument('--conditions', nargs='*', help='smoke only: subset of conditions to run')
    parser.add_argument('--revision-note', help='run only: why the driver or hook changed before a resume')
    args = parser.parse_args()
    if not args.name.replace('-', '').isalnum():
        raise SystemExit('Use a simple name')
    if args.command == 'controls':
        controls(OUTPUT_ROOT / args.name, args.name)
    elif args.command == 'probe':
        probe(args.name)
    elif args.command == 'recover':
        recover(args.name)
    else:
        batch(args.command, args.name, args.conditions, args.revision_note)


if __name__ == '__main__':
    main()
