import csv,html,json,pathlib,statistics,collections
ROOT=pathlib.Path(__file__).resolve().parent
from task_titles import TITLES

def avg(v):return round(statistics.mean(v),2) if v else None
def med(v):return round(statistics.median(v),2) if v else None

def summary(run):
    groups=collections.defaultdict(list)
    for r in run['attempts']:groups[(r['id'],r['mode'])].append(r)
    init=[v[0] for v in groups.values()];final=[max(v,key=lambda x:(x['evaluation']['passed'],x['evaluation']['score'])) for v in groups.values()]
    def stats(rows):
        n=len(rows); ev=[r['evaluation'] for r in rows]; p=sum(e['passed'] for e in ev); tests=sum(e['total_tests'] for e in ev);valid=[e for e in ev if e['syntax'] is not None];vals=lambda k:[r['response'][k] for r in rows if r['response'].get(k) is not None]
        return dict(n=n,pass_count=p,pass_percent=round(100*p/n,2) if n else None,score=avg([e['score'] for e in ev]),syntax_percent=round(100*sum(e['syntax'] is True for e in valid)/len(valid),2) if valid else None,tests_percent=round(100*sum(e['passed_tests'] for e in ev)/tests,2) if tests else None,latency_mean=avg(vals('seconds')),latency_median=med(vals('seconds')),generation_mean=avg(vals('generation_tps')),generation_median=med(vals('generation_tps')),prefill_mean=avg(vals('prefill_tps')),prefill_median=med(vals('prefill_tps')),prompt_tokens=sum(vals('prompt_tokens')),completion_tokens=sum(vals('completion_tokens')),reasoning_tokens=sum(vals('reasoning_tokens')) if vals('reasoning_tokens') else None)
    result={'planned':len(run['planned']),'completed':len(groups),'attempts':len(run['attempts']),'first':stats(init),'best':stats(final),'recovered':sum(not v[0]['evaluation']['passed'] and any(x['evaluation']['passed'] for x in v[1:]) for v in groups.values()),'initial_failures':sum(not v[0]['evaluation']['passed'] for v in groups.values()),'by_mode':{},'by_category':{},'by_difficulty':{}}
    for field in ('mode','category','difficulty'):
        for value in sorted({r[field] for r in init}):result['by_'+field][value]={'first':stats([r for r in init if r[field]==value]),'best':stats([r for r in final if r[field]==value])}
    return result

DISPLAY_NAMES = {'Bash e Linux': 'Bash and Linux', 'Sicurezza': 'Security', 'Docker e Compose': 'Docker and Compose', 'facile': 'easy', 'intermedio': 'intermediate', 'avanzato': 'advanced', 'molto complesso': 'very complex'}
def display(x):return DISPLAY_NAMES.get(x, x) if isinstance(x, str) else x
def esc(x):return html.escape(str(display(x)),quote=True)

