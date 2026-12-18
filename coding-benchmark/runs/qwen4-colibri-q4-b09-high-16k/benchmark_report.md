# Coding benchmark

Run qwen4-colibri-q4-b09-high-16k · completed · model Qwen4-35B-A3B-Colibri-UD-Q4_K_XL

Progress: 1/1 exercise/mode combinations; 1 requests.
Pass@1: 100.0% (1/1); initial score 100.0/100.
Best pass rate: 100.0%; recovered 0/0 initial failures.

## Methodology

Exercises and reference oracles were prepared before inference. Python, Bash and SQL run in network-isolated containers with a non-root user, read-only filesystem, cap-drop ALL, no-new-privileges and CPU/RAM/process limits. Compose is checked as declarative configuration without deploying services. Correctness and edge cases are tested directly; readability, security and efficiency use explicit automated proxies. Backend errors and truncated responses are recorded separately from functional failures.

## Results by mode, category and difficulty

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|high|1|100.0|100.0|100.0|18.56|24.66|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|Bash and Linux|1|100.0|100.0|100.0|18.56|24.66|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|advanced|1|100.0|100.0|100.0|18.56|24.66|

## Comparison on common exercises and modes

| Model | Mode | N | Pass@1 % | Final pass rate % | Score | Prefill t/s | Generation t/s |
|---|---|---:|---:|---:|---:|---:|---:|
|Qwen4-35B-A3B|high|1|0.0|0.0|27.5|85.45|56.87|
|Qwen4-35B-A3B-Colibri-UD-Q4_K_XL|high|1|100.0|100.0|100.0|18.56|24.66|

Speed may depend on prefix caching, configured context and request order. Each model uses its own inference configuration.

Colibri speeds are client-side estimates from usage and streaming timestamps. Prefill includes HTTP latency and prefix caching. FreeToken server measurements use a different timing method.

## Results per attempt

| ID | Mode | Attempt | Status | Test | Score | Prefill t/s | Generation t/s |
|---|---|---:|---|---:|---:|---:|---:|
|B09|high|1|evaluated|3/3|100.0|18.557582192350402|24.65553932591817|

## Limitations

Synthetic independent tests in a restricted environment. Scores do not certify professional suitability. Windows and PowerShell are outside scope. Compose exercises do not deploy real Docker stacks. Automated proxies cannot establish the absence of vulnerabilities.
