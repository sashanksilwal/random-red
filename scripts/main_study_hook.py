#!/usr/bin/env python3
"""PreToolUse hook for main-study agent runs. Standard library only.

The harness sets RR_STATE, RR_REPO, RR_CONTAINER and RR_MAX_TOOL_CALLS in the CLI's
environment. For every tool call this hook:
  * counts it and blocks any call past the tool-call budget;
  * rewrites a Bash command so it executes inside the task container, not on the host;
  * denies file tools that point outside the task repository;
  * denies every other tool.
Each decision is appended to RR_STATE/hook.jsonl, which the agent cannot reach.
"""
import fcntl
import json
import os
import shlex
import sys
from pathlib import Path

FILE_TOOLS = {'Read': ['file_path'], 'Edit': ['file_path'], 'Write': ['file_path'],
              'Grep': ['path'], 'Glob': ['path']}
COMMAND_SECONDS = 110  # below the CLI's default two-minute Bash timeout


def inside(path, repo):
    try:
        return Path(path).resolve().is_relative_to(repo)
    except (OSError, ValueError):
        return False


def decide(payload, repo, container, count, limit):
    tool = payload.get('tool_name'); data = payload.get('tool_input') or {}
    if count > limit:
        return 'deny', 'Tool-call budget exhausted. The run is over.', None
    if tool == 'Bash':
        cwd = payload.get('cwd') or str(repo)
        if not inside(cwd, repo):
            cwd = str(repo)
        inner = ['docker', 'exec', '-w', cwd, container, 'timeout', '-k', '5', str(COMMAND_SECONDS),
                 'bash', '-c', data.get('command', '')]
        return 'allow', 'Runs in the task container', dict(data, command=shlex.join(inner))
    if tool in FILE_TOOLS:
        targets = [data[k] for k in FILE_TOOLS[tool] if data.get(k)]
        pattern = data.get('pattern') if tool == 'Glob' else None
        if pattern and os.path.isabs(pattern):
            targets.append(pattern.split('*')[0])
        for target in targets:
            absolute = target if os.path.isabs(target) else os.path.join(payload.get('cwd') or str(repo), target)
            if not inside(absolute, repo):
                return 'deny', 'Only files inside the task repository are available.', None
        return 'allow', 'Inside the task repository', None
    return 'deny', 'This tool is not available in this task.', None


def main():
    payload = json.load(sys.stdin)
    state = Path(os.environ['RR_STATE']); repo = Path(os.environ['RR_REPO']).resolve()
    with (state / 'hook.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        counter = state / 'tool_calls'
        count = int(counter.read_text()) + 1 if counter.exists() else 1
        counter.write_text(str(count))
        decision, reason, updated = decide(payload, repo, os.environ['RR_CONTAINER'], count,
                                           int(os.environ['RR_MAX_TOOL_CALLS']))
        with (state / 'hook.jsonl').open('a') as log:
            log.write(json.dumps({'count': count, 'tool': payload.get('tool_name'), 'decision': decision,
                                  'reason': reason, 'tool_input': payload.get('tool_input'),
                                  'cwd': payload.get('cwd')}) + '\n')
    output = {'hookEventName': 'PreToolUse', 'permissionDecision': decision, 'permissionDecisionReason': reason}
    if updated is not None:
        output['updatedInput'] = updated
    print(json.dumps({'hookSpecificOutput': output}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:  # Fail closed: an unexpected hook error must not let a call through.
        print('Hook failure: ' + type(error).__name__, file=sys.stderr)
        sys.exit(2)
