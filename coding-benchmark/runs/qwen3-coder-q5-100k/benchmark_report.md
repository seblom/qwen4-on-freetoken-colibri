# Coding benchmark

Run qwen3-coder-q5-100k · completed · model Qwen3-Coder-30B-A3B-Instruct-Q5_K_M

Progress: 50/50 exercise/mode combinations; 78 requests.
Pass@1: 70.0% (35/50); initial score 82.6/100.
Best pass rate: 74.0%; recovered 2/15 initial failures.

## Methodology

Exercises and reference oracles were prepared before inference. Python, Bash and SQL run in network-isolated containers with a non-root user, read-only filesystem, cap-drop ALL, no-new-privileges and CPU/RAM/process limits. Compose is checked as declarative configuration without deploying services. Correctness and edge cases are tested directly; readability, security and efficiency use explicit automated proxies. Backend errors and truncated responses are recorded separately from functional failures.

## Results by mode, category and difficulty

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|off|50|70.0|82.6|74.0|55.99|46.32|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|Bash and Linux|10|50.0|69.75|50.0|51.04|47.88|
|Debugging|10|90.0|92.75|90.0|66.57|45.23|
|Docker and Compose|5|60.0|81.5|80.0|62.82|46.03|
|Python|10|50.0|75.0|60.0|48.73|46.96|
|Refactoring|5|100.0|100.0|100.0|69.43|43.92|
|SQL|5|80.0|85.5|80.0|44.61|46.98|
|Security|5|80.0|84.0|80.0|50.37|46.13|

| Group | N | Pass@1 % | Score | Pass after retry % | Prefill t/s | Generation t/s |
|---|---:|---:|---:|---:|---:|---:|
|advanced|10|60.0|69.5|70.0|60.65|45.25|
|easy|15|93.33|95.17|93.33|50.2|46.6|
|intermediate|20|65.0|86.25|70.0|50.5|47.09|
|very complex|5|40.0|56.5|40.0|86.01|44.56|

## Comparison on common exercises and modes

| Model | Mode | N | Pass@1 % | Final pass rate % | Score | Prefill t/s | Generation t/s |
|---|---|---:|---:|---:|---:|---:|---:|
|Qwen4-35B-A3B|off|50|78.0|90.0|86.05|99.91|59.78|
|Qwen3-Coder-30B-A3B-Instruct-Q5_K_M|off|50|70.0|74.0|82.6|55.99|46.32|

Speed may depend on prefix caching, configured context and request order. Each model uses its own inference configuration.

## Results per attempt

