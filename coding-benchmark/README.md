# Coding benchmark

See the [main README](../README.md) for runtime preparation, scoring, benchmark profiles and reproduction commands. Open the [English report index](reports/index.html) for every archived run or read the [result summary](../REPORT.md).

The frozen task dataset is in `private/exercises.py`; reference implementations and test vectors are verified by `private/reference.py`. Do not translate or edit these files if you want to reproduce the measurements: the original Italian prompts are part of the benchmark protocol. English descriptions are provided in `task_titles.py` and in the HTML reports.

```bash
./s_run_coding_benchmark.sh --help
./s_run_coding_benchmark.sh --quick --thinking high --run-id new-quick
python3 dashboard.py
python3 regenerate_reports.py
```
