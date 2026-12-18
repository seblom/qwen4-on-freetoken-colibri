"""Independent executable reference for input/output tasks; Compose contract is the oracle."""
import collections, csv, io, json, re, unicodedata, posixpath, sqlite3, html, datetime

def reference(id,d):
    if id=='P01': return dict(collections.Counter(s.split(maxsplit=1)[0].upper() for s in d if len(s.split(maxsplit=1))==2 and s.split(maxsplit=1)[0].upper() in ('INFO','WARN','ERROR')))
    if id=='P02':
        c=collections.Counter()
        for r in csv.DictReader(io.StringIO(d)):
            try:
                if r['name']: c[r['name']]+=int(r['amount'])
            except (ValueError,TypeError): pass
        return dict(c)
    if id=='P03':
        r={}
        for x in d:r.setdefault(unicodedata.normalize('NFC',x).casefold(),x)
        return list(r.values())
    if id=='P04':
        r=[]
        for x in set(d[0]):
            try:
                if re.fullmatch(r'\d{4}-\d{2}-\d{2}\.tar\.gz',x): datetime.date.fromisoformat(x[:10]); r.append(x)
            except ValueError: pass
        return sorted(r)[:max(0,len(r)-d[1])]
    if id=='P05':
        def merge(a,b):
            if not isinstance(b,dict):return b
            a=dict(a) if isinstance(a,dict) else {}
            for k,v in b.items():
                if v is None:a.pop(k,None)
                else:a[k]=merge(a.get(k),v)
            return a
        return merge(d['data'],d['patch'])
    if id=='P06':
        r=[]
        for a,b in sorted(d):
            if b<=a:continue
            if r and a<=r[-1][1]:r[-1][1]=max(b,r[-1][1])
            else:r.append([a,b])
        return r
    if id=='P07':
        r=[]
        for u,t in sorted(d['events']):
            if r and r[-1][0]==u and t-r[-1][2]<=d['gap']: r[-1][2]=t;r[-1][3]+=1
            else:r.append([u,t,t,1])
        return r
    if id=='P08':
        deps={x['id']:set(x['deps']) for x in d};r=[]
        while deps:
            ready=sorted(k for k,v in deps.items() if not v-set(r))
            if not ready:return None
            r.append(ready[0]);del deps[ready[0]]
        return r
    if id=='P09':
        r={'ok':False,'attempts':0,'delays':[]}; seq=d['statuses'][:d['max_attempts']]
        for i,s in enumerate(seq):
            r['attempts']+=1
            if 200<=s<300:r['ok']=True;break
            if s!=429 and not 500<=s<600:break
            if i+1<len(seq):r['delays'].append(min(d['cap'],d['base']*2**i))
        return r
    if id=='P10':
        a,b=d['previous'],d['current']; removed=set(a)-set(b); added=set(b)-set(a); pairs=[]
        for old in sorted(removed):
            candidates=sorted(k for k in added if a[old]==b[k])
            if candidates:pairs.append([old,candidates[0]]);added.remove(candidates[0]);removed.remove(old)
        return {'copy':sorted(added|{k for k in set(a)&set(b) if a[k]!=b[k]}),'delete':sorted(removed),'rename':pairs}
    if id.startswith('B'):
        lines=d.splitlines(); rows=[x.split('\t') for x in lines]
        def out(xs):return ''.join(x+'\n' for x in xs)
        if id=='B01':return out(x for x in lines if x.startswith('ERROR '))
        if id=='B02':return out(x.rsplit('/',1)[-1] for x in lines if x)
        if id=='B03':return out(x[0] for x in rows if len(x)==2 and x[1]=='/bin/bash')
        if id=='B04':return out(f'{a}\t{b}' for a,b in sorted(((x[0],int(x[1])) for x in rows if len(x)==2 and x[1].isdigit() and 85<=int(x[1])<=100),key=lambda x:(-x[1],x[0])))
        if id=='B05':
            c=collections.Counter()
            for x in rows:
                if len(x)==2 and x[0] and x[1].isdigit():c[x[0]]+=int(x[1])
            return out(f'{k}\t{v}' for k,v in sorted(c.items()))
        if id=='B06':
            c=collections.Counter(x[1] for x in rows if len(x)==3 and x[2]=='ERROR');return out(f'{k}\t{v}' for k,v in sorted(c.items()))
        if id=='B07':return out(sorted({x for x in lines if re.fullmatch(r'\d{8}-\d{4}',x)},reverse=True)[:2])
        if id=='B08':return out(n for _,n in sorted((int(x[0]),x[1]) for x in rows if len(x)==3 and x[0].isdigit() and int(x[0])>=1000 and 'sudo' in x[2].split(',')))
        if id=='B09':
            a=[]
            for x in rows:
                if len(x)!=2:continue
                p=posixpath.normpath(posixpath.join(posixpath.dirname(x[0]),x[1]))
                if p!='/backup' and not p.startswith('/backup/'):a.append(x[0])
            return out(sorted(a))
        if id=='B10':
            groups=collections.defaultdict(set)
            for x in rows:
                if len(x)==3 and x[2]=='SUCCESS':groups[x[0]].add(x[1])
            return out(f'{k}\t{v}' for k in sorted(groups) for v in sorted(groups[k])[:-2])
    if id.startswith('S'):
        q={'S01':"SELECT service,count(*) FROM logs WHERE level='ERROR' GROUP BY service ORDER BY service",'S02':'SELECT c.name,coalesce(sum(o.amount),0) FROM clients c LEFT JOIN orders o ON c.id=o.client_id GROUP BY c.id,c.name ORDER BY c.id','S03':'SELECT host,ts,status FROM (SELECT *,row_number() OVER(PARTITION BY host ORDER BY ts DESC,id DESC) rn FROM events) WHERE rn=1 ORDER BY host','S04':'SELECT id FROM users WHERE EXISTS(SELECT 1 FROM logins WHERE uid=id) AND NOT EXISTS(SELECT 1 FROM logins WHERE uid=id AND success=1) ORDER BY id','S05':'SELECT client,ts,id,sum(amount) OVER(PARTITION BY client ORDER BY ts,id ROWS UNBOUNDED PRECEDING) FROM entries ORDER BY client,ts,id'}[id]
        db=sqlite3.connect(':memory:');db.executescript(d['schema'])
        for table,rows in d['rows'].items():
            if rows:db.executemany(f'INSERT INTO {table} VALUES ({",".join("?" for _ in rows[0])})',rows)
        return [list(r) for r in db.execute(q)]
    if id=='D01':return sum(d)
    if id=='D02':return d['items'].index(d['needle']) if d['needle'] in d['items'] else -1
    if id=='D03':
        r=[]
        for x in d:
            try:r.append(int(x))
            except ValueError:pass
        return r
    if id=='D04':return [[sum(x[:i+1]) for i in range(len(x))] for x in d]
    if id=='D05':return [x for x in d if x>=0]
    if id=='D06':
        a,b=[list(map(int,x.split('.'))) for x in d];n=max(len(a),len(b));a += [0]*(n-len(a));b += [0]*(n-len(b));return (a>b)-(a<b)
    if id=='D07':return dict(collections.Counter(d.casefold().split()))
    if id=='D08':return sum(x*x for x in d)
    if id=='D09':
        c={};return [c.setdefault((n,k),v) for n,k,v in d]
    if id=='D10':return [x*2 if x>=0 else None for x in d]
    if id=='R01':return ['NEG' if x<0 else 'ZERO' if x==0 else 'POS' for x in d]
    if id=='R02':return list(dict.fromkeys(x for x in d[0] if x in set(d[1])))
    if id=='R03':
        c=collections.defaultdict(list)
        for k,v in d:c[k].append(v)
        return {k:{'count':len(v),'total':sum(v),'max':max(v)} for k,v in c.items()}
    if id=='R04':
        seen=set()
        for x in d:
            if x in seen:return x
            seen.add(x)
        return None
    if id=='R05':
        c=collections.Counter()
        for a,b in d:
            if b>a:c[a]+=1;c[b]-=1
        n=0;r=0;last=0
        for x in sorted(c):
            if n>=2:r+=x-last
            n+=c[x];last=x
        return r
    if id=='X01':
        def f(x):
            if isinstance(x,dict):return {k:'[REDACTED]' if k.lower() in ('password','token','secret','api_key') else f(v) for k,v in x.items()}
            if isinstance(x,list):return list(map(f,x))
            return x
        return f(d)
    if id=='X02':return bool(re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]{0,63}',d))
    if id=='X03':return isinstance(d,str) and d.startswith('/') and not d.startswith('//') and not re.search(r'[\\%\x00-\x1f\x7f]',d)
    if id=='X04':return html.escape(d)
    if id=='X05':
        u,a=d['request'];todo=list(d['users'].get(u,[]));seen=set();allow=set();deny=set()
        while todo:
            k=todo.pop()
            if k in seen:continue
            seen.add(k);r=d['roles'].get(k,{})
            allow.update(r.get('allow',[]));deny.update(r.get('deny',[]));todo.extend(r.get('inherits',[]))
        return a in allow and a not in deny
    raise ValueError(id)

if __name__=='__main__':
    from exercises import TASKS
    n=0
    for task in TASKS:
        if task['kind']=='compose':continue
        for case in task['cases']:
            actual=reference(task['id'],case['input'])
            assert actual==case['expected'],(task['id'],str(actual)[:100],str(case['expected'])[:100]);n+=1
    print('Reference cases verified:',n)
