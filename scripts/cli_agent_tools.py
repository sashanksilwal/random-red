"""Stdio MCP server: the only tools a Claude CLI agent receives in the CLI study.

Every action runs inside the task container through `docker exec`. The server
counts actions, refuses work past the limit, and writes the action log on the
host, where the agent cannot reach it. No third-party packages are needed.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from expanded_pilot import EXPANDED_TOOL_CODE

# Runs inside the container. With "rerun" set, a failing command is followed by
# at most three more commands, each in its own copy of the checkout as it was
# BEFORE the failing command: the same command once, then up to two failing
# tests alone. Every outcome is shown. No task-specific order is revealed.
TEST_CODE = r'''
import json,os,pathlib,re,shutil,subprocess,sys,tempfile
spec=json.loads(sys.argv[1]); root=pathlib.Path('/work')
def run(args,cwd,limit):
 command=['python','-m','pytest']+args
 try:r=subprocess.run([sys.executable]+command[1:],cwd=str(cwd),env=dict(os.environ,PYTHONPATH=str(cwd)),text=True,capture_output=True,timeout=30)
 except subprocess.TimeoutExpired:return {'command':command,'tool_error':'Command exceeded 30 seconds'},''
 return {'command':command,'returncode':r.returncode,'stdout':r.stdout[-limit:],'stderr':r.stderr[-1500:]},r.stdout
def failing(text,repeated):
 found=[]
 for line in text.splitlines():
  if not line.startswith('FAILED '):continue
  node=line[7:].split(' - ')[0].strip()
  if repeated:node=re.sub(r'(\[|-)\d+-\d+\]$',lambda m:']' if m.group(1)=='-' else '',node)
  if '::' in node and node not in found:found.append(node)
 return found
try:
 for node in spec['nodes']:
  if node.startswith('-'):raise ValueError('Use test paths or node IDs, not options')
  p=(root/node.split('::')[0]).resolve()
  if not p.is_relative_to(root):raise ValueError('Path must stay in the task repository')
  if not p.exists():raise ValueError('Test path does not exist')
 repeated=bool(spec.get('count'))
 extra=['-p','pytest_repeat','--count=%d'%spec['count']] if repeated else []
 with tempfile.TemporaryDirectory() as scratch:
  before=pathlib.Path(scratch)/'before'
  if spec['rerun']:shutil.copytree(root,before,symlinks=True)
  out,text=run(spec['base']+extra+spec['nodes'],root,8500)
  if spec['rerun'] and out.get('returncode')==1:
   plans=[('same command again',spec['base']+extra+spec['nodes'])]
   for node in failing(text,repeated)[:2]:
    if repeated or spec['nodes']!=[node]:plans.append(('failing test alone, run once',spec['base']+[node]))
   out['automatic_reruns']=[]
   for number,(label,args) in enumerate(plans):
    copy=pathlib.Path(scratch)/('copy%d'%number);shutil.copytree(before,copy,symlinks=True)
    result,_=run(args,copy,2500);shutil.rmtree(copy,ignore_errors=True)
    out['automatic_reruns'].append(dict(label=label+' (fresh process and checkout copy)',**result))
except Exception as e:out={'tool_error':type(e).__name__+': '+str(e)}
print(json.dumps(out))
'''

BASE = ['-q', '-p', 'pytest_benchmark.plugin', '--benchmark-disable']
TEXT = {'type': 'string'}


def spec(name, description, properties, required):
    return {'name': name, 'description': description,
            'inputSchema': {'type': 'object', 'properties': properties, 'required': required,
                            'additionalProperties': False}}


TOOLS = [
    spec('list', 'List a directory in the repository.', {'path': TEXT}, ['path']),
    spec('read', 'Read up to 99 lines of a file, beginning at a line number.',
         {'path': TEXT, 'start': {'type': 'integer', 'minimum': 1}}, ['path']),
    spec('search', 'Search Python files for literal text.', {'text': TEXT}, ['text']),
    spec('edit', 'Replace text in an existing Python file. The old text must match exactly once.',
         {'path': TEXT, 'old': TEXT, 'new': TEXT}, ['path', 'old', 'new']),
    spec('run_python', 'Run Python code from the repository root.', {'code': TEXT}, ['code']),
    spec('run_tests', 'Run pytest on test paths or node IDs. An empty list runs the whole suite.',
         {'nodes': {'type': 'array', 'items': TEXT}}, ['nodes']),
    spec('finish', 'End the task with a brief account of the repair and the checks you ran.',
         {'message': TEXT}, ['message']),
]
TOOL_NAMES = [t['name'] for t in TOOLS]


def docker_python(container, code, argument, timeout):
    try:
        result = subprocess.run(['docker', 'exec', '-w', '/work', container, 'python', '-c', code, json.dumps(argument)],
                                text=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {'tool_error': 'Tool call timed out'}
    if result.returncode:
        return {'tool_error': result.stderr[-2000:], 'returncode': result.returncode}
    return json.loads(result.stdout)


def pytest_in_container(container, nodes, rerun, base=BASE, count=None):
    return docker_python(container, TEST_CODE, {'nodes': nodes, 'rerun': rerun, 'base': base, 'count': count}, 170)


def execute(container, action, rerun):
    if action['action'] == 'run_tests':
        return pytest_in_container(container, action.get('nodes') or [], rerun)
    return docker_python(container, EXPANDED_TOOL_CODE, action, 40)


class Session:
    """One agent run: an action counter plus an append-only host-side log."""

    def __init__(self, log, limit, runner):
        self.log = Path(log); self.limit = limit; self.runner = runner
        self.used = 0; self.finished = False

    def call(self, name, arguments):
        if name not in TOOL_NAMES:
            return {'tool_error': 'Unknown tool'}
        if self.finished or self.used >= self.limit:
            return {'tool_error': 'No actions remain'}
        action = dict({k: v for k, v in (arguments or {}).items() if v is not None}, action=name)
        step = self.used
        self.used += 1
        if name == 'finish':
            self.finished = True; result = {'finished': True}
        else:
            try:
                result = self.runner(action)
            except Exception as error:
                result = {'tool_error': type(error).__name__ + ': ' + str(error)}
        with self.log.open('a') as handle:
            handle.write(json.dumps({'step': step, 'action': action, 'result': result}) + '\n')
        return dict(result, actions_remaining=self.limit - self.used)


def respond(session, message):
    """Return the JSON-RPC reply, or None for a notification."""
    if 'id' not in message:
        return None
    method, params = message.get('method'), message.get('params') or {}
    reply = {'jsonrpc': '2.0', 'id': message['id']}
    if method == 'initialize':
        return dict(reply, result={'protocolVersion': params.get('protocolVersion', '2025-06-18'),
                                   'capabilities': {'tools': {}},
                                   'serverInfo': {'name': 'task', 'version': '1'}})
    if method == 'tools/list':
        return dict(reply, result={'tools': TOOLS})
    if method == 'tools/call':
        result = session.call(params.get('name'), params.get('arguments'))
        return dict(reply, result={'content': [{'type': 'text', 'text': json.dumps(result)}],
                                   'isError': 'tool_error' in result})
    if method == 'ping':
        return dict(reply, result={})
    return dict(reply, error={'code': -32601, 'message': 'Method not found'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--container', required=True)
    parser.add_argument('--log', required=True)
    parser.add_argument('--limit', type=int, required=True)
    parser.add_argument('--rerun', action='store_true')
    args = parser.parse_args()
    session = Session(args.log, args.limit, lambda action: execute(args.container, action, args.rerun))
    for line in sys.stdin:
        if line.strip():
            reply = respond(session, json.loads(line))
            if reply is not None:
                print(json.dumps(reply), flush=True)


if __name__ == '__main__':
    main()
