import argparse,csv,datetime,html,json,pathlib,statistics,subprocess,sys,time
from query_client import completion,model_id,api
from context_test import prompt_for,MARKERS
from vision_test import vision_cases,messages
from hardware_monitor import Monitor

ROOT=pathlib.Path(__file__).resolve().parents[1]


def report(rows,stamp):
    path=ROOT/'results'/('benchmark-'+stamp)
    path.with_suffix('.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    keys=['case','strategy','fetch','threads','cache','seconds','ttft','input_tokens','output_tokens','generation_tps','prefill_server_tps','generation_server_tps','prefill_estimate_tps','correct','error','peak_vram_mib','peak_ram_mib','peak_swap_mib','peak_temp','peak_watts']
    with path.with_suffix('.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore'); writer.writeheader(); writer.writerows(rows)
    lines=['# Benchmark Qwen4','', 'Estimated prefill = input tokens / TTFT. Generation estimated from the first to last SSE delta using API usage.','', '| '+ ' | '.join(keys)+' |','|'+'---|'*len(keys)]
    for row in rows: lines.append('| '+' | '.join(str(row.get(k,'')) for k in keys)+' |')
    values=[r['seconds'] for r in rows if r.get('seconds') is not None]
    if values: lines+=['',f'Mean latency {statistics.mean(values):.3f} s, median {statistics.median(values):.3f} s.']
    if len(values)>=20: lines.append(f'Empirical P95 {sorted(values)[__import__("math").ceil(.95*len(values))-1]:.3f} s.')
    path.with_suffix('.md').write_text('\n'.join(lines)+'\n')
    bars=''.join(f'<p>{html.escape(str(r.get("case")))} <meter min="0" max="{max(1,max([x.get("generation_tps") or 0 for x in rows],default=1))}" value="{r.get("generation_tps") or 0}"></meter> {r.get("generation_tps") or "n/a"}</p>' for r in rows)
    path.with_suffix('.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Benchmark Qwen4</title><h1>Generation tokens/s</h1>'+bars+'<pre>'+html.escape('\n'.join(lines))+'</pre>')
    print(path)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--quick',action='store_true'); p.add_argument('--full',action='store_true'); p.add_argument('--tune',action='store_true'); p.add_argument('--long-context',action='store_true'); p.add_argument('--context',type=int); p.add_argument('--vision',action='store_true'); p.add_argument('--multimodal-only-context',action='store_true',help='Run only the long-context image test'); p.add_argument('--image',action='append',default=[]); p.add_argument('--port',type=int,default=28080); p.add_argument('--container',default='qwen4-freetoken'); p.add_argument('--timeout',type=int,default=1800); p.add_argument('--min-ram',type=int,default=2048); p.add_argument('--max-swap',type=int,default=512); p.add_argument('--max-temp',type=int,default=85); a=p.parse_args(); base=f'http://127.0.0.1:{a.port}'; rows=[]; stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S'); model=None
    def run(case,msg,expected=None,config=None,limit=128,expected_tokens=None):
        nonlocal model
        row={'case':case,**(config or {}),'expected_tokens':expected_tokens}; print(case,flush=True)
        try:
            if model is None: model=model_id(base,10)
            with Monitor(a.container,a.min_ram,a.max_swap,a.max_temp) as mon:
                result=completion(base,model,msg,limit,0,1,a.timeout); row.update(result)
            row['hardware']=mon.samples
            for key,source in [('peak_vram_mib','vram_used_mib'),('peak_ram_mib','ram_used_mib'),('peak_swap_mib','swap_used_mib'),('peak_temp','gpu_temp'),('peak_watts','gpu_watts')]: row[key]=max((s[source] or 0 for s in mon.samples),default=None)
            if mon.error: raise RuntimeError(mon.error)
            if expected: row['correct']=all(any(option.lower() in result['content'].lower() for option in (x if isinstance(x,tuple) else (x,))) for x in expected)
            if expected_tokens: row['token_delta']=result['input_tokens']-expected_tokens if result['input_tokens'] is not None else None
        except Exception as exc: row['error']=str(exc)
        print(f"{case}: prefill server {row.get('prefill_server_tps', 'n/a')} token/s; server generation {row.get('generation_server_tps', 'n/a')} token/s; TTFT {row.get('ttft','n/a')} s",flush=True)
        rows.append(row); report(rows,stamp)
        if row.get('error'): raise RuntimeError(row['error'])
    def text(config=None):
        for i in range(3 if a.full or a.tune else 1):
            with api(base,'/v1/cache/flush',{},timeout=30) as response: response.read()
            prompt=f'Record {i}. '+('A mixture of experts routes input activations to selected specialized subnetworks. ' * 20)+'Explain in English how a mixture of experts model works, in 120 words.'
            msg=[{'role':'user','content':prompt}]
            run('text cold prefix',msg,config={**(config or {}),'cache':'cold prefix'}); run('text warm prefix',msg,config={**(config or {}),'cache':'warm prefix'})
    try:
        if a.tune:
            for strategy,fetch,threads in [('hybrid',f,8) for f in (-1,0,1,2,3)]+[('offload',-1,8),('hybrid',-1,6),('hybrid',-1,10)]:
                try:
                    subprocess.run([str(ROOT/'s_start_qwen4_freetoken.sh'),'restart','--context',str(a.context or 4096),'--moe-strategy',strategy,'--moe-hybrid-max-fetch',str(fetch),'--moe-cpu-threads',str(threads)],check=True); model=None
                    warm_model=model_id(base,10)
                    completion(base,warm_model,[{'role':'user','content':'Warm-up. '+('Explain mixture of experts. '*40)}],128,0,1,a.timeout)
                    text(dict(strategy=strategy,fetch=fetch,threads=threads))
                except Exception as exc:
                    rows.append(dict(case='tune error',strategy=strategy,fetch=fetch,threads=threads,error=str(exc)))
                    report(rows,stamp)
        elif a.quick or a.full or not any([a.long_context,a.context,a.vision,a.image]): text()
        if a.long_context or a.context:
            for length in ([a.context] if a.context else [4096,8192,16384,32768,65536,98304,131072,132000,135168,262144]):
                data=prompt_for(a.container,length)
                if not a.multimodal_only_context:
                    run(f'context {length}',[{'role':'user','content':data['prompt']}],MARKERS,limit=128,expected_tokens=data['expected_tokens'])
                    if not rows[-1].get('correct'): break
                if a.vision or a.multimodal_only_context:
                    prompt=data['prompt']+'\nAlso name the two colors visible in the image in English.'
                    run(f'context vision {length}',messages(vision_cases(ROOT,a.image)[0][1],prompt),MARKERS+('red','blue'),limit=128)
        if a.vision or a.image or a.full:
            for label,paths,prompt,expected in vision_cases(ROOT,a.image): run(label,messages(paths,prompt),expected)
    finally: report(rows,stamp)

if __name__=='__main__': main()
