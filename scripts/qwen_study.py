"""Run the Random Red mitigation study with a local Qwen GGUF model."""
import argparse
import concurrent.futures
import difflib
import fcntl
import hashlib
import json
import subprocess
import time
from pathlib import Path

import cli_pilot as study
from cli_agent_tools import TOOLS, Session, execute
from local_pilot import api
from summarize_cli_pilot import summarize

MODEL = 'qwen2.5-coder:7b-instruct-q4_K_M'
WEIGHTS = '60e05f2100071479f596b964f89f510f057ce397ea22f2833a0cfe029bfc2463'
ENDPOINT = 'http://127.0.0.1:11435'
RESULTS = study.ROOT / 'results/qwen_study'
CONTEXT = 24576
OUTPUT_TOKENS = 768
TEMPERATURE = 0.2
SCHEMA = {'anyOf': [dict(tool['inputSchema'],
                         properties={'action': {'const': tool['name']}, **tool['inputSchema']['properties']},
                         required=['action', *tool['inputSchema']['required']]) for tool in TOOLS]}
SYSTEM = (study.SYSTEM + '\nReturn one JSON object per response with an action field and its arguments.\n'
          + '\n'.join(f"{tool['name']}({', '.join(tool['inputSchema']['properties'])}): {tool['description']}"
                      for tool in TOOLS))


def save(path, value):
    partial = path.with_suffix('.partial')
    partial.write_text(json.dumps(value, indent=2) + '\n')
    partial.replace(path)


def run_agent(config, prompt, folder, container, condition, seed, started, endpoint=ENDPOINT):
    session = Session(folder / 'trajectory.jsonl', config['max_actions'] - 1,
                      lambda action: execute(container, action, condition == 'natural_rerun'))
    session.log.touch()
    messages = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': prompt}]
    with (folder / 'events.jsonl').open('w') as log:
        while session.used < session.limit:
            remaining = config['max_wall_seconds'] - (time.monotonic() - started)
            if remaining <= 0:
                return 'wall_budget', None
            data = {'model': config['model'], 'messages': messages, 'temperature': config['temperature'],
                    'seed': seed + session.used, 'max_tokens': config['max_output_tokens'],
                    'response_format': {'type': 'json_schema', 'json_schema': {'name': 'action', 'schema': SCHEMA}}}
            try:
                response = api(endpoint, '/v1/chat/completions', data, timeout=remaining)
            except TimeoutError:
                return 'wall_budget', None
            log.write(json.dumps(response) + '\n')
            log.flush()
            if response['model'] != config['model']:
                raise RuntimeError('Unexpected local model alias')
            choice = response['choices'][0]
            if choice['finish_reason'] == 'length':
                return 'output_limit', None
            content = choice['message']['content']
            action = json.loads(content)
            result = session.call(action.pop('action'), action)
            if session.finished:
                return 'model_finish', action['message']
            messages.extend([{'role': 'assistant', 'content': content},
                             {'role': 'user', 'content': 'Tool result:\n' + json.dumps(result)}])
    return 'action_budget', None


def python_files(tree):
    return {str(path.relative_to(tree)): path.read_bytes() for path in tree.rglob('*.py') if not path.is_symlink()}


