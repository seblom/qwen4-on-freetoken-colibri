"""A/B test of a single graphical correction, using the same game and instruction."""
from pathlib import Path
import base64, json, shutil, subprocess, sys, urllib.request, time

root = Path(__file__).resolve().parent
source = (root.parent / "results/vision/prisma.js").read_text()
fragment = source[source.index("function drawActive("):source.index("function drawPanel(")]
prompt = """Fix the rendering bug in this JavaScript canvas game. The active trio and its landing preview must each be vertical, with all three gems in the same column. The board is 8x14. px,py are the anchor, pc is the array of three colors. fit(x,y) checks if the entire trio fits at an anchor. drawGem takes pixel x,y,size,color,alpha. Return only the corrected drawActive function, no markdown. Keep the existing API.\n""" + fragment
run = root.parent / "runs" / time.strftime("vision-%Y%m%d-%H%M%S")
run.mkdir(parents=True)
(run / "instruction.txt").write_text(prompt)
for mode in ("testo", "immagine"):
    folder = run / mode
    folder.mkdir()
    content = [dict(type="text",text=prompt)]
    if mode == "immagine":
        encoded = base64.b64encode((root.parent/"results/vision/errore.png").read_bytes()).decode()
        content.append(dict(type="image_url",image_url=dict(url="data:image/png;base64,"+encoded)))
    body = dict(model="Qwen4-35B-A3B", messages=[dict(role="user",content=content)],
                temperature=0, max_tokens=1024, reasoning_effort="off")
    req = urllib.request.Request("http://127.0.0.1:28080/v1/chat/completions",
                                 data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=180) as r:
        result = json.load(r)
    (folder/"response.json").write_text(json.dumps(result,indent=2))
    print(mode,result["usage"],result["choices"][0]["finish_reason"], flush=True)
    patch = result["choices"][0]["message"]["content"].strip()
    if patch.startswith("```"):
        patch=patch.split("\n",1)[1].rsplit("```",1)[0]
    (folder/"prisma.js").write_text(source.replace(fragment,patch+"\n",1))
    for name in ("prismaTest.js","index.html"):
        shutil.copy(root.parent/"game"/name,folder/name)
    test = subprocess.run(["bwrap","--unshare-all","--die-with-parent","--ro-bind","/usr","/usr",
        "--symlink","usr/lib64","/lib64","--symlink","usr/lib","/lib","--proc","/proc","--dev","/dev",
        "--ro-bind",str(folder),"/lab","--chdir","/lab","/usr/bin/node","prismaTest.js"],
        capture_output=True,text=True,timeout=8)
    (folder/"test.log").write_text(test.stdout+test.stderr)
    print(test.stdout[-90:],flush=True)
    if test.returncode==0:
        # The unchanged keyboard bug is outside the visual task. Keep both trials.
        browser = subprocess.run([sys.executable,root/"browser.py",folder,"--save"],
                                 capture_output=True,text=True,timeout=40)
        (folder/"browser.log").write_text(browser.stdout+browser.stderr)
        print(browser.stdout or browser.stderr,flush=True)
