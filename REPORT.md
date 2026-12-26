# Benchmark results

All stored coding runs. The invalid initial Qwen4 pilot is retained for audit only.

| Run | Mode | Status | Completed/planned | Pass@1 | Best pass | Initial/final score | Prefill t/s | Generation t/s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| p10-high-16k | high | completed | 1/1 | 1/1 (100.0%) | 1/1 (100.0%) | 100.0/100.0 | 1.56 | 57.41 |
| qwen3-coder-q5 | off | interrupted | 2/50 | 1/2 (50.0%) | 1/2 (50.0%) | 50.0/50.0 | 64.96 | 60.41 |
| qwen3-coder-q5-100k | off | completed | 50/50 | 35/50 (70.0%) | 37/50 (74.0%) | 82.6/86.85 | 55.99 | 46.32 |
| qwen4-colibri-q4-b09-high-16k | high | completed | 1/1 | 1/1 (100.0%) | 1/1 (100.0%) | 100.0/100.0 | 18.56 | 24.66 |
| qwen4-colibri-q4-high | high | interrupted | 1/50 | 0/1 (0.0%) | 0/1 (0.0%) | 27.5/27.5 | 6.91 | 6.33 |
| qwen4-colibri-q4-high-132k | high | completed | 50/50 | 45/50 (90.0%) | 47/50 (94.0%) | 93.85/96.9 | 24.22 | 24.48 |
| qwen4-colibri-q5-high-132k | high | interrupted | 1/50 | 0/1 (0.0%) | 0/1 (0.0%) | 27.5/27.5 | 13.06 | 9.15 |
| qwen4-colibri-q5-pool14-p01 | high | completed | 1/1 | 0/1 (0.0%) | 0/1 (0.0%) | 27.5/27.5 | 12.33 | 30.37 |
| qwen4-first | off | excluded_framework_pilot | 2/10 | 0/2 (0.0%) | 0/2 (0.0%) | 20.0/20.0 | 106.39 | 61.41 |
| qwen4-valid | high | completed | 50/50 | 46/50 (92.0%) | 48/50 (96.0%) | 94.35/97.1 | 102.12 | 58.53 |
| qwen4-valid | off | completed | 50/50 | 39/50 (78.0%) | 45/50 (90.0%) | 86.05/93.7 | 99.91 | 59.78 |

## December 26 follow-ups

| Run | Pass@1 | Best | Initial/final score | Prefill / generation tok/s |
|---|---:|---:|---:|---:|
| [BetterQ 32K, 8K output](coding-benchmark/runs/betterq-full-20261226-133831/results.csv) | 46/50 | 48/50 | 94.85 / 96.55 | 88.41 / 41.09 |
| [BetterQ 32K, P01 and B09 at 16K](coding-benchmark/runs/betterq-p01-b09-high-16k/results.csv) | 1/2 | 2/2 | 63.75 / 100 | 110.09 / 41.68 |
| [BetterQ 132 Ki, P01 and B09 at 16K](coding-benchmark/runs/betterq-132k-p01-b09-high-16k/results.csv) | 1/2 | 2/2 | 63.75 / 100 | 77.21 / 41.67 |
| [Colibri Q5, B10 and X05 at 16K](coding-benchmark/runs/qwen4-colibri-q5-ram20-pool9-b10-x05-132k/results.csv) | 1/2 | 1/2 | 93.75 / 93.75 | 18.60 / 25.76 |

Rates are first-attempt means. Colibri rates are client estimates. The two-exercise supplements are separate from the full runs. The following reports cover the original experiments.

## Reports

[PDF executive summary](results/benchmark_comparison_summary.pdf)

[All HTML reports](coding-benchmark/reports/index.html)

[Inference, vision, context and tuning measurements](results/performance_report.html)

The main Q4 Colibri run passes 47/50, rising to 48/50 including B09 at 16K. FreeToken high passes 48/50, rising to 49/50 including P10 at 16K. Q5 was interrupted after P01; the 14 GiB cache trial is a single performance measurement.
