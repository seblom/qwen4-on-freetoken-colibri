# Coding benchmark

Run p10-high-16k · completed · model Qwen4-35B-A3B

Progress: 1/1 exercise/mode combinations; 1 requests.
Pass@1: 100.0% (1/1); initial score 100.0/100.
Best pass rate: 100.0%; recovered 0/0 initial failures.

## Methodology

Exercises and reference oracles were prepared before inference. Python, Bash and SQL run in network-isolated containers with a non-root user, read-only filesystem, cap-drop ALL, no-new-privileges and CPU/RAM/process limits. Compose is checked as declarative configuration without deploying services. Correctness and edge cases are tested directly; readability, security and efficiency use explicit automated proxies. Backend errors and truncated responses are recorded separately from functional failures.

## Results by mode, category and difficulty

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|high|1|100.0|100.0|100.0|1.56|57.41|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|Python|1|100.0|100.0|100.0|1.56|57.41|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|very complex|1|100.0|100.0|100.0|1.56|57.41|

## Results per attempt

| ID | Mode | Attempt | Status | Test | Score | Prefill t/s | Generation t/s |
|---|---|---:|---|---:|---:|---:|---:|
|P10|high|1|evaluated|3/3|100.0|1.5595548452497912|57.40742755437675|

## Limitations

Synthetic independent tests in a restricted environment. Scores do not certify professional suitability. Windows and PowerShell are outside scope. Compose exercises do not deploy real Docker stacks. Automated proxies cannot establish the absence of vulnerabilities.
