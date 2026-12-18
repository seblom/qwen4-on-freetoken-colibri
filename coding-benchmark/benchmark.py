#!/usr/bin/env python3
import argparse, csv, datetime, hashlib, json, os, pathlib, re, statistics, shutil, subprocess, sys, threading, time, urllib.error, urllib.request
ROOT=pathlib.Path(__file__).resolve().parent; PROJECT=ROOT.parent
sys.path.insert(0,str(ROOT/'private')); from exercises import TASKS
sys.path.insert(0,str(PROJECT/'lib')); from hardware_monitor import sample
from evaluator import evaluate,extract,verify_isolation
from reporting import publish
QUICK=['P01','P08','B01','B10','S03','D08','R04','C03','X03','X05']
SYSTEM='You are a coding contestant. Return only one complete code artifact in a fenced code block with the requested language, without explanation. Do not access external resources. Use only APIs permitted by the task.'

def atomic(path,data):
    p=path.with_suffix(path.suffix+'.tmp');p.write_text(json.dumps(data,ensure_ascii=False,indent=2));p.replace(path)

def get(base,path):
    with urllib.request.urlopen(base+path,timeout=10) as r:return json.load(r)

def prompt(t):
    interface={'python':'Python 3.11 standard library only. Implement function solve(data) accepting JSON-compatible input and returning JSON-compatible output. Do not read stdin or print.','bash':'Bash 5.1 script, standard Linux tools available. Read stdin and write exactly the requested textual output to stdout. No network.','sql':'Return one read-only SQLite SELECT query (SQLite 3.34+). All tables already exist. Output columns in specified order.','compose':'Return a single JSON object representing the Compose configuration. JSON is a valid YAML subset. Use exactly the explicitly requested field shapes. No code or Markdown other than the JSON code fence.'}[t['kind']]
    return interface+'\n\n'+t['description']+('\n\nExisting implementation to fix/refactor:\n```python\n'+t['starter']+'\n```' if t['starter'] else '')

class Telemetry:
    def __init__(self,container):self.container=container;self.samples=[];self.stop=threading.Event();self.error=None;self.critical=None
    def collect(self):
        try:
            s=sample(self.container);self.samples.append(s)
            if s['oom'] or s['swap_io']['oom_kill']>self.samples[0]['swap_io']['oom_kill'] or s['ram_available_mib']<2048 or (s.get('gpu_temp') or 0)>=85 or s['swap_used_mib']-self.samples[0]['swap_used_mib']>512:self.critical='Safety threshold exceeded'
        except Exception as exc:self.error=str(exc)
    def run(self):
        while not self.stop.wait(2):self.collect()
    def __enter__(self):self.collect();self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start();return self
    def __exit__(self,*args):self.stop.set();self.thread.join();self.collect()

