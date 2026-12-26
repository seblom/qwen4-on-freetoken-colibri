"""Revisions of small function groups, with read-only tests and regression rollback."""
import hashlib
import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parent
lab = root.parent
run = root.parent / "runs" / time.strftime("mirato-%Y%m%d-%H%M%S")
run.mkdir(parents=True)
tests = (lab / "baseline/prismaTest.js").read_bytes()
code = (lab / "baseline/prisma.js").read_text()
seen = set()
total = [0, 0]
print(run, flush=True)

def check(source, n):
    folder = run / str(n)
    folder.mkdir()
    (folder / "prismaTest.js").write_bytes(tests)
    (folder / "prisma.js").write_text(source)
    cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--ro-bind", "/usr", "/usr",
           "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/lib", "/lib",
           "--proc", "/proc", "--dev", "/dev", "--ro-bind", str(folder), "/lab",
           "--chdir", "/lab", "/usr/bin/node", "--max-old-space-size=96", "prismaTest.js"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "Timeout"
    (folder / "test.log").write_text(out)
    return set(re.findall("^PASS: (.*)$", out, re.M)), out

def ask(prompt, n):
    body = dict(model="Qwen4-35B-A3B", messages=[dict(role="user", content=prompt)],
                temperature=0, max_tokens=1700, reasoning_effort="off")
    (run / f"{n}-prompt.txt").write_text(prompt)
    req = urllib.request.Request("http://127.0.0.1:28080/v1/chat/completions",
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as response:
        data = json.load(response)
    (run / f"{n}-response.json").write_text(json.dumps(data, indent=2))
    usage = data["usage"]
    total[0] += usage["prompt_tokens"]
    total[1] += usage["completion_tokens"]
    print(n, usage["total_tokens"], "tokens", flush=True)
    return data["choices"][0]["message"]["content"].strip()

def section(source, first, after):
    start = source.index("function " + first + "(")
    return source[start:source.index("function " + after + "(", start)]

passed, report = check(code, 0)
tasks = [
("fit","mv","Implement fit(x=px,y=py) returning true only if ok(x,y), ok(x,y+1), ok(x,y+2) are all true. ok(x,y) checks boundaries and emptiness."),
("mv","sd","Keep guards. Move horizontally by d only if fit(px+d,py) is true."),
("drp","tog","Keep guards. Increase py while fit(px,py+1) is true. Then call lock exactly once."),
("lock","res","Store each of the 3 colors pc[i] in board[py+i][px], then call res and spawn as before. Reset tm to 0."),
("sd","cyc","Keep guards. Increase py by one if fit(px,py+1), otherwise lock."),
("upd","drawBG","t is absolute timestamp. Use st as previous timestamp, add t-st to tm, set st=t. If tm reaches spd(), reset it and call sd() once."),
("drawActive","drawPanel","Draw three gems in column px, rows py+i, with drawGem(BX+px*CS,BY+(py+i)*CS,CS,pc[i],1). Draw a translucent landing preview at the lowest row reachable by repeatedly checking fit(px,lg+1), starting lg=py. Keep guard.")
]
for n, (first, after, goal) in enumerate(tasks, 1):
    part = section(code, first, after)
    prompt = "Return only the full JavaScript function "+first+" without markdown. "+goal+chr(10)+part
    patch = ask(prompt, n)
    if patch.startswith("```"):
        patch = patch.split("\n",1)[1].rsplit("```",1)[0]
    candidate = code.replace(part, patch.strip()+"\n",1)
    new, result = check(candidate, n)
    print(first, len(new), flush=True)
    if new >= passed:
        code, passed, report = candidate,new,result
    else:
        print("Rolled back", flush=True)
(run / "prisma.js").write_text(code)
(run / "index.html").write_bytes((lab / "game/index.html").read_bytes())
print("Final",len(passed),total,flush=True)