def publish(run):
    s=summary(run);r=ROOT/'results';p=ROOT/'reports';r.mkdir(exist_ok=True);p.mkdir(exist_ok=True);rid=ROOT/'runs'/run['run_id'];rid.mkdir(exist_ok=True)
    def save(path,content):
        temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(content);temp.replace(path)
    save(r/'results.json',json.dumps({'summary':s,**run},ensure_ascii=False,indent=2));save(rid/'summary.json',json.dumps(s,ensure_ascii=False,indent=2))
    cols=['id','category','difficulty','mode','attempt','status','passed','score','passed_tests','total_tests','syntax','seconds','ttft','prompt_tokens','completion_tokens','reasoning_tokens','prefill_tps','generation_tps','peak_vram_mib','peak_ram_mib','peak_gpu_temp','peak_gpu_watts','peak_gpu_util']
    import io
    out=io.StringIO();w=csv.DictWriter(out,fieldnames=cols,extrasaction='ignore');w.writeheader()
    for x in run['attempts']:w.writerow({**x,**x['evaluation'],**x['response']})
    save(r/'results.csv',out.getvalue());save(rid/'results.csv',out.getvalue())
    header=['# Coding benchmark','',f'Run {run["run_id"]} · {run["status"]} · model {run["model"]["id"]}','',f'Progress: {s["completed"]}/{s["planned"]} exercise/mode combinations; {s["attempts"]} requests.',f'Pass@1: {s["first"]["pass_percent"]}% ({s["first"]["pass_count"]}/{s["first"]["n"]}); initial score {s["first"]["score"]}/100.',f'Best pass rate: {s["best"]["pass_percent"]}%; recovered {s["recovered"]}/{s["initial_failures"]} initial failures.','', '## Methodology','', 'Exercises and reference oracles were prepared before inference. Python, Bash and SQL run in network-isolated containers with a non-root user, read-only filesystem, cap-drop ALL, no-new-privileges and CPU/RAM/process limits. Compose is checked as declarative configuration without deploying services. Correctness and edge cases are tested directly; readability, security and efficiency use explicit automated proxies. Backend errors and truncated responses are recorded separately from functional failures.','', '## Results by mode, category and difficulty','']
    for field in ('mode','category','difficulty'):
        header.extend(['| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |','|---|---:|---:|---:|---:|---:|---:|'])
        for key,v in s['by_'+field].items():
            a=v['first'];b=v['best'];header.append(f'|{display(key)}|{a["n"]}|{a["pass_percent"]}|{a["score"]}|{b["pass_percent"]}|{a["prefill_mean"]}|{a["generation_mean"]}|')
        header.append('')
    comparison=[]
    if run.get('baseline_run'):
        baseline=json.loads((ROOT/'runs'/run['baseline_run']/'run.json').read_text())
        keys={(x['id'],x['mode']) for x in run['attempts']} & {(x['id'],x['mode']) for x in baseline['attempts']}
        for mode in sorted({mode for _,mode in keys}):
            for dataset in (baseline,run):
                filtered={**dataset,'attempts':[x for x in dataset['attempts'] if (x['id'],x['mode']) in keys and x['mode']==mode]}
                stats=summary(filtered)
                first,best=stats['first'],stats['best']
                comparison.append([dataset['model']['id'],mode,first['n'],first['pass_percent'],best['pass_percent'],first['score'],first['prefill_mean'],first['generation_mean']])
        header.extend(['## Comparison on common exercises and modes','','| Model | Mode | N | Pass@1 % | Final pass rate % | Score | Prefill t/s | Generation t/s |','|---|---|---:|---:|---:|---:|---:|---:|'])
        header.extend('|'+ '|'.join(map(str,row))+'|' for row in comparison)
        header.extend(['','Speed may depend on prefix caching, configured context and request order. Each model uses its own inference configuration.',''])
    if run.get('parameters',{}).get('adapter')=='colibri':
        header.extend(['Colibri speeds are client-side estimates from usage and streaming timestamps. Prefill includes HTTP latency and prefix caching. FreeToken server measurements use a different timing method.',''])
    header.extend(['## Results per attempt','','| ID | Mode | Attempt | Status | Test | Score | Prefill t/s | Generation t/s |','|---|---|---:|---|---:|---:|---:|---:|'])
    for x in run['attempts']:
        e=x['evaluation'];v=x['response'];header.append(f'|{x["id"]}|{x["mode"]}|{x["attempt"]}|{x["status"]}|{e["passed_tests"]}/{e["total_tests"]}|{e["score"]}|{v["prefill_tps"]}|{v["generation_tps"]}|')
    header+=['','## Limitations','', 'Synthetic independent tests in a restricted environment. Scores do not certify professional suitability. Windows and PowerShell are outside scope. Compose exercises do not deploy real Docker stacks. Automated proxies cannot establish the absence of vulnerabilities.']
    markdown='\n'.join(header)+'\n';save(p/'benchmark_report.md',markdown);save(rid/'benchmark_report.md',markdown)
    # Offline HTML. All model-origin text is escaped before rendering.
    style='body{font-family:system-ui;margin:2rem auto;max-width:1250px;padding:0 1rem;background:#101820;color:#e3eaf0}h1,h2{color:#fff}a{color:#8fdef0}table{width:100%;border-collapse:collapse;font-size:.88rem}td,th{border-bottom:1px solid #35454f;text-align:left;padding:.45rem}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#182630;padding:1rem}details{border-bottom:1px solid #35454f;padding:.5rem}meter{width:10rem}.cards{display:flex;flex-wrap:wrap;gap:1rem}.card{background:#20323f;padding:1rem;border-radius:.5rem;min-width:10rem}.pass{color:#76dc9a}.fail{color:#ff9797}'
    import math
    cs=list(s['by_category']);points=[];labels=[];center=160;radius=112
    for i,k in enumerate(cs):
        theta=2*math.pi*i/max(1,len(cs))-math.pi/2;value=(s['by_category'][k]['first']['score'] or 0)/100;points.append(f'{center+radius*value*math.cos(theta):.1f},{center+radius*value*math.sin(theta):.1f}');labels.append(f'<text x="{center+(radius+23)*math.cos(theta):.1f}" y="{center+(radius+23)*math.sin(theta):.1f}" text-anchor="middle" fill="#d5e0e5" font-size="9">{esc(k)}</text>')
    radar='<svg viewBox="0 0 320 320" width="360" role="img" aria-label="Category score radar">'+''.join(f'<circle cx="160" cy="160" r="{r}" fill="none" stroke="#435563"/>' for r in (28,56,84,112))+'<polygon points="'+' '.join(points)+'" fill="#367c9f88" stroke="#8fdef0"/>'+''.join(labels)+'</svg>'
    page='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Coding benchmark</title><style>'+style+'</style><h1>Coding benchmark · '+esc(run['model']['id'])+'</h1><p>'+esc(run['run_id'])+' · '+esc(run['status'])+'</p><div class="cards">'+''.join(f'<div class="card">{esc(k)}<h2>{esc(v)}</h2></div>' for k,v in [('Progress',f'{s["completed"]}/{s["planned"]}'),('Pass@1',f'{s["first"]["pass_percent"]}%'),('Score',s['first']['score']),('After self-correction',f'{s["best"]["pass_percent"]}%')])+'</div><h2>Skills</h2>'+radar
    for field in ('mode','category','difficulty'):
        page+=f'<h2>{esc(field)}</h2><table><tr><th>Group</th><th>N</th><th>Pass@1</th><th>Score</th><th>Final pass rate</th><th>Prefill t/s</th><th>Generation t/s</th></tr>'
        for key,v in s['by_'+field].items():
            a=v['first'];b=v['best'];page+='<tr>'+''.join(f'<td>{esc(x)}</td>' for x in [key,a['n'],a['pass_percent'],a['score'],b['pass_percent'],a['prefill_mean'],a['generation_mean']])+'</tr>'
        page+='</table>'
    if comparison:
        page+='<h2>Comparison on common exercises and modes</h2><table><tr><th>Model</th><th>Mode</th><th>N</th><th>Pass@1 %</th><th>Final pass rate %</th><th>Score</th><th>Prefill t/s</th><th>Generation t/s</th></tr>'
        for row in comparison:page+='<tr>'+''.join(f'<td>{esc(value)}</td>' for value in row)+'</tr>'
        page+='</table>'
    page+='<h2>Exercise details and telemetry</h2>'
    for x in run['attempts']:
        e=x['evaluation'];v=x['response'];page+=f'<details><summary class="{"pass" if e["passed"] else "fail"}">{esc(x["id"]+" "+x["mode"])} #{x["attempt"]} · {e["passed_tests"]}/{e["total_tests"]} · {e["score"]}/100 · prefill {esc(v["prefill_tps"])} · generation {esc(v["generation_tps"])}</summary>'
        for label,data in [('Exercise description (English)',TITLES.get(x['id'],x['id'])),('Original prompt (Italian)',x['prompt']),('Original response',v['content']),('Reasoning',v['reasoning_content']),('Code',x['code']),('Tests and metrics',json.dumps({'evaluation':e,'response':{k:i for k,i in v.items() if k not in ('content','reasoning_content')}},ensure_ascii=False,indent=2)),('Hardware samples',json.dumps(x['hardware'],ensure_ascii=False,indent=2))]:page+=f'<h3>{label}</h3><pre>{esc(data)}</pre>'
        page+='</details>'
    page+='<h2>Configuration, methodology and summary</h2><pre>'+esc(markdown+'\n'+json.dumps({k:v for k,v in run.items() if k not in ('attempts',)},ensure_ascii=False,indent=2))+'</pre></html>'
    save(p/'benchmark_report.html',page);save(rid/'benchmark_report.html',page)


