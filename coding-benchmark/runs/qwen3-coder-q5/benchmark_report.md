# Coding benchmark

Run qwen3-coder-q5 · interrupted · model Qwen3-Coder-30B-A3B-Instruct-Q5_K_M

Progress: 2/50 exercise/mode combinations; 2 requests.
Pass@1: 50.0% (1/2); initial score 50.0/100.
Best pass rate: 50.0%; recovered 0/1 initial failures.

## Methodology

Exercises and reference oracles were prepared before inference. Python, Bash and SQL run in network-isolated containers with a non-root user, read-only filesystem, cap-drop ALL, no-new-privileges and CPU/RAM/process limits. Compose is checked as declarative configuration without deploying services. Correctness and edge cases are tested directly; readability, security and efficiency use explicit automated proxies. Backend errors and truncated responses are recorded separately from functional failures.

## Results by mode, category and difficulty

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|off|2|50.0|50.0|50.0|64.96|60.41|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|Python|2|50.0|50.0|50.0|64.96|60.41|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|easy|2|50.0|50.0|50.0|64.96|60.41|

## Comparison on common exercises and modes

| Model | Mode | N | Pass@1 % | Final pass rate % | Score | Prefill t/s | Generation t/s |
|---|---|---:|---:|---:|---:|---:|---:|
|Qwen4-35B-A3B|off|2|100.0|100.0|100.0|26.97|60.64|
|Qwen3-Coder-30B-A3B-Instruct-Q5_K_M|off|2|50.0|50.0|50.0|64.96|60.41|

Speed may depend on prefix caching, configured context and request order. Each model uses its own inference configuration.

## Results per attempt

| ID | Mode | Attempt | Status | Test | Score | Prefill t/s | Generation t/s |
|---|---|---:|---|---:|---:|---:|---:|
|P01|off|1|evaluated|3/3|100.0|64.95625969745528|60.40616016744554|
|P02|off|1|safety|0/3|0|None|None|

## Limitations

Synthetic independent tests in a restricted environment. Scores do not certify professional suitability. Windows and PowerShell are outside scope. Compose exercises do not deploy real Docker stacks. Automated proxies cannot establish the absence of vulnerabilities.
