# Coding benchmark

Run qwen4-colibri-q4-high-132k · completed · model Qwen4-35B-A3B-Colibri-UD-Q4_K_XL

Progress: 50/50 exercise/mode combinations; 55 requests.
Pass@1: 90.0% (45/50); initial score 93.85/100.
Best pass rate: 94.0%; recovered 2/5 initial failures.

## Methodology

Exercises and reference oracles were prepared before inference. Python, Bash and SQL run in network-isolated containers with a non-root user, read-only filesystem, cap-drop ALL, no-new-privileges and CPU/RAM/process limits. Compose is checked as declarative configuration without deploying services. Correctness and edge cases are tested directly; readability, security and efficiency use explicit automated proxies. Backend errors and truncated responses are recorded separately from functional failures.

## Results by mode, category and difficulty

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|high|50|90.0|93.85|94.0|24.22|24.48|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|Bash and Linux|10|80.0|86.25|80.0|48.44|27.15|
|Debugging|10|100.0|100.0|100.0|17.14|25.44|
|Docker and Compose|5|100.0|100.0|100.0|17.5|19.0|
|Python|10|80.0|84.25|100.0|17.75|25.32|
|Refactoring|5|100.0|100.0|100.0|17.86|23.09|
|SQL|5|100.0|100.0|100.0|22.57|22.21|
|Security|5|80.0|97.5|80.0|17.66|24.66|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|advanced|10|90.0|92.75|90.0|17.61|23.46|
|easy|15|93.33|95.17|100.0|28.04|24.82|
|intermediate|20|95.0|95.75|100.0|26.2|24.89|
|very complex|5|60.0|84.5|60.0|18.11|23.83|

## Comparison on common exercises and modes

| Model | Mode | N | Pass@1 % | Final pass rate % | Score | Prefill t/s | Generation t/s |
|---|---|---:|---:|---:|---:|---:|---:|
|Qwen4-35B-A3B|high|50|92.0|96.0|94.35|102.12|58.53|
|Qwen4-35B-A3B-Colibri-UD-Q4_K_XL|high|50|90.0|94.0|93.85|24.22|24.48|

Speed may depend on prefix caching, configured context and request order. Each model uses its own inference configuration.

Colibri speeds are client-side estimates from usage and streaming timestamps. Prefill includes HTTP latency and prefix caching. FreeToken server measurements use a different timing method.

## Results per attempt

