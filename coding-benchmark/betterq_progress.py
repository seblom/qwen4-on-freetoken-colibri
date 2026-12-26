"""Live comparison on the same high-reasoning exercises."""
import json
import sys
from pathlib import Path

from reporting import summary


def describe(name, stats):
    first, best = stats["first"], stats["best"]
    count = first["n"]
    return (
        f"{name} | first {first['pass_count']}/{count} | best {best['pass_count']}/{count}"
        f" | scores {first['score']}/{best['score']} | first-attempt means"
        f" prefill {first['prefill_mean']} gen {first['generation_mean']} tok/s"
    )


def main(run_id):
    runs = Path(__file__).parent / "runs"
    path = runs / run_id / "run.json"
    baseline = json.loads((runs / "qwen4-valid/run.json").read_text())
    for line in sys.stdin:
        print(line.rstrip())
        if " prefill=" not in line:
            continue
        # The runner updates run.json atomically before printing each attempt.
        run = json.loads(path.read_text())
        stats = summary(run)
        ids = {row["id"] for row in run["attempts"]}
        matched = [row for row in baseline["attempts"]
                   if row["mode"] == "high" and row["id"] in ids]
        reference = summary({**baseline, "attempts": matched})
        print(f"Exercises attempted {len(ids)}/{len(run['planned'])} | "
              f"attempts {stats['attempts']} | recovered {stats['recovered']}")
        print(describe("BetterQ", stats))
        print(describe("FlashML", reference))
        print()


if __name__ == "__main__":
    main(sys.argv[1])