class Adapter:
    def __init__(self,a,model):self.a=a;self.model=model
    def complete(self,messages,mode,path):
        a=self.a; body=dict(model=self.model,messages=messages,temperature=a.temperature,top_p=a.top_p,max_tokens=a.thinking_tokens if mode=='high' else a.max_tokens,stream=True,stream_options={'include_usage':True})
        if a.adapter in ('freetoken','colibri'):body['reasoning_effort']=mode
        if a.seed is not None:body['seed']=a.seed
        if a.adapter=='llamacpp' and mode=='high':body['chat_template_kwargs']={'enable_thinking':True}
        atomic(path/'request.json',body)
        profile_before=None
        if a.adapter=='colibri':
            try:profile_before=get(a.base,'/profile').get('seq')
            except (OSError,ValueError):pass
        content=[];reasoning=[];usage={};timings={};finish=None;error=None;first=last=None;start=time.monotonic()
        req=urllib.request.Request(a.base+'/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        with Telemetry(a.container) as mon:
            try:
                with urllib.request.urlopen(req,timeout=a.timeout) as response,(path/'response.sse').open('wb') as raw:
                    for line in response:
                        raw.write(line)
                        if mon.critical:raise RuntimeError(mon.critical)
                        if time.monotonic()-start>a.timeout:raise TimeoutError('request wall timeout')
                        if not line.startswith(b'data:'):continue
                        payload=line[5:].strip()
                        if payload==b'[DONE]':break
                        event=json.loads(payload)
                        if event.get('error'):raise RuntimeError(str(event['error']))
                        usage=event.get('usage') or usage;timings=event.get('timings') or timings
                        for choice in event.get('choices',[]):
                            finish=choice.get('finish_reason') or finish;delta=choice.get('delta',{})
                            for key,target in [('content',content),('reasoning_content',reasoning)]:
                                if delta.get(key):
                                    last=time.monotonic();first=first or last;target.append(delta[key])
            except Exception as exc:error=f'{type(exc).__name__}: {exc}'
        count=usage.get('completion_tokens'); duration=time.monotonic()-start
        if a.adapter=='colibri' and usage:
            # Colibri's OpenAI gateway exposes usage, but no per-token timing fields.
            # Stream arrival timestamps include HTTP and any prefix reuse.
            prompt_count=usage.get('prompt_tokens')
            timings['prompt_per_second']=prompt_count/(first-start) if prompt_count and first and first>start else None
            timings['predicted_per_second']=(count-1)/(last-first) if count and count>1 and first and last>first else None
            timings['source']='client stream estimate'
            try:
                profile=get(a.base,'/profile')
                if profile_before is not None and profile.get('seq',0)>profile_before and profile.get('turns'):
                    turn=profile['turns'][-1]
                    if turn.get('prompt_tokens')==prompt_count and turn.get('completion_tokens')==count:
                        timings['colibri_profile']=turn
            except (OSError,ValueError):pass
        r=dict(content=''.join(content),reasoning_content=''.join(reasoning),usage=usage,timings=timings,finish_reason=finish,error=error,seconds=duration,ttft=first-start if first else None,prompt_tokens=usage.get('prompt_tokens'),completion_tokens=count,reasoning_tokens=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens'),prefill_tps=timings.get('prompt_per_second'),generation_tps=timings.get('predicted_per_second'),estimated_generation_tps=(count-1)/(last-first) if count and count>1 and first and last>first else None,hardware=mon.samples,telemetry_error=mon.error,safety=mon.critical)
        for name,key in [('peak_vram_mib','vram_used_mib'),('peak_ram_mib','ram_used_mib'),('peak_gpu_temp','gpu_temp'),('peak_gpu_watts','gpu_watts'),('peak_gpu_util','gpu_util')]:r[name]=max((s.get(key) or 0 for s in mon.samples),default=None)
        atomic(path/'response.json',r); return r

def container_configuration(container):
    if not container:return None
    try:
        info=json.loads(subprocess.check_output(['docker','inspect',container],text=True))[0]
    except (subprocess.CalledProcessError, ValueError, IndexError):
        return None
    return {'container':container,'image':info['Config']['Image'],'args':info['Config']['Cmd'],'mounts':[{'source':m['Source'],'destination':m['Destination']} for m in info['Mounts']]}

def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['quick','full'],default='full');p.add_argument('--run-id',default=datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));p.add_argument('--resume',action='store_true');p.add_argument('--category',action='append');p.add_argument('--exercise',action='append',help='Exercise ID; repeatable');p.add_argument('--difficulty',action='append');p.add_argument('--base',default='http://127.0.0.1:28080');p.add_argument('--model');p.add_argument('--container',default='qwen4-freetoken');p.add_argument('--adapter',choices=['freetoken','openai','llamacpp','colibri'],default='freetoken');p.add_argument('--thinking',choices=['off','high','both'],default='both');p.add_argument('--max-tokens',type=int,default=4096);p.add_argument('--thinking-tokens',type=int,default=8192);p.add_argument('--temperature',type=float,default=0);p.add_argument('--top-p',type=float,default=1);p.add_argument('--seed',type=int);p.add_argument('--timeout',type=int,default=600);p.add_argument('--retries',type=int,choices=[0,1,2],default=2);p.add_argument('--quantization',default=None);p.add_argument('--baseline-run');p.add_argument('--compare-html',type=pathlib.Path);p.add_argument('--compare',nargs='+',metavar='RUN_ID');a=p.parse_args()
    if a.compare:
        from reporting import summary,publish_comparison
        runs=[]
        for rid in a.compare:
            if not re.fullmatch(r'[A-Za-z0-9_-]+',rid):p.error('invalid run id')
            d=json.loads((ROOT/'runs'/rid/'run.json').read_text())
            if a.thinking!='both':
                d={**d,'attempts':[x for x in d['attempts'] if x['mode']==a.thinking],'planned':[x for x in d['planned'] if x.endswith(':'+a.thinking)]}
            runs.append(d);print(rid,json.dumps(summary(d),ensure_ascii=False))
        if a.compare_html:publish_comparison(runs,a.compare_html)
        return
    if not re.fullmatch(r'[A-Za-z0-9_-]+',a.run_id):p.error('invalid run id')
    if a.adapter=='colibri':a.container=None
    a.base=a.base.rstrip('/');models=get(a.base,'/v1/models');m=next((x for x in models['data'] if not a.model or x['id']==a.model),None)
    if m is None:p.error('model unavailable')
    rid=ROOT/'runs'/a.run_id;rid.mkdir(exist_ok=a.resume); file=rid/'run.json'; digest=hashlib.sha256((ROOT/'private/exercises.py').read_bytes()+(ROOT/'private/reference.py').read_bytes()).hexdigest()
    if file.exists():
        run=json.loads(file.read_text());assert run['dataset_sha256']==digest and run['model']['id']==m['id'];assert run['parameters']==dict(temperature=a.temperature,top_p=a.top_p,seed=a.seed,max_tokens=a.max_tokens,thinking_tokens=a.thinking_tokens,adapter=a.adapter), 'resume inference settings mismatch'
    else:
        configuration=container_configuration(a.container)
        if a.adapter=='colibri':configuration=get(a.base,'/health')
        quantization=a.quantization or 'unspecified'
        if a.quantization is None and m['id']=='Qwen4-35B-A3B' and configuration and any('FlashML-Qwen4-35B-A3B-NVFP4' in mount['source'] for mount in configuration['mounts']):
            quantization='FlashML Qwen4 NVFP4 experts / INT8 dense / FP8 PLE / BF16 vision'
        run=dict(run_id=a.run_id,model=m,health=get(a.base,'/health') if a.adapter in ('freetoken','colibri') else {},base=a.base,configuration=configuration,quantization=quantization,hardware={'cpu':subprocess.check_output(['lscpu'],text=True),'gpu':subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv'],text=True),'ram':subprocess.check_output(['free','-h'],text=True)},dataset_sha256=digest,parameters=dict(temperature=a.temperature,top_p=a.top_p,seed=a.seed,max_tokens=a.max_tokens,thinking_tokens=a.thinking_tokens,adapter=a.adapter),isolation=verify_isolation(),attempts=[],status='running',planned=[])
    selected=[t for t in TASKS if (a.mode=='full' or t['id'] in QUICK) and (not a.exercise or t['id'] in a.exercise) and (not a.category or t['category'] in a.category) and (not a.difficulty or t['difficulty'] in a.difficulty)]
    modes=['off','high'] if a.thinking=='both' else [a.thinking]
    if a.adapter=='freetoken' and 'high' in modes and 'high' not in m.get('supported_reasoning_efforts',[]):modes.remove('high');run['thinking_unavailable']=True
    if not modes:p.error('The model does not support the requested reasoning mode')
    if a.baseline_run:
        if not re.fullmatch(r'[A-Za-z0-9_-]+',a.baseline_run):p.error('invalid baseline run id')
        baseline=json.loads((ROOT/'runs'/a.baseline_run/'run.json').read_text())
        if baseline['dataset_sha256']!=digest:p.error('Baseline dataset differs')
        run['baseline_run']=a.baseline_run
    # Preserve incomplete safety attempts outside scored attempts for safe resume.
    if a.resume:
        interrupted=[r for r in run['attempts'] if r['status']=='safety']
        for r in interrupted:
            artifact=ROOT/r['artifact']; saved=rid/'interrupted-artifacts'/f'{artifact.name}-{time.time_ns()}';saved.parent.mkdir(exist_ok=True);shutil.move(str(artifact),str(saved));r['artifact']=str(saved.relative_to(ROOT))
        run.setdefault('interruptions',[]).extend(interrupted);run['attempts']=[r for r in run['attempts'] if r['status']!='safety']
    run['planned']=sorted(set(run['planned'])|{f'{t["id"]}:{mode}' for mode in modes for t in selected});run['status']='running';atomic(file,run);publish(run)
    adapter=Adapter(a,m['id'])
    try:
        for mode in modes:
            for task in selected:
                old=[r for r in run['attempts'] if r['id']==task['id'] and r['mode']==mode]; messages=[{'role':'system','content':SYSTEM},{'role':'user','content':prompt(task)}]
                for record in old:
                    if not record['evaluation']['passed']:messages.extend([{'role':'assistant','content':record['response']['content']},{'role':'user','content':record['feedback']}])
                if old and (old[-1]['evaluation']['passed'] or len(old)>=a.retries+1):continue
                if old and old[-1].get('status') in ('backend_error','truncated','safety'):continue
                for number in range(len(old)+1,a.retries+2):
                    path=rid/f'{task["id"]}-{mode}-{number}';path.mkdir(exist_ok=True)
                    response=adapter.complete(messages,mode,path);code=extract(response['content'],task['kind']); codepath=path/'candidate.txt';codepath.write_text(code);os.chmod(codepath,0o644)
                    status='evaluated'; evaluation=dict(passed=False,score=0,syntax=None,passed_tests=0,total_tests=len(task['cases']),tests=[])
                    if response['safety']:status='safety'
                    elif response['error']:status='backend_error'
                    elif response['finish_reason']=='length':status='truncated'
                    else:evaluation=evaluate(task,code,codepath)
                    feedback='Tests failed: '+('; '.join(f'case {i+1}: {x.get("error")}' for i,x in enumerate(evaluation['tests']) if not x['ok']) or status)+'. Return a complete corrected artifact. Hidden test inputs and expected answers are withheld.'
                    record=dict(id=task['id'],category=task['category'],difficulty=task['difficulty'],kind=task['kind'],mode=mode,attempt=number,status=status,prompt=prompt(task),response={k:v for k,v in response.items() if k!='hardware'},hardware=response['hardware'],code=code,evaluation=evaluation,feedback=feedback,artifact=str(path.relative_to(ROOT)))
                    run['attempts'].append(record);atomic(file,run);publish(run)
                    print(f'{task["id"]} {mode} #{number} {status} {evaluation["passed_tests"]}/{evaluation["total_tests"]} score={evaluation["score"]} prefill={response["prefill_tps"]} tok/s generation={response["generation_tps"]} tok/s',flush=True)
                    if status=='safety':raise RuntimeError('Hardware threshold; benchmark stopped, server preserved')
                    if status!='evaluated' or evaluation['passed']:break
                    messages.extend([{'role':'assistant','content':response['content']},{'role':'user','content':feedback}])
        run['status']='completed'
    except BaseException:
        run['status']='interrupted';raise
    finally:atomic(file,run);publish(run)
if __name__=='__main__':main()
