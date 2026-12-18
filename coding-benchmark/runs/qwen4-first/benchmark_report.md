# Coding benchmark

Run qwen4-first · excluded_framework_pilot · model Qwen4-35B-A3B

Progress: 2/10 exercise/mode combinations; 4 requests.
Pass@1: 0.0% (0/2); initial score 20.0/100.
Best pass rate: 0.0%; recovered 0/2 initial failures.

## Methodology

Exercises and reference oracles were prepared before inference. Python, Bash and SQL run in network-isolated containers with a non-root user, read-only filesystem, cap-drop ALL, no-new-privileges and CPU/RAM/process limits. Compose is checked as declarative configuration without deploying services. Correctness and edge cases are tested directly; readability, security and efficiency use explicit automated proxies. Backend errors and truncated responses are recorded separately from functional failures.

## Results by mode, category and difficulty

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|off|2|0.0|20.0|0.0|106.39|61.41|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|Python|2|0.0|20.0|0.0|106.39|61.41|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|advanced|1|0.0|20.0|0.0|107.06|61.65|
|easy|1|0.0|20.0|0.0|105.71|61.18|

## Results per attempt

| ID | Mode | Attempt | Status | Test | Score | Prefill t/s | Generation t/s |
|---|---|---:|---|---:|---:|---:|---:|
|P01|off|1|evaluated|0/3|20.0|105.71353446116241|61.17936708127306|
|P01|off|2|evaluated|0/3|20.0|338.8768329882536|56.02594828962132|
|P01|off|3|evaluated|0/3|20.0|338.6654942295589|56.238797078779726|
|P08|off|1|evaluated|0/4|20.0|107.06435597408345|61.64963486370084|

## Limitations

Synthetic independent tests in a restricted environment. Scores do not certify professional suitability. Windows and PowerShell are outside scope. Compose exercises do not deploy real Docker stacks. Automated proxies cannot establish the absence of vulnerabilities.
