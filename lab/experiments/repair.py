"""Up to five revisions against a fixed test suite and a frozen starting point."""
import hashlib
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

root = pathlib.Path(__file__).resolve().parent
lab = root.parent
run = root.parent / "runs" / time.strftime("%Y%m%d-%H%M%S")
run.mkdir(parents=True)
tests = (lab / "baseline/prismaTest.js").read_bytes()
code = (lab / "baseline/prisma.js").read_text()
print("Run", run, "SHA256 test", hashlib.sha256(tests).hexdigest(), flush=True)
total = {"prompt_tokens": 0, "completion_tokens": 0}
for step in range(6):
    folder = run / str(step)
    folder.mkdir()
    (folder / "prismaTest.js").write_bytes(tests)
    (folder / "prisma.js").write_text(code)
    # Only the current revision is visible, read-only and without network access.
    command = ["bwrap", "--unshare-all", "--die-with-parent", "--ro-bind", "/usr", "/usr",
               "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/lib", "/lib",
               "--proc", "/proc", "--dev", "/dev", "--ro-bind", str(folder), "/lab",
               "--chdir", "/lab", "/usr/bin/node", "--max-old-space-size=96", "prismaTest.js"]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=8)
        report = result.stdout + result.stderr
        passed = result.returncode == 0 and "Summary: 8 passed, 0 failed, 8 total" in report
    except subprocess.TimeoutExpired:
        report = "Timeout running tests"
        passed = False
    (folder / "test.log").write_text(report)
    print("Version", step, report[-420:], flush=True)
    if passed or step == 5:
        print("Result", "OK" if passed else "attempt limit reached", total, flush=True)
        sys.exit(0 if passed else 1)
    prompt = f"""You are the sole developer. Repair this JavaScript canvas game Prisma so all eight fixed tests pass. Return the complete replacement JavaScript only, no Markdown. Keep the existing UI, controls and public API. The falling piece must be a vertical trio of 3 gems in one column. Arrow down moves one step; space drops to the bottom. Up cycles the colors. Gravity must work in real time. Clear connected groups of 4+ identical gems and cascade. Preview the actual next trio. Do not edit or bypass tests. Current test results:
{report[-2000:]}
Current code:
{code}"""
    (folder / "prompt.txt").write_text(prompt)
    body = dict(model="Qwen4-35B-A3B", messages=[dict(role="user", content=prompt)],
                temperature=0, max_tokens=6144, reasoning_effort="off")
    req = urllib.request.Request("http://127.0.0.1:28080/v1/chat/completions",
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=420) as response:
        data = json.load(response)
    (folder / "response.json").write_text(json.dumps(data, indent=2))
    for key in total:
        total[key] += data["usage"][key]
    print("Qwen", data["usage"], data.get("timings", {}).get("prompt_per_second"),
          data.get("timings", {}).get("predicted_per_second"), flush=True)
    code = data["choices"][0]["message"]["content"].strip()
    if code.startswith("```"):
        code = code.split("\n", 1)[1].rsplit("```", 1)[0]
