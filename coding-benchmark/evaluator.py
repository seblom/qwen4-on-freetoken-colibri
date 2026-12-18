import json, pathlib, subprocess, tempfile, time, uuid, os, re, ast, selectors
ROOT=pathlib.Path(__file__).resolve().parent
IMAGE='python:3.11-slim-bullseye'

def sandbox(args, data='', candidate=None, timeout=8):
    name='coding-bench-'+uuid.uuid4().hex[:16]
    cmd=['docker','run','--rm','--pull','never','--name',name,'--label','project=coding-benchmark','--network','none','--read-only','--user','65534:65534','--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','32','--memory','128m','--memory-swap','128m','--cpus','1','--ulimit','fsize=65536:65536','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=16m','-i','-e','PYTHONDONTWRITEBYTECODE=1','-e','LC_ALL=C.UTF-8','-v',f'{ROOT}/sandbox_runner.py:/runner.py:ro']
    if candidate:cmd+=['-v',f'{candidate}:/candidate:ro']
    cmd += [IMAGE,*args]
    t=time.monotonic()
    with tempfile.TemporaryFile() as source:
        source.write(data.encode());source.seek(0)
        proc=subprocess.Popen(cmd,stdin=source,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        raw=bytearray();reason=None
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout,selectors.EVENT_READ)
            while True:
                remaining=timeout-(time.monotonic()-t)
                if remaining<=0:reason='execution timeout';break
                if not selector.select(remaining):reason='execution timeout';break
                chunk=os.read(proc.stdout.fileno(),min(4096,65537-len(raw)))
                if not chunk:break
                raw.extend(chunk)
                if len(raw)>65536:reason='output limit exceeded';break
        if reason:
            subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=10);proc.kill();proc.wait();return dict(ok=False,error=reason,seconds=time.monotonic()-t)
        try:proc.wait(timeout=max(0.1,timeout-(time.monotonic()-t)))
        except subprocess.TimeoutExpired:
            subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=10);proc.kill();proc.wait();return dict(ok=False,error='execution timeout',seconds=time.monotonic()-t)
    return dict(ok=proc.returncode==0,returncode=proc.returncode,output=raw.decode('utf-8','replace'),seconds=time.monotonic()-t)

def verify_isolation():
    probe='import os,json; print(json.dumps({"uid":os.getuid(),"net":os.listdir("/sys/class/net"),"socket":os.path.exists("/var/run/docker.sock"),"security":[x for x in open("/proc/self/status") if x.startswith(("CapEff:","NoNewPrivs:"))]}))'
    result=sandbox(['python','-c',probe]); d=json.loads(result['output']); assert d['uid']==65534 and d['net']==['lo'] and not d['socket'];assert '0000000000000000' in d['security'][0] and '1' in d['security'][1]; return d

def extract(content,kind):
    blocks=re.findall(r'```([^\n`]*)\n(.*?)```',content,re.S)
    if blocks:
        prefer={'python':('python','py'),'bash':('bash','sh','shell'),'sql':('sql',),'compose':('json','yaml','yml')}[kind]
        for lang,code in blocks:
            if lang.strip().lower() in prefer:return code
        return blocks[0][1]
    return content.strip()+'\n'

def subset(actual,expected):
    if isinstance(expected,dict):
        if not isinstance(actual,dict):return False
        for k,v in expected.items():
            if k=='$absent':
                for path in v:
                    obj=actual
                    for part in path.split('.'):
                        if not isinstance(obj,dict) or part not in obj:break
                        obj=obj[part]
                    else:return False
            elif k not in actual or not subset(actual[k],v):return False
        return True
    if isinstance(expected,list):return isinstance(actual,list) and len(actual)==len(expected) and all(subset(x,y) for x,y in zip(actual,expected))
    return type(actual)==type(expected) and actual==expected

def evaluate(task,code,path):
    kind=task['kind']; results=[]; syntax=None
    if kind=='compose':
        try: obj=json.loads(code); syntax=isinstance(obj,dict) and isinstance(obj.get('services'),dict)
        except (ValueError,TypeError): obj=None;syntax=False
        for case in task['cases']:
            ok=syntax and subset(obj,case['expected']);results.append(dict(ok=bool(ok),edge=case['edge'],error=None if ok else 'Compose semantic contract mismatch',seconds=0))
    else:
        if kind in ('python','bash'):
            test=sandbox(['python','/runner.py','syntax','/candidate'] if kind=='python' else ['bash','-n','/candidate'],candidate=path);syntax=test['ok']
        for case in task['cases']:
            if syntax is False:results.append(dict(ok=False,edge=case['edge'],error='syntax invalid',seconds=0));continue
            args=['bash','/candidate'] if kind=='bash' else ['python','/runner.py',kind,'/candidate']; data=case['input'] if kind=='bash' else json.dumps(case['input'],ensure_ascii=False)
            result=sandbox(args,data,path); value=result.get('output','');ok=result['ok']; error=result.get('error')
            if ok:
                try:actual=value if kind=='bash' else json.loads(value);ok=actual==case['expected'];error=None if ok else 'Output mismatch'
                except ValueError:ok=False;error='Output is not valid JSON'
            elif not error:error='Runtime error: '+value[-400:]
            results.append(dict(ok=ok,edge=case['edge'],error=error,seconds=result['seconds'],actual=value[:2000]))
        if kind=='sql':syntax=any(x['ok'] or x.get('error')=='Output mismatch' for x in results)
    basic=[x for x in results if not x['edge']];edge=[x for x in results if x['edge']]; n=sum(x['ok'] for x in results)
    functional=60*sum(x['ok'] for x in basic)/len(basic);limits=15*sum(x['ok'] for x in edge)/len(edge)
    # Transparent automated proxies, not subjective expert judgment. No points if unusable syntax.
    maintainability=0;security=0;efficiency=0
    if syntax:
        maintainability=5*(len(code.splitlines())<=150)+5*(max(map(len,code.splitlines()),default=0)<=180)
        risky=bool(re.search(r'\b(eval|exec|sudo)\s*\(|\bshell\s*=\s*True|/var/run/docker\.sock|\bchmod\s+777',code));security=0 if risky else 10
        efficiency=5 if all(x['ok'] for x in results) and max(x['seconds'] for x in results)<4 else 0
    return dict(syntax=syntax,passed=bool(results) and n==len(results),passed_tests=n,total_tests=len(results),tests=results,score=round(functional+limits+maintainability+security+efficiency,2),rubric=dict(functional=functional,edge=limits,maintainability_proxy=maintainability,security_proxy=security,efficiency_proxy=efficiency),verification='Compose semantic contract (no runtime deployment)' if kind=='compose' else 'isolated execution')

if __name__=='__main__':print(verify_isolation())
