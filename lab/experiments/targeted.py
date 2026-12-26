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
print("Baseline", len(passed), flush=True)
feedback = ""
for n in range(1, 6):
    if len(passed) == 8:
        break
    if "hard drop and clear 4+" not in passed or "bounds" not in passed or "game over" not in passed:
        part = section(code, "fit", "res")
        context = section(code, "ok", "fit")
        goal = """Fix placement and collision. The vertical trio occupies (x,y),(x,y+1),(x,y+2). The valid anchor range in an empty board is x=0..7, y=0..11. Moving right to x=7 must work. A hard drop from x=3 must leave exactly three gems in rows 11,12,13 of column 3. Check ALL cells at the proposed position before moving. Keep fit() usable with no arguments, and keep all function names. res() already resolves groups. Do not edit anything outside this block."""
    else:
        part = section(code, "upd", "drawBG")
        context = section(code, "loop", "startGame")
        goal = "Fix automatic falling. The argument t is the absolute animation timestamp in milliseconds. Use elapsed time. After 1000ms the trio should descend at least once. Only move if every cell will fit."
    prompt = f"""You are debugging a game. Return only the replacement functions for the editable block, no markdown. Keep all function names. Board is 8x14, origin top left. {goal}
Test report:
{report[-850:]}
{feedback}
Read-only context:
{context}
Editable block:
{part}"""
    patch = ask(prompt, n)
    if patch.startswith("```"):
        patch = patch.split("\n", 1)[1].rsplit("```", 1)[0]
    candidate = code.replace(part, patch.strip() + "\n", 1)
    digest = hashlib.sha256(candidate.encode()).hexdigest()
    if digest in seen or candidate == code:
        print("Duplicate", n, flush=True)
        feedback = ask("Explain the exact cause of the failed test in two sentences, and propose another approach.\n"+prompt, str(n)+"-diagnosis")
        continue
    seen.add(digest)
    new, result = check(candidate, n)
    print("Revision", n, len(new), "passed", flush=True)
    if new >= passed:
        code, passed, report = candidate, new, result
        feedback = ""
    else:
        feedback = "Previous patch rejected for regression: " + result[-500:]
        print("Rolled back", flush=True)
if len(passed) == 8:
    # The simulator does not draw the piece. Request matching graphics separately.
    part = section(code, "drawActive", "drawPanel")
    patch = ask("""Return only the replacement drawActive function in JS. Draw the vertical trio at column px and rows py,py+1,py+2. drawGem(x,y,size,color,alpha) uses pixel coordinates. For the landing preview find the lowest reachable anchor with fit(px,y), or check all three cells with ok(x,y). Draw preview first, then current piece. Keep the existing canvas names. No markdown.
""" + part, "graphics")
    if patch.startswith("```"):
        patch = patch.split("\n", 1)[1].rsplit("```", 1)[0]
    candidate = code.replace(part, patch.strip()+"\n", 1)
    new, report = check(candidate, "graphics")
    if new == passed:
        code = candidate
    else:
        print("Graphics rejected", flush=True)
(run / "prisma.js").write_text(code)
(run / "index.html").write_bytes((lab / "game/index.html").read_bytes())
print("Final", len(passed), total, flush=True)
