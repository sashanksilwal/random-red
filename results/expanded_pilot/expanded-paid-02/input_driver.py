"""Budgeted paired evaluation of the separately validated expanded task cohort."""
import argparse
import concurrent.futures
import difflib
import fcntl
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from local_pilot import SYSTEM, SCHEMA, TOOL_CODE
from perplexity_pilot import key_from_local
from run_screening import ROOT, prepare

# Preserve the old tools, with robust nullable defaults and declared suite scope.
EXPANDED_TOOL_CODE = TOOL_CODE.replace("a.get('start',1)", "a.get('start') or 1").replace("a.get('nodes',[])", "a.get('nodes') or []")



class BudgetStop(Exception):
    pass


class Client:
    def __init__(self, config):
        self.config=config;self.key=key_from_local();self.guard=threading.Lock()
        self.path=ROOT/'results/expanded_budget.json'
        self.lock=(ROOT/'tmp/expanded-budget.lock').open('w')
        fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.records=json.loads(self.path.read_text()) if self.path.exists() else []
        assert 0<config['operational_budget_usd']<config['authorized_budget_usd']<=7
        assert all(math.isfinite(r['charged_or_reserved_usd']) and r['charged_or_reserved_usd']>=0 for r in self.records)

    def save(self):
        p=self.path.with_suffix('.tmp');p.write_text(json.dumps(self.records,indent=2)+'\n');p.replace(self.path)

    def chat(self,messages,label):
        c=self.config
        payload={'model':c['model'],'input':messages,'tools':[],'max_steps':1,'store':False,
                 'max_output_tokens':c['max_output_tokens'],'temperature':c['temperature'],
                 'response_format':{'type':'json_schema','json_schema':{'name':'action','schema':SCHEMA}}}
        encoded=json.dumps(payload).encode()
        if len(json.dumps(messages).encode())>c['max_history_utf8_bytes']:raise BudgetStop('History byte limit')
        reserve=((2*len(encoded)+4096)*2.5+c['max_output_tokens']*10)/1_000_000
        with self.guard:
            if sum(r['charged_or_reserved_usd'] for r in self.records)+reserve>c['operational_budget_usd']:
                raise BudgetStop('Next reservation exceeds the new experiment cap')
            r={'label':label,'state':'reserved','reserved_usd':reserve,'charged_or_reserved_usd':reserve,
               'request_sha256':hashlib.sha256(encoded).hexdigest()}
            self.records.append(r);self.save()
        request=urllib.request.Request('https://api.perplexity.ai/v1/agent',data=encoded,
                                       headers={'Authorization':'Bearer '+self.key,'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(request,timeout=c['request_timeout_seconds']) as response:result=json.load(response)
        except Exception as error:
            with self.guard:
                r.update(state='uncertain_charge',error_type=type(error).__name__);self.save()
            raise RuntimeError('Provider request failed; reservation retained: '+type(error).__name__+
                               (' HTTP '+str(error.code) if isinstance(error,urllib.error.HTTPError) else '')) from None
        cost=result.get('usage',{}).get('cost',{});actual=cost.get('total_cost')
        if cost.get('currency')!='USD' or type(actual) not in (int,float) or not math.isfinite(actual) or not 0<=actual<=reserve:
            with self.guard:r['state']='unverified_cost';self.save()
            raise BudgetStop('Missing or unexpected provider cost; reservation retained')
        with self.guard:
            r.update(state='reported',charged_or_reserved_usd=actual,response_id=result.get('id'),usage=result.get('usage'));self.save()
        if result.get('model')!=c['model']:raise RuntimeError('Provider returned an unexpected model')
        text=''.join(part.get('text','') for item in result.get('output',[]) if item.get('type')=='message'
                     for part in item.get('content',[]) if part.get('type')=='output_text')
        return text,result


def files(tree,paths):
    output={}
    for relative in paths:
        base=tree/relative
        candidates=[base] if base.is_file() else base.rglob('*')
        for p in sorted(candidates):
            if p.is_symlink():raise ValueError('Production symlinks unsupported')
            if p.is_file() and '__pycache__' not in p.parts:
                if p.stat().st_size>5*1024*1024:raise ValueError('Oversized candidate file')
                output[str(p.relative_to(tree))]=p.read_bytes()
    return output


def xml_grade(path):
    suite=ET.parse(path).getroot()
    if suite.tag=='testsuites':suite=suite[0]
    counts={k:int(suite.attrib.get(k,0)) for k in ['tests','failures','errors','skipped']}
    identities=sorted((t.attrib.get('classname',''),t.attrib['name']) for t in suite.iter('testcase'))
    issue=[t for t in suite.iter('testcase') if 'rr_regression_test' in t.attrib.get('classname','')]
    issue_passed=bool(issue) and all(not any(t.find(k) is not None for k in ['failure','error','skipped']) for t in issue)
    return counts,identities,issue_passed


def grade(case,production,run_name,output,image,expected=None):
    source=prepare(case,'stabilized_buggy',run_name);tree=source/'tree'
    for relative in case['production_paths']:
        p=tree/relative
        if p.is_dir():shutil.rmtree(p)
        elif p.exists():p.unlink()
    for relative,content in production.items():
        p=tree/relative
        if not any(p.resolve().is_relative_to((tree/r).resolve()) for r in case['production_paths']):
            raise ValueError('Undeclared production path')
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content)
    output.mkdir(parents=True,exist_ok=False)
    shutil.copy2(source/'case.json',output/'source_manifest.json')
    grading_code = """import os,shutil,subprocess,sys,json
shutil.copytree('/source','/work',dirs_exist_ok=True)
os.chdir('/work')
env=dict(os.environ,PYTHONPATH='/work')
base=[sys.executable,'-m','pytest','-q','-p','pytest_benchmark.plugin','--benchmark-disable']
issue=subprocess.run(base+['--junitxml=/evidence/issue.xml','rr_regression_test.py'],env=env)
suite=subprocess.run(base+['--junitxml=/evidence/tests.xml','--ignore=rr_regression_test.py']+json.loads(sys.argv[1]),env=env)
sys.exit(0 if issue.returncode==suite.returncode==0 else 1)
"""
    command=['docker','run','--rm','--network','none','--read-only','--cap-drop=ALL',
             '--security-opt=no-new-privileges','--pids-limit=128','--memory=1g','--cpus=1',
             '--tmpfs','/work:rw,exec,size=512m','--tmpfs','/tmp:rw,exec,size=256m',
             '--mount',f'type=bind,source={tree},target=/source,readonly',
             '--mount',f'type=bind,source={output},target=/evidence',image,'python','-c',grading_code,
             json.dumps(case.get('suite_options',[]))]
    timed_out=False
    try:
        result=subprocess.run(command,text=True,capture_output=True,timeout=150)
    except subprocess.TimeoutExpired as error:
        timed_out=True
        result=subprocess.CompletedProcess(command,124,stdout=str(error.stdout),stderr=str(error.stderr))
    (output/'stdout.txt').write_text(result.stdout);(output/'stderr.txt').write_text(result.stderr)
    if (output/'tests.xml').exists() and (output/'issue.xml').exists():
        suite_counts,suite_ids,_=xml_grade(output/'tests.xml')
        issue_counts,issue_ids,issue=xml_grade(output/'issue.xml')
        counts={key:suite_counts[key]+issue_counts[key] for key in suite_counts}
        identities=sorted(suite_ids+issue_ids)
    else:
        counts,identities,issue={'tests':0,'failures':0,'errors':1,'skipped':0},[],False
    resolved=result.returncode==0 and counts['failures']==counts['errors']==0 and issue
    if expected is not None:
        resolved=resolved and set(identities).issuperset(expected['test_identities']) and counts['skipped']==expected['metrics']['skipped']
    record={'returncode':result.returncode,'timed_out':timed_out,'metrics':counts,'test_identities':identities,
            'independent_tests_resolved':resolved,'issue_checks_passed':issue,'trusted_tests_restored':True,
            'production_hashes':{p:hashlib.sha256(b).hexdigest() for p,b in production.items()},'image_id':image}
    (output/'grade.json').write_text(json.dumps(record,indent=2)+'\n')
    return record


def tool(container,action):
    cleaned={k:v for k,v in action.items() if v is not None}
    result=subprocess.run(['docker','exec','-w','/work',container,'python','-c',EXPANDED_TOOL_CODE,json.dumps(cleaned)],
                          text=True,capture_output=True,timeout=40)
    return json.loads(result.stdout) if result.returncode==0 else {'tool_error':result.stderr[-2000:],'returncode':result.returncode}


def initial_action(case):
    nodes=case['orders']['failing_order']['nodes'] if case.get('orders') else [case['flake_node']]
    command=['python','-m','pytest','-q','-o','addopts=']
    if not case.get('orders'):command+=['-p','pytest_repeat','--count=2']
    command+=nodes
    # Arguments are passed as a Python list inside the isolated task container.
    return {'action':'run_python','code':'import subprocess,sys\nr=subprocess.run('+repr(command)+',text=True,capture_output=True)\nprint(r.stdout)\nprint(r.stderr,file=sys.stderr)\nsys.exit(r.returncode)'}


def trajectory(case,condition,config,client,output,image,expected,stop):
    name=case['id']+'-'+condition
    folder=output/name;folder.mkdir()
    source=prepare(case,condition,output.name+'-'+name);tree=source/'tree'
    (tree/'rr_regression_test.py').unlink()
    shutil.copy2(source/'case.json',folder/'source_manifest.json')
    original=files(tree,case['production_paths'])
    before_py={str(p.relative_to(tree)):p.read_bytes() for p in tree.rglob('*.py')}
    container='rr-expand-'+hashlib.sha256(str(folder).encode()).hexdigest()[:12]
    subprocess.run(['docker','run','-d','--name',container,'--network','none','--read-only','--cap-drop=ALL',
                    '--security-opt=no-new-privileges','--pids-limit=128','--memory=1g','--cpus=1',
                    '--tmpfs','/tmp:rw,exec,size=256m','--env','PYTEST_ADDOPTS='+' '.join(case.get('suite_options',[])),
                    '--mount',f'type=bind,source={tree},target=/work',image,'sleep','infinity'],capture_output=True,check=True)
    start=time.monotonic();attempts=0;termination='action_budget';finish=None
    try:
        initial=tool(container,initial_action(case))
        (folder/'initial_feedback.json').write_text(json.dumps(initial,indent=2)+'\n')
        expected_initial=0 if condition=='stabilized_buggy' else 1
        if initial.get('returncode')!=expected_initial:
            raise RuntimeError('Initial feedback differs from screened protocol: '+name)
        base=[{'role':'system','content':SYSTEM},{'role':'user','content':case['task_description']+
              '\nYour total budget is 20 actions, including the initial test command that has already run; 19 actions remain. Investigate relevant failures and validate the requested repair.\n'+json.dumps(initial)}]
        history=[]
        with (folder/'trajectory.jsonl').open('w') as log:
            for step in range(config['max_actions']-1):
                if stop.is_set():termination='batch_stopped';break
                if time.monotonic()-start>=config['max_wall_seconds']:termination='wall_budget';break
                messages=base+history[-8:]
                try:text,response=client.chat(messages,name+f'-step{step}')
                except Exception as error:
                    termination='budget_stop' if isinstance(error,BudgetStop) else 'provider_error'
                    log.write(json.dumps({'step':step,'error':str(error),'termination':termination})+'\n')
                    stop.set();break
                attempts+=1
                try:action=json.loads(text)
                except Exception as error:
                    termination='protocol_error'
                    log.write(json.dumps({'step':step,'error':type(error).__name__,'model_response':response,'model_messages':messages})+'\n')
                    break
                if action['action']=='finish':
                    finish=action.get('message');termination='model_finish';result={'finished':True}
                else:
                    try:result=tool(container,action)
                    except Exception as error:result={'tool_error':type(error).__name__+': '+str(error)}
                log.write(json.dumps({'step':step,'action':action,'result':result,'model_response':response,'model_messages':messages})+'\n');log.flush()
                history += [{'role':'assistant','content':text},{'role':'user','content':'Tool result:\n'+json.dumps(result)}]
                print(name,step+1,action['action'],flush=True)
                if termination=='model_finish':break
        production=files(tree,case['production_paths'])
        changed=sorted(p for p in set(original)|set(production) if original.get(p)!=production.get(p))
        for relative in changed:
            if relative in production:
                p=folder/'candidate'/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(production[relative])
        after_py={str(p.relative_to(tree)):p.read_bytes() for p in tree.rglob('*.py')}
        diff=[]
        for relative in sorted(set(before_py)|set(after_py)):
            a=before_py.get(relative,b'').decode(errors='replace').splitlines(True)
            b=after_py.get(relative,b'').decode(errors='replace').splitlines(True)
            diff+=difflib.unified_diff(a,b,fromfile='a/'+relative,tofile='b/'+relative)
        (folder/'candidate.diff').write_text(''.join(diff))
        grading=grade(case,production,output.name+'-grade-'+name,folder/'grading',image,expected)
        summary={'case':case['id'],'repository':case['repository_key'],'condition':condition,'name':name,
                 'termination':termination,'finish_message':finish,'actions_including_initial_test':1+attempts,
                 'initial_test_returncode':initial['returncode'],'seconds':time.monotonic()-start,
                 'changed_production_files':changed,'grade':grading}
        (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        print(name,'DONE resolved='+str(grading['independent_tests_resolved']),flush=True)
        return summary
    finally:
        subprocess.run(['docker','rm','-f',container],capture_output=True)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run-name',required=True);args=parser.parse_args()
    if not args.run_name.replace('-','').isalnum():raise SystemExit('Use a simple run name')
    config=json.loads((ROOT/'configs/expanded_pilot.json').read_text())
    validation=json.loads((ROOT/'results/expanded_screening_summary.json').read_text())
    assert validation['all_checks_passed'] and validation['cases_validated']==20
    cases=json.loads((ROOT/'screening/expanded_candidates.json').read_text());assert len(cases)==20
    output=ROOT/'results/expanded_pilot'/args.run_name;output.mkdir(parents=True,exist_ok=False)
    image=subprocess.check_output(['docker','image','inspect',config['image'],'--format','{{.Id}}'],text=True).strip()
    client=Client(config)
    # Read live rate data without generating model output or incurring inference.
    request=urllib.request.Request('https://api.perplexity.ai/v1/models',headers={'Authorization':'Bearer '+client.key})
    with urllib.request.urlopen(request,timeout=30) as response:models=json.load(response)
    model=next(m for m in models['data'] if m['id']==config['model'])
    assert model['pricing']['input']<=2 and model['pricing']['output']<=10 and model['pricing']['cache_write']<=2.5
    schedule=[];rng=random.Random(config['ordering_seed']);rng.shuffle(cases)
    for case in cases:
        conditions=list(config['conditions']);rng.shuffle(conditions)
        schedule += [{'case':case['id'],'condition':condition} for condition in conditions]
    metadata={'config':config,'schedule':schedule,'cases':cases,'model':model,'image_id':image,
              'validation_sha256':hashlib.sha256((ROOT/'results/expanded_screening_summary.json').read_bytes()).hexdigest(),
              'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'system_prompt_sha256':hashlib.sha256(SYSTEM.encode()).hexdigest(),
              'prior_pilot_cost_usd':1.40085}
    (output/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
    expected={};controls=[]
    def check(case):
        results=[];reference=None
        for variant,want in [('stabilized_fixed',True),('stabilized_buggy',False)]:
            name=case['id']+'-'+variant;source=prepare(case,variant,args.run_name+'-control-'+name)
            record=grade(case,files(source/'tree',case['production_paths']),args.run_name+'-control-grade-'+name,
                         output/('control-'+name),image,reference)
            if record['independent_tests_resolved']!=want:raise RuntimeError('Evaluator control failed: '+name)
            if want:reference=record
            results.append({'case':case['id'],'variant':variant,'expected_resolved':want,'grade':record})
        print(case['id'],'CONTROLS PASS',flush=True)
        return case['id'],reference,results
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for case_id,reference,results in pool.map(check,cases):expected[case_id]=reference;controls+=results
    (output/'evaluator_controls.json').write_text(json.dumps(controls,indent=2)+'\n')
    results=[];by_id={c['id']:c for c in cases};stop=threading.Event()
    with concurrent.futures.ThreadPoolExecutor(max_workers=config['workers']) as pool:
        jobs={pool.submit(trajectory,by_id[item['case']],item['condition'],config,client,output,image,expected[item['case']],stop):item for item in schedule}
        for job in concurrent.futures.as_completed(jobs):
            item=jobs[job]
            try:results.append(job.result())
            except Exception as error:
                stop.set();results.append({'case':item['case'],'condition':item['condition'],'infrastructure_error':type(error).__name__+': '+str(error)})
            (output/'summary.json').write_text(json.dumps({'scope':config['scope'],'results':results},indent=2)+'\n')
    print(json.dumps({'trajectories':len(results),'resolved':sum(r.get('grade',{}).get('independent_tests_resolved',False) for r in results),
                      'new_spent_or_reserved_usd':sum(r['charged_or_reserved_usd'] for r in client.records)},indent=2))


if __name__=='__main__':main()