def publish_comparison(runs, output):
    """Compare each model/mode on the same exercises with the original scoring."""
    if len({run['dataset_sha256'] for run in runs}) != 1:
        raise ValueError('Benchmark datasets differ')
    series = []
    for run in runs:
        for mode in sorted({row['mode'] for row in run['attempts']}):
            attempts = [row for row in run['attempts'] if row['mode'] == mode and row['status'] != 'safety']
            if attempts:
                series.append((run, mode, attempts))
    common = set.intersection(*[{row['id'] for row in attempts} for _, _, attempts in series]) if series else set()
    if not common:
        raise ValueError('No common exercises')
    views = []
    for run, mode, attempts in series:
        attempts = [row for row in attempts if row['id'] in common]
        results = summary({**run, 'attempts': attempts, 'planned': sorted(common)})
        groups = collections.defaultdict(list)
        for row in attempts:
            groups[row['id']].append(row)
        best = {key: max(rows, key=lambda row: (row['evaluation']['passed'], row['evaluation']['score'])) for key, rows in groups.items()}
        views.append({'run': run, 'mode': mode, 'summary': results, 'groups': groups, 'best': best,
                      'label': f"{run['model']['id']} · {mode}"})
    labels = collections.Counter(v['label'] for v in views)
    for view in views:
        if labels[view['label']] > 1:
            view['label'] += ' · ' + view['run']['run_id']
    def table(headers, rows):
        return '<table><thead><tr>'+''.join(f'<th>{esc(h)}</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{esc(value)}</td>' for value in row)+'</tr>' for row in rows)+'</tbody></table>'
    def pct(value):
        return f'{value:.2f}%' if value is not None else 'n/a'
    def strongest(view):
        result = view['summary']
        return (result['best']['pass_count'], result['best']['score'], result['first']['pass_count'])
    leaders = [max((view for view in views if view['run'] is run), key=strongest) for run in runs if any(view['run'] is run for view in views)]
    css = '''body{font-family:system-ui,sans-serif;max-width:1250px;margin:2rem auto;padding:0 1rem;background:#f6f7fa;color:#17233b}h1{font-size:2rem}h2{margin-top:2rem}p{line-height:1.55}.cards{display:flex;flex-wrap:wrap;gap:1rem}.card{flex:1;background:white;border:1px solid #d6deea;border-radius:10px;padding:1.2rem;min-width:220px}.metric{font-size:2.4rem;font-weight:700;color:#16644c}meter{width:100%;height:1.1rem}table{border-collapse:collapse;width:100%;background:white;font-size:.88rem;margin:.75rem 0}th,td{text-align:left;padding:.6rem;border-bottom:1px solid #e0e5ed}th{background:#e8eef5}small{color:#425470}a{color:#1753a1}'''
    page = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Qwen coding comparison</title><style>'+css+'</style></head><body><h1>Qwen coding comparison</h1>'
    page += f'<p>{len(common)} common exercises with identical data and reference oracles. Each model’s best mode is selected by exercises passed after retry, score, and Pass@1.</p><div class="cards">'
    for view in leaders:
        best = view['summary']['best']; first = view['summary']['first']
        page += f'<article class="card"><strong>{esc(view["label"])}</strong><div class="metric">{pct(best["pass_percent"])}</div><meter min="0" max="100" value="{best["pass_percent"]}"></meter><p>{best["pass_count"]}/{best["n"]} exercises passed after retry<br>Pass@1 {pct(first["pass_percent"])} · final score {best["score"]}/100</p></article>'
    page += '</div><h2>Results by mode</h2>'
    rows = []
    for view in views:
        s = view['summary']; first = s['first']; best = s['best']
        rows.append([view['label'], first['n'], pct(first['pass_percent']), pct(best['pass_percent']), first['score'], best['score'], s['attempts'], first['prefill_mean'], first['generation_mean'], first['latency_mean']])
    page += table(['Model and mode','N','Pass@1','Final pass rate','Initial score','Final score','Requests','Prefill t/s','Generation t/s','Mean latency (s)'], rows)
    page += '<p>Common-mode comparisons use identical exercises and oracles. Response budgets are listed in the configurations. Speeds are first-attempt means; cache, quantization, context and kernels may differ. Colibri uses client estimates from usage and streaming; FreeToken uses server measurements. Supplemental 16K runs are outside the main matrix.</p>'
    if any(v['run'].get('parameters',{}).get('adapter')=='colibri' for v in views):
        def client_rates(view):
            first=[group[0]['response'] for group in view['groups'].values()]
            prefill=[r['prompt_tokens']/r['ttft'] for r in first if r.get('prompt_tokens') and r.get('ttft')]
            generation=[r['estimated_generation_tps'] for r in first if r.get('estimated_generation_tps') is not None]
            return [view['label'],avg(prefill),avg(generation)]
        page+='<h2>Client-side speed estimates using the same method</h2><p>Prefill = input tokens / TTFT; generation = (output tokens − 1) / interval between first and last delta. Prefill includes caching and HTTP overhead.</p>'+table(['Model and mode','Prefill t/s','Generation t/s'],[client_rates(v) for v in views])
    for field, title in [('category','Category'), ('difficulty','Difficulty')]:
        page += f'<h2>{title}</h2>'
        keys = sorted({key for view in views for key in view['summary']['by_'+field]})
        page += table([title]+[view['label'] for view in views], [[key]+[f"{v['summary']['by_'+field][key]['first']['pass_count']}/{v['summary']['by_'+field][key]['first']['n']} → {v['summary']['by_'+field][key]['best']['pass_count']}/{v['summary']['by_'+field][key]['best']['n']}" for v in views] for key in keys])
    page += '<h2>Exercise details</h2><p>Each cell shows first-attempt pass status, best score and checks passed after retry.</p>'
    rows = []
    for key in sorted(common):
        row = [key]
        for view in views:
            first = view['groups'][key][0]['evaluation']; best = view['best'][key]['evaluation']
            row.append(f"{'PASS' if first['passed'] else 'FAIL'} → {best['passed_tests']}/{best['total_tests']} · {best['score']}/100")
        rows.append(row)
    page += table(['ID']+[view['label'] for view in views], rows)
    page += '<h2>Configurations and original reports</h2>'
    for run in runs:
        context = run['model'].get('context_length', run['model'].get('max_model_len', 'n/a'))
        page += f'<p><strong>{esc(run["model"]["id"])}</strong> · {esc(run.get("quantization"))} · context {esc(context)} · high output budget {esc(run.get("parameters",{}).get("thinking_tokens"))} token · status {esc(run["status"])} · <a href="../runs/{esc(run["run_id"])}/benchmark_report.html">Run report</a></p>'
    page += '</body></html>'
    output = pathlib.Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix+'.tmp')
    temporary.write_text(page)
    temporary.replace(output)
