# Prisma — local coding lab

Prisma is an Italian-language falling-gems game. The lab compares how Qwen4 BetterQ handles a full rewrite, a focused repair and visual feedback. The [verified game](game/index.html) and the [from-scratch experiment](results/from-scratch/index.html) are separate builds.

## Play and verify

From the repository root, run

```bash
./lab/s_start_lab.sh
./lab/s_run_lab.sh test
```

The game runs locally in a browser without a server or model. The launcher uses `xdg-open` on Linux. You can also open `lab/game/index.html` directly or set `PRISMA_BROWSER=firefox`. Press Enter to start, use Left and Right to move, Up to cycle colors, Down to step, Space to drop, P to pause and R to reset. Match four or more adjacent gems of one color.

The offline checks require Node.js 22, Python 3, Pillow and Firefox. The [logic suite](game/prismaTest.js) simulates keyboard input, drawing and animation timing. The [Firefox check](experiments/browser.py) sends keyboard events to a real page, verifies the active trio's pixels and reads six pass/fail indicators from the screenshot. The [saved Firefox image](game/firefox.png) shows the original check. These tests cover selected mechanics, not every game state.

## Results

| Experiment | BetterQ tokens | Observed outcome |
|---|---:|---|
| Initial game, tests and revision | 14,742 | The model wrote the code and tests. The coordinator corrected the tests and remaining collisions. |
| [Five autonomous rewrites](results/autonomous/) | 43,643 | Started at 5/8, fell to 4/8 and ended at 5/8. The last two revisions were identical. |
| Targeted blocks | 8,419 | Ended at 5/8. The runner rejected regressions and detected repeated proposals. |
| Guided function and line edits | 2,397 | Reached 8/8 logic checks and 6/6 Firefox checks after visual feedback. |
| [Text only](results/vision/testo/firefox.png) | 419 | Vertical active trio, one visible landing-preview gem. |
| [Text plus screenshot](results/vision/immagine/firefox.png) | 920 | Vertical active trio, all three preview gems visible. |
| [From scratch](results/from-scratch/finale.png) | 288,430 | A playable prototype with horizontal pieces and 12 passes among 14 actual tests. |

[Token counts](results/usage.csv) come from the local API. Cached input is a subset of prompt tokens. The from-scratch total covers 14 saved responses and excludes one interrupted request with no usage record. The original model-generated tests used a fixed denominator of 15 and returned exit code zero despite failures. Count the checks rather than relying on the model's completion claim.

The [visual comparison](results/vision/) used identical instructions, code and response budgets. Only the image condition received the [source screenshot](results/vision/errore.png). Both variants passed 8/8 logic checks and 5/6 Firefox checks. The Down key was outside the requested drawing change. The preview difference was visible in the screenshots. One pair cannot establish a general advantage.

The 2,397-token sequence included specific instructions from the coordinator and manual handling of the model's formatting. It is not a fully autonomous result. These experiments do not establish savings in OpenAI tokens. That would require a controlled comparison with the same task and acceptance tests in separate fresh sessions.

## Run new experiments

Use Linux with Bubblewrap, the dependencies above and the [BetterQ launcher](../s_start_qwen4_betterQ.sh). Stop any active inference engine before starting BetterQ. The runner checks the actual NVIDIA model mount because FlashML shares its API model ID.

```bash
./s_start_qwen4_betterQ.sh start
./lab/s_run_lab.sh repair
./lab/s_run_lab.sh targeted
./lab/s_run_lab.sh functions
./lab/s_run_lab.sh vision
./lab/s_run_lab.sh run
```

Each command is independent. Choose one at a time. New output goes into ignored directories under `lab/runs/`. The recorded results remain available offline.

- `repair` gives BetterQ five whole-file revisions against the [fixed baseline](baseline/). A nonzero exit indicates unsolved checks.
- `targeted` limits edits to blocks and rolls back regressions. `functions` isolates individual functions and reports logic checks. The published game also includes the subsequent visual fixes.
- `vision` repeats the paired rendering experiment and records both browser results, including the known keyboard failure.
- `run` starts with a blank canvas and the [original brief](experiments/brief.txt). It lets the model request screenshots, write its own tests and revise the game for up to 14 actions. The portable runner uses a 12,288-token response limit, separates trailing action commands and reruns the tests at the end. The historical session started at 6,144 tokens and required a manual recovery.

Node test execution uses a read-only Bubblewrap sandbox without network access. Firefox runs with a temporary profile. Review generated code before opening it outside the test environment.
