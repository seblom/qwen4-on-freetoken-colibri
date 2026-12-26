"""Firefox headless, keyboard events and actual canvas coordinates."""
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

folder = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp:
    html = Path(temp) / "check.html"
    (Path(temp) / "profile").mkdir()
    (Path(temp) / "prisma.js").write_bytes((folder / "prisma.js").read_bytes())
    html.write_text(f"""<!doctype html><body style="margin:0;background:#111;color:white">
<canvas id="game" width="800" height="640"></canvas>
<script>
const frames = [];
window.requestAnimationFrame = fn => frames.push(fn);
const key = k => document.dispatchEvent(new KeyboardEvent('keydown',{{key:k}}));
</script>
<script src="prisma.js"></script>
<script>
const checks = [];
const test = (label, ok) => checks.push((ok?"PASS ":"FAIL ")+label);
const state = () => window.prisma.state();
key('Enter');
const initial = state().active;
key('ArrowRight');
test('right', state().active.x === initial.x+1);
key('ArrowDown');
test('down', state().active.y === initial.y+1);
key('p'); test('pause',state().paused);
key('p'); key('r');
test('restart',!state().paused && state().active.y === 0);
key('Enter');
frames.shift()(1);
const a = state().active;
const ctx = document.querySelector('canvas').getContext('2d');
const pixel = (col,row) => Math.max(...ctx.getImageData(16+col*36+18,120+row*36+18,1,1).data.slice(0,3));
test('vertical', [0,1,2].every(i => pixel(a.x,a.y+i)>100));
key(' ');
test('drop',state().board.flat().filter(Boolean).length===3);
document.body.insertAdjacentHTML('beforeend','<pre>'+checks.join('<br>')+'</pre>');
// A machine-readable strip lets the runner check the screenshot without OCR.
checks.forEach((value,i)=>{{
  const mark=document.createElement('span');
  mark.style.cssText='position:absolute;top:800px;left:'+i*20+'px;width:16px;height:16px;background:'+(value.startsWith('PASS')?'#00ff00':'#ff0000');
  document.body.append(mark);
}});
</script>""")
    subprocess.run(["firefox","--headless","--no-remote","--profile",temp+"/profile",
                    "--window-size","800,820","--screenshot",str(Path(temp)/"firefox.png"),html.as_uri()],
                   check=True, timeout=30)
    if "--save" in sys.argv:
        (folder/"firefox.png").write_bytes((Path(temp)/"firefox.png").read_bytes())
    with Image.open(Path(temp)/"firefox.png") as screen:
        labels = ("right", "down", "pause", "restart", "vertical", "drop")
        checks = [screen.getpixel((8+20*i,808))[:3] == (0,255,0) for i in range(len(labels))]
        for name, ok in zip(labels, checks):
            print("PASS" if ok else "FAIL", name)
        print(f"Firefox: {sum(checks)}/{len(labels)}")
        if not all(checks):
            sys.exit(1)