| ID | Mode | Attempt | Status | Test | Score | Prefill t/s | Generation t/s |
|---|---|---:|---|---:|---:|---:|---:|
|P01|off|1|evaluated|3/3|100.0|57.96134512173105|47.238390017643745|
|P02|off|1|evaluated|3/3|100.0|35.975942199673156|47.38500746328552|
|P03|off|1|evaluated|3/3|100.0|25.177249955649383|43.936326448160486|
|P04|off|1|evaluated|2/3|87.5|47.856996696947064|47.0695099992093|
|P04|off|2|evaluated|2/3|87.5|33.961833933028046|45.34146470901421|
|P04|off|3|evaluated|2/3|87.5|30.69749218456776|41.30821070902339|
|P05|off|1|evaluated|2/3|87.5|44.6691945666051|47.6754450390867|
|P05|off|2|evaluated|2/3|87.5|56.74488734327816|46.664141774264316|
|P05|off|3|evaluated|2/3|87.5|28.995167831862602|42.143526192885616|
|P06|off|1|evaluated|3/3|100.0|36.614878429565024|48.77148703601995|
|P07|off|1|evaluated|1/3|27.5|46.794032355064495|47.40469312705767|
|P07|off|2|evaluated|1/3|27.5|134.1436253717281|42.35212273651919|
|P07|off|3|evaluated|1/3|27.5|54.941591039846266|45.478231436091185|
|P08|off|1|evaluated|0/4|20.0|43.0198540239943|47.69208808073324|
|P08|off|2|evaluated|4/4|100.0|133.21160366359777|45.95474543796535|
|P09|off|1|evaluated|3/3|100.0|69.62342461362796|46.796498007085845|
|P10|off|1|evaluated|1/3|27.5|79.63270744163111|45.65186737804356|
|P10|off|2|evaluated|1/3|27.5|41.052287350573266|46.287589278389156|
|P10|off|3|evaluated|1/3|27.5|38.655746655491775|45.280800518289574|
|B01|off|1|evaluated|3/3|100.0|74.38454432275047|48.6335570737741|
|B02|off|1|evaluated|3/3|100.0|33.46715012171925|47.46833168340457|
|B03|off|1|evaluated|3/3|100.0|32.810440787892645|47.18895462025636|
|B04|off|1|evaluated|3/3|100.0|47.407506471143535|47.25801311810632|
|B05|off|1|evaluated|0/3|20.0|46.76188273644922|47.437678241612566|
|B05|off|2|evaluated|0/3|20.0|58.483293605705796|41.96613987286314|
|B05|off|3|evaluated|0/3|20.0|32.147403799167606|46.352552322603216|
|B06|off|1|evaluated|2/3|87.5|46.62494715881729|48.014998146658144|
|B06|off|2|evaluated|2/3|87.5|24.734610292634166|47.24130754468862|
|B06|off|3|evaluated|2/3|87.5|41.71351628739592|47.18495463520056|
|B07|off|1|evaluated|3/3|100.0|44.874795950648405|49.25836496247712|
|B08|off|1|evaluated|0/3|20.0|52.127828651262966|48.514499583695056|
|B08|off|2|evaluated|0/3|20.0|80.99759187102649|46.88583077008395|
|B08|off|3|evaluated|1/3|27.5|76.99349257848472|41.66129668698575|
|B09|off|1|evaluated|2/3|35.0|65.9518007276357|47.4292507450706|
|B09|off|2|evaluated|2/3|35.0|24.83684016862377|45.663613074012744|
|B09|off|3|evaluated|2/3|35.0|22.33581208377918|46.055256767674216|
|B10|off|1|evaluated|2/3|35.0|65.96416339242052|47.58175772730699|
|B10|off|2|evaluated|1/3|80.0|50.0385920505071|42.334128867969135|
|B10|off|3|evaluated|1/3|27.5|51.14554996043614|46.71257404284918|
|S01|off|1|evaluated|3/3|100.0|64.91712424230552|46.794822044465334|
|S02|off|1|evaluated|3/3|100.0|41.16210450774958|47.578251534064286|
|S03|off|1|evaluated|1/3|27.5|37.58602666675641|47.58114798244586|
|S03|off|2|evaluated|1/3|27.5|47.41335482189105|46.66399273422098|
|S03|off|3|evaluated|1/3|27.5|58.25369454915923|47.77364198708642|
|S04|off|1|evaluated|3/3|100.0|39.39110604506909|47.49559204019631|
|S05|off|1|evaluated|3/3|100.0|40.00818235038859|45.45685305632512|
|D01|off|1|evaluated|1/3|27.5|37.55710153238458|45.91817500611321|
|D01|off|2|evaluated|1/3|27.5|40.6749535730794|46.48170529894365|
|D01|off|3|evaluated|1/3|27.5|43.76457115974106|48.78823528611087|
|D02|off|1|evaluated|3/3|100.0|54.09129903661571|47.05934819999265|
|D03|off|1|evaluated|3/3|100.0|46.33540749895484|47.63184562279893|
|D04|off|1|evaluated|3/3|100.0|67.11632734870983|46.29799144436465|
|D05|off|1|evaluated|3/3|100.0|51.15904921814982|46.590428968630164|
|D06|off|1|evaluated|3/3|100.0|54.26089819773907|47.992048620852934|
|D07|off|1|evaluated|3/3|100.0|59.14534853082772|43.28868188484597|
|D08|off|1|evaluated|3/3|100.0|95.47498452908413|43.10024840412641|
|D09|off|1|evaluated|3/3|100.0|78.49698486951824|42.44284668616936|
|D10|off|1|evaluated|3/3|100.0|122.05411627166283|41.96161759229105|
|R01|off|1|evaluated|3/3|100.0|67.2213395986632|44.35118343295822|
|R02|off|1|evaluated|3/3|100.0|63.70226232939523|47.758941102247924|
|R03|off|1|evaluated|3/3|100.0|76.23257464679072|42.92136748195818|
|R04|off|1|evaluated|3/3|100.0|60.01878915151932|42.371437901533184|
|R05|off|1|evaluated|4/4|100.0|79.95429031528823|42.18870575102529|
|C01|off|1|evaluated|3/3|100.0|86.58744469138698|46.685711416667615|
|C02|off|1|evaluated|3/3|100.0|54.04366001093576|45.30779875736192|
|C03|off|1|evaluated|3/3|100.0|58.85298341877798|47.28026502330292|
|C04|off|1|evaluated|2/3|87.5|47.430087850362916|45.82783403254668|
|C04|off|2|evaluated|3/3|100.0|57.68018229836345|46.20573369780903|
|C05|off|1|evaluated|0/3|20.0|67.21070042261567|45.02844190633285|
|C05|off|2|evaluated|0/3|20.0|68.98251085246505|46.06166328590695|
|C05|off|3|evaluated|0/3|20.0|70.66104472127974|42.109997403704554|
|X01|off|1|evaluated|3/3|100.0|41.37562235657574|45.80746727049282|
|X02|off|1|evaluated|6/6|100.0|44.86864041088435|48.23959024264737|
|X03|off|1|evaluated|6/6|100.0|48.613328765151266|47.56417975922306|
|X04|off|1|evaluated|4/4|100.0|34.55582248144742|43.63896146261247|
|X05|off|1|evaluated|0/3|20.0|82.45758940025382|45.39449120679052|
|X05|off|2|evaluated|2/3|87.5|98.5196851052529|43.74853744092666|
|X05|off|3|evaluated|2/3|87.5|43.4616649277425|43.798722011207396|

## Limitations

Synthetic independent tests in a restricted environment. Scores do not certify professional suitability. Windows and PowerShell are outside scope. Compose exercises do not deploy real Docker stacks. Automated proxies cannot establish the absence of vulnerabilities.
