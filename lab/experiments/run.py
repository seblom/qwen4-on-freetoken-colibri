"""Local developer loop. Only the model writes the game and its test suite."""
import base64, json, re, subprocess, tempfile, time, urllib.request
from pathlib import Path

root = Path(__file__).resolve().parent
run = root.parent / "runs" / time.strftime("run-%Y%m%d-%H%M%S")
run.mkdir(parents=True)
brief = (root / "brief.txt").read_text()
page = """<!doctype html><html lang="it"><meta charset="utf-8"><title>Prisma</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{margin:0;display:grid;place-items:center;min-height:100dvh;background:#080b14}canvas{width:min(100vw,125dvh,1000px);height:auto;touch-action:none}</style>
<canvas id="game" width="800" height="640"></canvas><script src="game.js"></script></html>"""
(run/"index.html").write_text(page)
print(run,flush=True)

def test():
    if not (run/"test.js").exists():
        return "No test.js yet."
    cmd = ["bwrap","--unshare-all","--die-with-parent","--ro-bind","/usr","/usr",
           "--symlink","usr/lib64","/lib64","--symlink","usr/lib","/lib",
           "--proc","/proc","--dev","/dev","--ro-bind",str(run),"/lab",
           "--chdir","/lab","/usr/bin/node","--max-old-space-size=96","test.js"]
    try:
        r = subprocess.run(cmd, capture_output=True,text=True,timeout=10)
        return f"Exit {r.returncode}\n"+(r.stdout+r.stderr)[-1800:]
    except subprocess.TimeoutExpired:
        return "Tests timed out after 10s."

def shot(keys, target):
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)
        (path/"profile").mkdir()
        (path/"game.js").write_bytes((run/"game.js").read_bytes())
        # Fixed animation frames make actions reproducible across shots.
        before = """<script>let frames=[]; window.requestAnimationFrame=f=>frames.push(f);
        window.onerror=m=>document.body.innerText=m;</script>"""
        after = """<script>
        const frame=t=>{const batch=frames;frames=[];batch.forEach(f=>f(t))};
        frame(1);
        for(const k of KEYS) {
          const key=k==='Space'?' ':k;
          const code=k==='Space'?'Space':k;
          for(const type of ['keydown','keyup']) document.dispatchEvent(new KeyboardEvent(type,{key,code,bubbles:true,cancelable:true}));
        }
        frame(32);</script>""".replace("KEYS",json.dumps(keys))
        (path/"check.html").write_text(page.replace('<script src="game.js"></script>',before+'<script src="game.js"></script>'+after))
        cmd=["firefox","--headless","--no-remote","--profile",temp+"/profile",
             "--window-size","800,640","--screenshot",str(target),(path/"check.html").as_uri()]
        subprocess.run(cmd,check=True,timeout=30,capture_output=True)
    return dict(type="image_url",image_url=dict(url="data:image/png;base64,"+base64.b64encode(target.read_bytes()).decode()))

def request(messages):
    body=dict(model="Qwen4-35B-A3B",messages=messages,temperature=0,max_tokens=12288,reasoning_effort="off")
    req=urllib.request.Request("http://127.0.0.1:28080/v1/chat/completions",
        data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=420) as response:
        return json.load(response)

messages=[dict(role="user",content=brief)]
total=[0,0]
for step in range(1,15):
    result=request(messages)
    (run/f"{step:02}.json").write_text(json.dumps(result,indent=2))
    usage=result["usage"]
    total[0]+=usage["prompt_tokens"]
    total[1]+=usage["completion_tokens"]
    choice=result["choices"][0]
    text=choice["message"]["content"].strip()
    first,_,code=text.partition("\n")
    action,_,args=first.partition(" ")
    print(step,first[:60],usage["prompt_tokens"],usage["completion_tokens"],flush=True)
    messages.append(dict(role="assistant",content=text))
    feedback=[]
    if choice["finish_reason"]!="stop":
        status="Output truncated. Retry more concisely."
    elif action in ("GAME","TEST") and code:
        if code.startswith("```"):
            code=code.split("\n",1)[1].rsplit("```",1)[0]
        # A model may append a runner command after the JavaScript.
        code=re.split(r"(?m)^(?:RUN|TEST|GAME|SHOT(?: .*)?|DONE)\s*$",code,maxsplit=1)[0].rstrip()
        dest=run/(action.lower()+".js")
        dest.write_text(code+"\n")
        (run/f"{step:02}-{dest.name}").write_bytes(dest.read_bytes())
        status=dest.name+" saved."
    elif action=="RUN":
        status=test()
    elif action=="SHOT" and (run/"game.js").exists():
        keys=[key.strip() for key in args.split(",") if key.strip()]
        feedback.append(shot(keys,run/f"{step:02}.png"))
        status="Firefox screenshot after "+str(keys)
    elif action=="DONE":
        print(text[:400],flush=True)
        break
    else:
        status="Invalid action. Use one of GAME, TEST, RUN, SHOT, DONE."
    (run/f"{step:02}.log").write_text(status)
    print(status[:240],flush=True)
    feedback.insert(0,dict(type="text",text=status+f"\n{14-step} actions left."))
    messages.append(dict(role="user",content=feedback))
print("Final independent test rerun:",test(),flush=True)
print("Totals",total,flush=True)