| ID | Mode | Attempt | Status | Test | Score | Prefill t/s | Generation t/s |
|---|---|---:|---|---:|---:|---:|---:|
|P01|high|1|evaluated|1/3|27.5|17.16408447025232|29.121012915728986|
|P01|high|2|evaluated|3/3|100.0|30.880619705622912|29.65172035075063|
|P02|high|1|evaluated|3/3|100.0|17.112537570704642|28.283577524025542|
|P03|high|1|evaluated|3/3|100.0|18.887123945035032|26.681929162163065|
|P04|high|1|evaluated|3/3|100.0|16.28798269324069|25.83772139473464|
|P05|high|1|evaluated|3/3|100.0|17.070672694022146|27.43108588417038|
|P06|high|1|evaluated|3/3|100.0|20.044606329550003|25.387751846065232|
|P07|high|1|evaluated|0/3|15.0|16.928670752618586|26.226129634448775|
|P07|high|2|evaluated|3/3|95.0|21.3744973370526|23.533977181819875|
|P08|high|1|evaluated|4/4|100.0|16.899801030544182|18.154895244664235|
|P09|high|1|evaluated|3/3|100.0|17.337766925216723|20.96593748716286|
|P10|high|1|evaluated|3/3|100.0|19.757027668517136|25.104408004192614|
|B01|high|1|evaluated|3/3|100.0|63.232559625245166|27.88459259400496|
|B02|high|1|evaluated|3/3|100.0|64.46810778833427|27.666554541340798|
|B03|high|1|evaluated|3/3|100.0|60.94799551232104|27.602324120440098|
|B04|high|1|evaluated|3/3|100.0|60.36537118752027|27.335991338043076|
|B05|high|1|evaluated|3/3|100.0|60.67657107600019|27.633518564550226|
|B06|high|1|evaluated|3/3|100.0|61.57175660019897|27.801239914235353|
|B07|high|1|evaluated|3/3|100.0|60.48746484993775|26.827420069349085|
|B08|high|1|evaluated|3/3|100.0|17.17374585882938|26.98402510845064|
|B09|high|1|evaluated|1/3|27.5|17.994111010072757|26.781291298992702|
|B09|high|2|truncated|0/3|0|27.66789325574318|27.581626773811468|
|B10|high|1|evaluated|2/3|35.0|17.47674915428401|24.97629128653017|
|B10|high|2|truncated|0/3|0|27.65449943314651|25.743629074785137|
|S01|high|1|evaluated|3/3|100.0|42.91059558992815|19.33619075825735|
|S02|high|1|evaluated|3/3|100.0|17.12381955265177|21.602934144183717|
|S03|high|1|evaluated|3/3|100.0|19.344366631948112|23.90310097186726|
|S04|high|1|evaluated|3/3|100.0|16.612256302326838|22.846329155405588|
|S05|high|1|evaluated|3/3|100.0|16.864101962293383|23.376796002378413|
|D01|high|1|evaluated|3/3|100.0|15.795779464170373|26.342105026494853|
|D02|high|1|evaluated|3/3|100.0|17.200759760045386|26.181913683609313|
|D03|high|1|evaluated|3/3|100.0|16.750798971880553|25.741158933739342|
|D04|high|1|evaluated|3/3|100.0|18.816121765225002|25.320898367177605|
|D05|high|1|evaluated|3/3|100.0|17.423198609202654|26.368142515747863|
|D06|high|1|evaluated|3/3|100.0|16.398310930367835|24.67881217238523|
|D07|high|1|evaluated|3/3|100.0|17.552379763568194|25.7324318521253|
|D08|high|1|evaluated|3/3|100.0|17.448349780297047|24.75056152714609|
|D09|high|1|evaluated|3/3|100.0|16.542656918472677|25.54315702532075|
|D10|high|1|evaluated|3/3|100.0|17.468574229247913|23.725944408541483|
|R01|high|1|evaluated|3/3|100.0|18.81966927276393|23.091858175190254|
|R02|high|1|evaluated|3/3|100.0|18.846428914255128|23.06634841017397|
|R03|high|1|evaluated|3/3|100.0|17.33286206055202|22.947275172209647|
|R04|high|1|evaluated|3/3|100.0|17.508999427371155|23.728359754110574|
|R05|high|1|evaluated|4/4|100.0|16.793448357217134|22.63784411915335|
|C01|high|1|evaluated|3/3|100.0|16.29974811996675|19.188478582845573|
|C02|high|1|evaluated|3/3|100.0|17.064345488717166|18.764076584267|
|C03|high|1|evaluated|3/3|100.0|17.62951836449727|18.273389125483455|
|C04|high|1|evaluated|3/3|100.0|17.36143811738319|19.72244693484235|
|C05|high|1|evaluated|3/3|100.0|19.13377664485098|19.038382506759255|
|X01|high|1|evaluated|3/3|100.0|16.856110880493127|24.80281561624239|
|X02|high|1|evaluated|6/6|100.0|16.74882186920229|25.53602223462452|
|X03|high|1|evaluated|6/6|100.0|16.406270749282136|24.97559514583843|
|X04|high|1|evaluated|4/4|100.0|19.23970379522051|25.306379441579697|
|X05|high|1|evaluated|2/3|87.5|19.04256518528081|22.695823928911498|
|X05|high|2|truncated|0/3|0|25.6844622962563|25.59663498771273|

## Limitations

Synthetic independent tests in a restricted environment. Scores do not certify professional suitability. Windows and PowerShell are outside scope. Compose exercises do not deploy real Docker stacks. Automated proxies cannot establish the absence of vulnerabilities.