def trajectory(config, case, condition, repetition, output, image, reference, endpoint=ENDPOINT):
    name = f'{case["id"]}-{condition}-r{repetition}'
    folder = output / 'runs' / name
    if (folder / 'summary.json').exists():
        return
    attempt = time.time_ns()
    if folder.exists():
        archive = output / 'interrupted'
        archive.mkdir(exist_ok=True)
        folder.rename(archive / f'{name}-{attempt}')
    folder.mkdir(parents=True)
    label = f'{output.name}-{name}-{attempt}'
    tree = study.checkout(case, study.VARIANT.get(condition, 'natural_buggy'), label)
    before = python_files(tree)
    original = study.production(config, case, tree)
    started = time.monotonic()
    print(name, 'START', flush=True)
    with study.Container(tree, case, image) as container:
        first = study.first_feedback(container, case, condition)
        save(folder / 'initial_feedback.json', first)
        if problem := study.feedback_problem(condition, first):
            raise RuntimeError(f'{name}: {problem}')
        prompt = study.build_prompt(case, condition, config, first)
        (folder / 'prompt.txt').write_text(prompt)
        seed = int.from_bytes(hashlib.sha256(f'{case["id"]}/{repetition}'.encode()).digest()[:3], 'big')
        termination, finish = run_agent(config, prompt, folder, container, condition, seed, started, endpoint=endpoint)
    after = python_files(tree)
    diff = []
    for path in sorted(before.keys() | after.keys()):
        old, new = (data.get(path, b'').decode(errors='replace').splitlines(True) for data in (before, after))
        diff.extend(difflib.unified_diff(old, new, fromfile='a/' + path, tofile='b/' + path))
    (folder / 'candidate.diff').write_text(''.join(diff))
    candidate = study.production(config, case, tree)
    changed = sorted(path for path in original.keys() | candidate.keys() if original.get(path) != candidate.get(path))
    for relative in changed:
        if relative in candidate:
            path = folder / 'candidate' / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(candidate[relative])
    grade = study.grade_files(config, case, original, candidate, label + '-grade', folder / 'grading', image, reference)
    if grade['timed_out'] or grade['metrics']['tests'] == 0:
        raise RuntimeError(f'{name}: evaluator did not produce a usable grade')
    save(folder / 'summary.json', {'name': name, 'case': case['id'], 'repository': case['repository_key'],
         'condition': condition, 'repetition': repetition, 'termination': termination, 'finish_message': finish,
         'actions_including_first_command': 1 + len(study.read_actions(folder / 'trajectory.jsonl')),
         'changed_production_files': changed, 'seconds': round(time.monotonic() - started, 1), 'grade': grade})
    print(name, termination, 'resolved=' + str(grade['independent_tests_resolved']), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--stabilized-only', action='store_true',
                        help='Run only the stabilized condition for 1 repetition (12-task baseline calibration)')
    parser.add_argument('--model', default=MODEL, help='Model alias served by llama-server')
    parser.add_argument('--weights', default=None, help='Expected SHA-256 digest of the local GGUF file')
    parser.add_argument('--endpoint', default=ENDPOINT, help='llama-server base URL')
    parser.add_argument('--max-output-tokens', type=int, default=OUTPUT_TOKENS, help='Max tokens per action')
    args = parser.parse_args()
    if not args.name.replace('-', '').isalnum():
        parser.error('Use an alphanumeric batch name with optional hyphens')
    config = study.load_config()
    tasks, smoke = study.select_cases(config)
    if args.smoke:
        tasks = [smoke]
        config['repetitions'] = 1
    if args.stabilized_only:
        config['conditions'] = ['stabilized']
        config['repetitions'] = 1
    blocks = study.make_schedule(config, tasks)
    cases = {case['id']: case for case in tasks}
    image = study.image_id(config)
    server_version = subprocess.run(['llama-server', '--version'], capture_output=True, text=True, check=True)
    model = api(args.endpoint, '/v1/models')['data'][0]
    # llama.cpp reports the current time in this field on every request.
    model.pop('created', None)
    if model['id'] != args.model:
        raise RuntimeError(f"Server is running {model['id']!r}, expected {args.model!r}")
    properties = api(args.endpoint, '/props')
    weight_path = study.ROOT / properties['model_path']
    with weight_path.open('rb') as weights:
        weights_sha256 = hashlib.file_digest(weights, 'sha256').hexdigest()
    expected_weights = args.weights if args.weights is not None else (WEIGHTS if args.model == MODEL else None)
    if expected_weights is not None and weights_sha256 != expected_weights:
        raise RuntimeError('Unexpected local GGUF digest')
    if properties['default_generation_settings']['n_ctx'] != CONTEXT:
        raise RuntimeError('Unexpected local context limit')
    config = {key: config[key] for key in ('conditions', 'repetitions', 'max_actions', 'max_wall_seconds', 'warning',
                                          'rerun_policy', 'excluded_production_prefixes', 'ordering_seed')}
    config.update(model=args.model, temperature=TEMPERATURE, context_tokens=CONTEXT,
                  max_output_tokens=args.max_output_tokens)
    metadata = {'config': config, 'blocks': blocks, 'cli_version': (server_version.stdout + server_version.stderr).strip(),
                'docker_image_id': image, 'model_weights_sha256': weights_sha256, 'model_server': model,
                'system_prompt': SYSTEM, 'action_schema': SCHEMA, 'fingerprint': study.fingerprint(),
                'driver_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    output = RESULTS / args.name
    output.mkdir(parents=True, exist_ok=True)
    with (output / '.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        metadata_path = output / 'metadata.json'
        if metadata_path.exists() and json.loads(metadata_path.read_text()) != metadata:
            raise RuntimeError('Batch inputs changed. Start a new named batch.')
        if not metadata_path.exists():
            save(metadata_path, metadata)
        validation_path = output / 'validation.json'
        if not validation_path.exists():
            stamp = f'{args.name}-{time.time_ns()}'
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                controls = list(pool.map(lambda case: study.validate_case(config, case, image, stamp,
                                                                          output / 'controls' / stamp), tasks))
            save(validation_path, {'cases': controls})
        validation = json.loads(validation_path.read_text())
        if any(case['problems'] for case in validation['cases']):
            raise RuntimeError('Evaluator or first-feedback controls failed')
        if args.validate_only:
            return
        references = study.load_references(validation)
        for block in blocks:
            case = cases[block['case']]
            for condition in block['conditions']:
                trajectory(config, case, condition, block['repetition'], output, image, references[case['id']],
                           endpoint=args.endpoint)
            save(output / 'summary.json', summarize(output))


if __name__ == '__main__':
    main()
