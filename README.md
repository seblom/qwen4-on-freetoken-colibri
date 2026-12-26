# Local Qwen AI setup and coding benchmarks

Run a capable **local AI assistant on a consumer laptop with 32 GB of system RAM and an 8 GB NVIDIA GPU**. This repository provides a complete, validated configuration for running Qwen4 with FreeToken, a local OpenAI-compatible API, command-line chat, text and image processing, long-context inference and integration with local applications. It also provides alternative launch configurations for Qwen3-Coder and Qwen4 with Colibri.

The included benchmark suite helps reproduce and evaluate the configuration before relying on it for everyday tasks. It includes 50 coding exercises, automated text and vision queries, hardware telemetry, raw results, English HTML reports, a concise PDF comparison and an expert-cache sizing experiment.

**For everyday local AI use, follow the [quick start](#quick-start--use-the-models-locally).** To first install the runtime and model weights, see [FreeToken Qwen4 setup](#freetoken-qwen4).

The central finding is that FreeToken provided the highest measured coding throughput and a small accuracy advantage in the tested configurations. Colibri's Q5 cache experiment improved decode throughput substantially when more system RAM was allocated to experts. These results describe the tested checkpoints, runtime settings and machine; a controlled comparison of the same weight file across engines remains open.

## Recommended configuration for local AI

The validated **FreeToken 0.2.5 + Qwen4-35B-A3B-NVFP4** configuration is a practical choice for running AI locally on the tested 32 GB RAM / 8 GB VRAM laptop. With hybrid CPU/GPU inference, automatic expert fetch, 8 CPU threads, 512 GPU expert slots and a 135,168-token context, it provides responsive text generation, strong coding results and multimodal capabilities. Use high reasoning for demanding coding and analysis tasks or reasoning off for everyday requests where lower latency is preferable.

The high-reasoning coding benchmark achieved 96% final pass rate and 58.53 generation tokens/s. A separate multimodal test verified 132,363 real tokens. The local OpenAI-compatible API allows applications and tools to use the model without sending inference requests to a cloud service. See the [FreeToken setup instructions](#freetoken-qwen4) for the exact configuration and startup commands. Results may vary with hardware, context length, workload and concurrent applications.

[Download the two-page benchmark comparison PDF](results/benchmark_comparison_summary.pdf).

## Quick start — use the models locally

The launch scripts below start an OpenAI-compatible inference API, independently of the benchmark. Once the prerequisites, runtime and model weights have been installed, the same running server can be used for interactive chat, application integration or a benchmark. Run the commands from the repository root and use one model server at a time on the tested 32 GB RAM laptop.

### 1. Choose and start a model server

| Model / backend | Start command | Context (tokens) | Local API base URL | API model ID |
|---|---|---:|---|---|
| **Qwen4 NVFP4 / FreeToken (recommended)** | `./s_start_qwen4_freetoken.sh start` | **135,168** | `http://127.0.0.1:28080/v1` | `Qwen4-35B-A3B` |
| Qwen3-Coder Q5_K_M / FreeToken | `./s_start_qwen3_coder.sh start` | 102,400 | `http://127.0.0.1:28081/v1` | `Qwen3-Coder-30B-A3B-Instruct-Q5_K_M` |
| Qwen4 BetterQ NVFP4 / FreeToken (experimental) | `./s_start_qwen4_betterQ.sh start` | 135,168 | `http://127.0.0.1:28080/v1` | `Qwen4-35B-A3B` |
| Qwen3.6 NVFP4 / FreeToken (legacy) | `./s_start_qwen30B.sh start` | Automatic (runtime-selected) | `http://127.0.0.1:1919/v1` | `Qwen3.6-35B-A3B-NVFP4` |
| Qwen4 UD-Q4_K_XL / Colibri | `./colibri/s_start_qwen4_colibri.sh start q4` | 132,000 | `http://127.0.0.1:28082/v1` | `Qwen4-35B-A3B-Colibri-UD-Q4_K_XL` |
| Qwen4 UD-Q5_K_M / Colibri | `./s_start_qwen4_colibri_q5.sh start` | 132,000 | `http://127.0.0.1:28082/v1` | `Qwen4-35B-A3B-Colibri-UD-Q5_K_M` |

First-time installation and checkpoint download instructions are available for [FreeToken Qwen4](#freetoken-qwen4), [FreeToken Qwen3-Coder](#freetoken-qwen3-coder) and [Colibri Qwen4](#colibri-qwen4). For FreeToken, copy `.env.example` to `.env` before the first launch. Qwen3-Coder additionally requires `./s_start_qwen3_coder.sh prepare` once to build its GGML CUDA kernels and measure bandwidth.

For example, after preparing the recommended FreeToken Qwen4 checkpoint:

```bash
./s_start_qwen4_freetoken.sh check
./s_start_qwen4_freetoken.sh start
./s_start_qwen4_freetoken.sh status
```

All launchers support `start`, `status`, `logs`, `restart` and `stop`. For FreeToken, `start` recreates a stopped project container with the current configuration, while `stop` saves its logs and can be repeated after the container has been removed. Stop the active model before starting another backend. For Colibri, switch between Q4 and Q5 by stopping the current service and starting the desired profile.

The FreeToken Qwen4 context is 135,168 tokens (132 Ki tokens) by default. Override it for one launch with `--context N`; verify the live context using `/v1/models`. BetterQ also starts at 135,168 tokens with input embeddings in host RAM. The longest request tested at that setting used 10,585 tokens. The legacy Qwen3.6 launcher uses the older `freetoken:cuda13` image and requires the NVIDIA checkpoint in the local Hugging Face cache; its context is selected automatically by that runtime. The Colibri contexts are configured capacities; the near-full context inference tests were performed on FreeToken Qwen4 and Qwen3-Coder.

### 2. Connect to the local API

The base URLs above are suitable for any client that supports an OpenAI-compatible chat completions API. The services bind to loopback (`127.0.0.1`), so clients on the same machine can connect directly. These examples use the recommended FreeToken server. To select a different engine, change the port and model ID using the table above.

Check readiness and discover the served model:

```bash
curl -fsS http://127.0.0.1:28080/health
curl -fsS http://127.0.0.1:28080/v1/models
```

Send a chat request directly from a terminal:

```bash
curl -fsS http://127.0.0.1:28080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "Qwen4-35B-A3B",
    "messages": [{"role": "user", "content": "Explain how to create a Python virtual environment."}],
    "reasoning_effort": "off",
    "max_tokens": 512,
    "stream": false
  }'
```

The repository also includes a small command-line client, [`s_query_qwen4.sh`](s_query_qwen4.sh), which automatically discovers the model ID when it is omitted:

```bash
# Stream a text response from FreeToken Qwen4 (the default port).
./s_query_qwen4.sh 'Explain Linux file permissions.'

# Interactive chat and more demanding reasoning.
./s_query_qwen4.sh --interactive --reasoning-effort high --max-tokens 4096

# Ask the local vision-capable Qwen4 model to describe an image.
./s_query_qwen4.sh --image test-data/images/known.png 'Describe the colors and shape in this image.'

# Read text from an image (OCR).
./s_query_qwen4.sh --image test-data/images/known-ocr.png 'Transcribe all visible text.'

# Compare two images in one request.
./s_query_qwen4.sh --image test-data/images/known.png --image test-data/images/known-second.png \
  'Describe each image separately and explain how they differ.'

# Use your own image or prompt document instead of the bundled examples.
./s_query_qwen4.sh --image /path/to/your/image.jpg 'Summarize this image.'
./s_query_qwen4.sh --prompt-file /path/to/your/document.txt --max-tokens 1024

# Query Qwen3-Coder or the currently running Colibri model instead.
./s_query_qwen4.sh --port 28081 'Write a Python CSV parser.'
./s_query_qwen4.sh --port 28082 --reasoning-effort high 'Explain merge sort.'
```

The client supports `--help`, `--model`, `--host`, `--port`, `--max-tokens`, `--reasoning-effort`, `--show-reasoning`, `--image`, `--interactive` and `--json`. For Qwen3-Coder, use text requests with reasoning off. The default local APIs do not require a cloud API account.

### 3. Test the local AI with text and image queries

After starting the recommended FreeToken Qwen4 server, use [`s_bench_qwen4_freetoken.sh`](s_bench_qwen4_freetoken.sh) to automatically submit real queries to the local API at `http://127.0.0.1:28080/v1`. It records the answers, token counts, prefill and generation speed, time to first token, memory usage and GPU temperature. Known-image tests also check expected answers.

```bash
# Quick text test: the same prompt with a cold and warm prefix cache.
./s_bench_qwen4_freetoken.sh --quick

# Automated image description, OCR and multi-image tests (PNG, JPEG, WebP).
./s_bench_qwen4_freetoken.sh --vision

# Submit both the quick text queries and the bundled image queries.
./s_bench_qwen4_freetoken.sh --quick --vision

# Submit your own image to the model (response and performance metrics).
./s_bench_qwen4_freetoken.sh --image /path/to/your/image.jpg

# Test text recall at roughly 8K tokens and multimodal input.
./s_bench_qwen4_freetoken.sh --context 8192 --vision

# Reproduce the long multimodal context experiment on the validated setup.
./s_bench_qwen4_freetoken.sh --context 132512 --multimodal-only-context
```

The text test asks the model to explain how a mixture-of-experts architecture works. Vision cases ask it to identify colors and shapes, count or compare images, and transcribe known text. The long-context test checks whether the model finds specific markers across a large input. The supplied images are stored in [`test-data/images/`](test-data/images/). For custom images the tool records the response without an automatic correctness oracle.

These tests generate timestamped HTML, Markdown, CSV and JSON files in `results/`. For examples of completed tests, see the [inference and vision report](results/performance_report.html). Use `s_query_qwen4.sh` when you want to ask your own questions or chat interactively; use `s_bench_qwen4_freetoken.sh` when you want repeatable tests and performance measurements. Both use the same local AI service.

### 4. Run a coding benchmark against the active server

Use [`coding-benchmark/s_run_coding_benchmark.sh`](coding-benchmark/s_run_coding_benchmark.sh) with the matching profile. The commands below start the test suite against an already-running server; each run writes its own reports.

| Active model | Benchmark command from the repository root |
|---|---|
| FreeToken Qwen4 | `./coding-benchmark/s_run_coding_benchmark.sh --full --thinking high --run-id my-qwen4` |
| FreeToken Qwen3-Coder | `./coding-benchmark/s_run_coding_benchmark.sh --full --profile qwen3-coder --run-id my-qwen3` |
| Colibri Qwen4 Q4 | `./coding-benchmark/s_run_coding_benchmark.sh --full --profile qwen4-colibri --model Qwen4-35B-A3B-Colibri-UD-Q4_K_XL --timeout 1800 --run-id my-colibri-q4` |
| Colibri Qwen4 Q5 | `./colibri/s_run_qwen4_colibri_q5.sh my-colibri-q5` |

Choose `--quick` for the short subset, or `--exercise P01 --retries 0` for a single exercise. Use a fresh `--run-id` for a new session and `--resume` to continue an existing one. The benchmark prints each result as it finishes and updates `coding-benchmark/runs/<run-id>/benchmark_report.html` incrementally. The standalone Q5 wrapper also produces a comparison HTML at completion. Use [`s_bench_qwen4_freetoken.sh`](s_bench_qwen4_freetoken.sh) for FreeToken inference, context, vision and tuning measurements.

To browse the reports locally, run:

```bash
python3 coding-benchmark/dashboard.py
```

Open `http://127.0.0.1:8095/` to navigate run reports, or open the HTML files directly. The dashboard port serves report pages; the inference API ports are listed above.

## Results at a glance

| Backend and checkpoint | Reasoning | Configured context | Pass@1 | Best after retries | Initial/final score | Prefill t/s | Generation t/s | Mean latency |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| FreeToken Qwen4 NVFP4 | Off | 135,168 | 39/50 (78%) | 45/50 (90%) | 86.05 / 93.70 | 99.91 | 59.78 | 7.05 s |
| FreeToken Qwen4 NVFP4 | High | 135,168 | 46/50 (92%) | **48/50 (96%)** | 94.35 / 97.10 | 102.12 | **58.53** | 23.74 s |
| FreeToken Qwen4 BetterQ | High | 32,768 | 46/50 (92%) | 48/50 (96%) | 94.85 / 96.55 | 88.41 | 41.09 | 35.61 s |
| Colibri Qwen4 UD-Q4_K_XL | High | 132,000 | 45/50 (90%) | 47/50 (94%) | 93.85 / 96.90 | 24.22 | 24.48 | 59.85 s |
| FreeToken Qwen3-Coder Q5_K_M | Off | 102,400 | 35/50 (70%) | 37/50 (74%) | 82.60 / 86.85 | 55.99 | 46.32 | 8.40 s |

Throughput and latency are arithmetic means for first attempts. FreeToken exposes server timing; Colibri timing is estimated from client streaming and usage. The comparison HTML includes a common client-side timing method where available. FreeToken's Qwen4 high run was about 2.4× faster in generation than Colibri's Q4 run. Including the separate 16,384-token follow-ups raises FreeToken high to 49/50 (P10 recovered) and Colibri Q4 to 48/50 (B09 recovered). These supplements use a different output budget and are kept outside the main matrix.

The original Colibri Q5 run stopped after its first exercise because of low throughput. One matched P01 experiment then tested a larger host expert pool.

| Q5 P01 | Automatic pool | Explicit 14 GiB pool |
|---|---:|---:|
| Actual expert pool | 11.04 GiB | 14.00 GiB |
| Generation rate | 9.15 t/s | **30.37 t/s** |
| Prefill rate | 13.06 t/s | 12.33 t/s |
| Duration | 122.87 s | 63.22 s |
| Output tokens | 1,019 | 1,548 |
| Minimum available system RAM | 10,240 MiB | 2,899 MiB |
| Checks passed | 1/3 | 1/3 |

Generation improved by 3.32× in this single trial. The larger pool held 6,530 of 10,128 non-GPU experts, up from 5,148. The engine's resident memory reached approximately 24 GiB. Route history and cache state differed after restart; this is one performance observation, with no demonstrated accuracy gain. A machine with 64 GB RAM could potentially keep more experts resident, but that configuration was not measured.

### December 26 follow-up tests

**FlashML remains the recommended everyday setup.** It matched BetterQ on solved exercises at the same 8,192-token budget, generated 42% more tokens per second and completed a 132,363-token multimodal request. The two configurations differ in precision, expert cache, prefill overlap and memory placement.

- [BetterQ full run](coding-benchmark/runs/betterq-full-20261226-133831/results.csv) covered 50 exercises in 53 attempts. P01 and B09 hit the output limit. [Repeating just those two at 16,384 tokens](coding-benchmark/runs/betterq-p01-b09-high-16k/results.csv) recovered both. The combined 50/50 uses two budgets. The uniform-budget result remains 48/50.
- [BetterQ at 135,168 context](coding-benchmark/runs/betterq-132k-p01-b09-high-16k/results.csv) passed P01 on the second attempt and B09 on the first. The longest request used 505 input and 10,080 output tokens. Peak VRAM was 7,361 MiB. The full context window still needs a long-input test.
- [Colibri Q5_K_M on B10 and X05](coding-benchmark/runs/qwen4-colibri-q5-ram20-pool9-b10-x05-132k/results.csv) passed B10 on the first attempt at 17.31 prefill and 27.63 generation tok/s. X05 passed two of three checks on all three attempts. Its generation rates were 23.90, 27.58 and 27.83 tok/s. The Q5 budget was 16,384 tokens, twice the original Q4 budget.

For Q5, a 25 GB RAM budget triggered the 2,048 MiB free-memory guard with 14, 12 and 9 GiB host pools. Reducing the RAM budget to 20 GB cut the per-layer cache from 121 to 67 slots. With a 9 GiB pool the run finished with at least 3,122 MiB available RAM, peak VRAM of 7,393 MiB and zero SSD swap.

### Local coding lab

[Play Prisma, run the checks and explore the recorded experiments](lab/README.md). The verified build opens with `./lab/s_start_lab.sh` and the offline checks run with `./lab/s_run_lab.sh test`.

BetterQ built a browser puzzle from scratch and requested a Firefox screenshot. Its final claim of 15/15 passed checks disagreed with the independent rerun, which found 12 passes among 14 actual tests. The screenshot also showed horizontal pieces where the specification required vertical trios.

In a separate repair exercise, five autonomous rewrites used 43,643 local tokens and ended at 5/8. Targeted edits with explicit guidance took 2,397 local tokens and passed eight logic checks and six Firefox checks. A paired visual test showed that adding a screenshot helped the model render all three landing-preview gems instead of one. This single experiment does not establish a general accuracy gain or OpenAI token savings. A controlled comparison would need fresh sessions and identical acceptance tests.

## Reports and raw data

Download or clone the repository and open these standalone HTML files in any browser. GitHub displays HTML source in its file viewer. The Markdown summary can be read directly on GitHub.

- [Summary PDF — accuracy, performance, memory and recommended local AI setup](results/benchmark_comparison_summary.pdf)
- [All coding runs and reports](coding-benchmark/reports/index.html)
- [FreeToken vs Colibri Qwen4, reasoning high](coding-benchmark/reports/comparison_qwen4_colibri_freetoken_high.html)
- [Qwen3-Coder vs Qwen4 on the common exercises](coding-benchmark/reports/comparison_qwen3_coder_qwen4.html)
- [Colibri Q5 host-memory experiment](coding-benchmark/reports/comparison_qwen4_colibri_q5_pool14_p01.html)
- [Inference, vision, context and tuning measurements](results/performance_report.html)
- [Complete result summary](REPORT.md)

The original December 18 coding runs include `run.json`, `summary.json`, `results.csv`, an English `benchmark_report.html` and the original per-attempt request, response, candidate, SSE stream and hardware evidence. Report explanations and exercise descriptions are in English. The December 26 follow-ups include per-attempt CSV files and JSON summaries. The historical prompts and model responses remain in their original language for reproducibility. Machine-specific home paths, host identifiers and GPU UUIDs have been anonymized.

The original test vectors and reference solutions are published under `coding-benchmark/private/`. They are withheld from the model during evaluation. Future models may encounter the published dataset during training, so this is a public regression benchmark rather than a permanently unseen test set.

## Test machine

- HP OMEN laptop, AMD Ryzen AI 9 365 (10 cores / 20 threads).
- 32 GB installed RAM, approximately 30.35 GiB usable.
- NVIDIA GeForce RTX 5070 Laptop GPU, 8,151 MiB reported VRAM; NVIDIA driver 620.85.02.
- Fedora Linux 45, CUDA 13.0.2 container for FreeToken, native CUDA build for Colibri.
- Local SSD and zram. SSD swap stayed unused during the validated runs. Only one inference engine ran at a time.

## Models and runtimes

| Model | Checkpoint and revision | Weight size | Runtime |
|---|---|---:|---|
| Qwen4-35B-A3B | [`FlashML/Qwen4-35B-A3B-NVFP4`](https://huggingface.co/FlashML/Qwen4-35B-A3B-NVFP4), `471915c07e6750d34d44710b8b4cd2e400a8c4b9` | 44.8 GB | FreeToken 0.2.5 |
| Qwen3-Coder-30B-A3B-Instruct | [`unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF`](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF), Q5_K_M, `b17cb02dd882d5b6ab62fc777ad2995f19668350` | 21.73 GB | FreeToken 0.2.5 |
| Qwen4-35B-A3B | [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), UD-Q4_K_XL, `3260a77d6f04ad2a5b227b1915b6a1d148140fad` | 36.239 GB + 0.899 GB mmproj | Colibri 2.4.0 |
| Qwen4-35B-A3B | Same Unsloth revision, UD-Q5_K_M | 42.378 GB + shared mmproj | Colibri 2.4.0 |

FreeToken's checkpoint uses NVFP4 experts, INT8 dense layers, FP8 PLE and BF16 vision. The GGUF checkpoints use different mixed-precision quantization schemes. These differences, expert placement, kernel implementations and KV-cache formats can all affect speed and output quality. NVFP4 is supported by Blackwell hardware. The benchmark does not isolate a causal effect of the engine or quantization alone.

Upstream projects: [FreeToken](https://github.com/FlashML-org/FreeToken) and [Colibri](https://github.com/JustVugg/colibri), pinned Colibri commit `3f367b9bd0b426db1856948c0df94219e1b1a0b7`. Third-party runtime code and model weights are obtained from their respective upstream projects and are subject to their own terms. This repository provides the benchmark harness, configurations and results.

## Requirements and setup

Install Bash, Python 3 (3.10+ for the host harness), Docker, curl, util-linux (`flock`), NVIDIA drivers, `nvidia-smi`, NVIDIA Container Toolkit with CDI and sufficient model storage. Python's standard library is sufficient for the coding harness; Pillow is optional for image resizing. The candidate execution image must be available locally.

```bash
docker pull python:3.11-slim-bullseye
docker pull ubuntu:24.04
docker run --rm --device=nvidia.com/gpu=all ubuntu:24.04 nvidia-smi
cp .env.example .env
```

The launchers bind APIs to localhost. They limit memory, disable container swap and monitor RAM, swap and GPU temperature during benchmarks. Review limits for your hardware. Model downloads require substantial disk space and may require accepting the upstream model terms.

### FreeToken Qwen4

Build the CUDA 13 image and the pinned runtime. The original host had the base image already installed; both Dockerfiles are included to rebuild it.

```bash
docker build -f Dockerfile -t freetoken:cuda13 .
docker build -f Dockerfile.qwen4 -t freetoken:qwen4-cuda13 .
docker run --rm --pull never freetoken:qwen4-cuda13 ft --version
```

Download the pinned checkpoint using the `hf` CLI from the container or a locally installed Hugging Face CLI.

```bash
mkdir -p "$HOME/AI/freetoken/qwen4"
docker run --rm --pull never --user "$(id -u):$(id -g)" \
  -e HF_HOME=/download/.hf -v "$HOME/AI/freetoken/qwen4:/download" \
  --entrypoint /opt/freetoken-venv/bin/hf freetoken:qwen4-cuda13 \
  download FlashML/Qwen4-35B-A3B-NVFP4 \
  --revision 471915c07e6750d34d44710b8b4cd2e400a8c4b9 \
  --local-dir /download/FlashML-Qwen4-35B-A3B-NVFP4
./s_start_qwen4_freetoken.sh check
./s_start_qwen4_freetoken.sh start
```

The tested configuration is `135168` context, hybrid MoE, automatic fetch, 8 CPU threads, 512 GPU expert slots, NVFP4 KV cache, FP8 index cache, disk-backed PLE, 512 prefill chunk, CUDA graph batch size 1, page size 64, memory ratio 0.85 and a 24 GiB container limit. Vision weights stay on the host. A bandwidth profile is hardware-specific; the included profiles are anonymized evidence. Generate a profile on your own machine rather than copying the old host identifiers:

```bash
docker run --rm --pull never --device=nvidia.com/gpu=all --memory 24g --memory-swap 24g \
  -v "$HOME/AI/freetoken/qwen4/FlashML-Qwen4-35B-A3B-NVFP4:/model:ro" \
  -v "$PWD/cache/freetoken:/root/.cache/freetoken" \
  freetoken:qwen4-cuda13 ft bench bw --dtype nvfp4 --model /model --cpu-threads 8
```

The server is at `http://127.0.0.1:28080/v1`. Query it with `./s_query_qwen4.sh 'Explain DRBD'` or add `--image test-data/images/known.png`. Use `status`, `logs`, `restart` and `stop` on the launcher as needed.

### FreeToken Qwen4 BetterQ

Download the NVIDIA checkpoint separately from FlashML. The four weight shards total 46.88 GB. Verify their hashes before launching.

```bash
model_dir="$HOME/AI/freetoken/qwen4/nvidia-Qwen4-35B-A3B-NVFP4"
hf download nvidia/Qwen4-35B-A3B-NVFP4 \
  --revision 00b1f612ea8c24739c2fc38d010d92ce54349e22 --local-dir "$model_dir"
checksums="$PWD/results/betterq-sha256.txt"
(cd "$model_dir" && sha256sum -c "$checksums")
./s_start_qwen4_betterQ.sh check
./s_start_qwen4_betterQ.sh start
```

The launcher uses 256 expert slots, disables MoE prefill overlap and keeps input embeddings in host RAM. With GPU embeddings, CUDA graph capture ran out of memory. For the original 32K benchmark configuration use `./s_start_qwen4_betterQ.sh restart --context 32768`. Stop any active engine before switching.

### FreeToken Qwen3-Coder

The GGUF file is `Qwen3-Coder-30B-A3B-Instruct-Q5_K_M.gguf` (21,725,584,544 bytes, SHA-256 `4b78837bbec5ee248e4a5642bf608b6793721af41b92589e40c8da0bce58b907`).

```bash
./s_start_qwen4_freetoken.sh stop
mkdir -p "$HOME/AI/freetoken/qwen3-coder"
docker run --rm --pull never --user "$(id -u):$(id -g)" \
  -e HF_HOME=/download/.hf -v "$HOME/AI/freetoken/qwen3-coder:/download" \
  --entrypoint /opt/freetoken-venv/bin/hf freetoken:qwen4-cuda13 \
  download unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF \
  Qwen3-Coder-30B-A3B-Instruct-Q5_K_M.gguf \
  --revision b17cb02dd882d5b6ab62fc777ad2995f19668350 \
  --local-dir /download/unsloth-Qwen3-Coder-30B-A3B-Instruct-GGUF
./s_start_qwen3_coder.sh prepare
./s_start_qwen3_coder.sh start
```

`prepare` compiles GGML CUDA kernels and profiles bandwidth before loading the full model. The tested settings are 102,400 context, FP8 per-token-head KV, 8 CPU threads, 192 GPU expert slots, chunk 256, prefill overlap disabled, and one request. The model was tested without explicit reasoning. A 132,000-token context was estimated to exceed available VRAM under this configuration. The actual 102,400-capacity long-context test processed 102,058 input plus 29 output tokens and returned all three markers correctly. The API listens at `http://127.0.0.1:28081/v1`.

### Colibri Qwen4

Stop other model servers first. Build the exact Colibri revision using your CUDA toolkit and a compatible compiler. On the test machine GCC 16 was rejected by NVCC; GCC/G++ 15 succeeded.

```bash
./s_start_qwen3_coder.sh stop
git clone https://github.com/JustVugg/colibri.git "$HOME/colibri"
git -C "$HOME/colibri" checkout 3f367b9bd0b426db1856948c0df94219e1b1a0b7
make -C "$HOME/colibri/c" qwen38 ARCH=native CUDA=1 CUDA_ARCH=native NVCC_CCBIN=g++-15 CC=gcc-15 -j2
```

The Q4 checkpoint was originally prepared through `coli setup`; the following pin-and-import procedure specifies the exact saved revision. Install the Hugging Face CLI locally for these download commands, or use the container downloader above with appropriate mounts. From repository root:

```bash
model_dir="$PWD/colibri/models"
mkdir -p "$model_dir/qwen4-35b" "$model_dir/qwen4-35b-q5"
hf download unsloth/Qwen4-35B-A3B-GGUF \
  --revision 3260a77d6f04ad2a5b227b1915b6a1d148140fad \
  --include 'UD-Q4_K_XL/*' 'mmproj-F16.gguf' --local-dir "$model_dir/qwen4-35b"
python3 "$HOME/colibri/c/tools/gguf_import.py" \
  "$model_dir/qwen4-35b/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf" \
  "$model_dir/qwen4-35b" --mode link --mmproj "$model_dir/qwen4-35b/mmproj-F16.gguf"
hf download unsloth/Qwen4-35B-A3B-GGUF \
  --revision 3260a77d6f04ad2a5b227b1915b6a1d148140fad \
  --include 'UD-Q5_K_M/*' --local-dir "$model_dir/qwen4-35b-q5"
python3 "$HOME/colibri/c/tools/gguf_import.py" \
  "$model_dir/qwen4-35b-q5/UD-Q5_K_M/Qwen4-35B-A3B-UD-Q5_K_M-00001-of-00002.gguf" \
  "$model_dir/qwen4-35b-q5.colibri" --mode link --mmproj "$model_dir/qwen4-35b/mmproj-F16.gguf"
```

Expected SHA-256 values for every shard and the mmproj are in [colibri/evidence/expected-sha256.json](colibri/evidence/expected-sha256.json). The generic launcher uses a transient user systemd service for persistence, `--ctx 132000`, `--ram 25`, `--vram 6.2`, GPU 0, quality policy, auto-tier, one KV slot and one queued request. It sets `COLI_CUDA_CHAIN_ROWS=64`, `COLI_CUDA_CHAIN_LAYERWISE_ROWS=64`, `COLI_CUDA_CHAIN_PROMPT_STAGE_MB=128` and `Q38_MTP=0`. Initial experiments at 256,000 context and the per-matrix fallback were much slower. The 132,000 context was configured and reported by the API; a near-full Colibri prompt was not tested.

```bash
./colibri/s_start_qwen4_colibri.sh plan q4
./colibri/s_start_qwen4_colibri.sh start q4
./colibri/s_start_qwen4_colibri.sh status
# When ready to switch checkpoint:
./s_start_qwen4_colibri_q5.sh restart
# Stop the engine:
./colibri/s_start_qwen4_colibri.sh stop
```

The dedicated Q5 launcher uses the tested 20 GB RAM budget and 9 GiB pool. Q4 defaults to 8,192 output tokens. Q5 defaults to 16,384, including reasoning. Override `COLI_CONTEXT`, `COLI_MAX_OUTPUT`, `COLI_RAM_GB`, `COLI_VRAM_GB` and `COLI_CUDA_CHAIN_POOL_GB` as needed. The API listens at `http://127.0.0.1:28082/v1`.

## Running the coding benchmark

With BetterQ running, `./s_bench_qwen4_betterQ.sh` prints a running comparison against FlashML on the same exercises. Use `--quick` for the short suite or `--resume ID` to continue a run. For the two Colibri Q5 follow-ups, launch `./s_start_qwen4_colibri_q5.sh start` and run

```bash
./coding-benchmark/s_run_coding_benchmark.sh --full --profile qwen4-colibri-q5 \
  --exercise B10 --exercise X05 --timeout 1800 --run-id q5-b10-x05
```


Use a new run ID to retain the archived evidence. Run the profile matching the active engine.

```bash
cd coding-benchmark
# FreeToken Qwen4 (100 exercise/mode combinations)
./s_run_coding_benchmark.sh --full --thinking both --run-id my-qwen4
# FreeToken Qwen3-Coder (50 exercises, reasoning off)
./s_run_coding_benchmark.sh --full --profile qwen3-coder --run-id my-qwen3
# Colibri Q4 (50 exercises, reasoning high)
./s_run_coding_benchmark.sh --full --profile qwen4-colibri \
  --model Qwen4-35B-A3B-Colibri-UD-Q4_K_XL --timeout 1800 --run-id my-colibri-q4
# Colibri Q5 (50 exercises, high, 16K output)
../colibri/s_run_qwen4_colibri_q5.sh my-colibri-q5
```

For a quick subset use `--quick`; to resume use the same ID with `--resume`. To evaluate a single exercise use `--exercise P01`. For an OpenAI-compatible custom server, specify `--adapter openai`, `--base http://127.0.0.1:8080`, `--model MODEL_ID`, and the desired `--thinking` mode. Check hardware monitoring options before running on a different platform.

The host-pool comparison can be reproduced without running the complete Q5 suite. Start Q5 with its default automatic pool, then:

```bash
./s_run_coding_benchmark.sh --full --profile qwen4-colibri-q5 \
  --exercise P01 --retries 0 --timeout 1800 --run-id my-q5-p01
../colibri/s_run_qwen4_colibri_pool_test.sh my-q5-p01 P01 my-q5-pool14-p01
```

The second command restarts the engine with a 14 GiB host pool and runs exactly one attempt. On the test laptop this came close to the RAM limit. If the startup fails, the wrapper restores automatic pool sizing. The benchmark stops on monitored hardware thresholds.

The benchmark prints results after every attempt. HTML/CSV/JSON reports are refreshed incrementally and historical runs are saved in their own directories. To serve the local dashboard use `python3 dashboard.py` and open `http://127.0.0.1:8095/`. No server is needed to read the HTML files offline.

## Methodology and limitations

- 50 synthetic exercises: 10 Python, 10 Bash/Linux, 5 SQL, 10 debugging, 5 refactoring, 5 Docker Compose, 5 security. Difficulty distribution: 15 easy, 20 intermediate, 10 advanced and 5 very complex.
- 144 executable reference cases were verified before benchmark requests. The original dataset and reference digest is `1c47c459711058fa6ce4d6e63bf8d99c336d2798d19dd2eabfd2f47ad2cfcef1`. The model sees only the task prompt and starter code when applicable. It never receives hidden expected outputs or reference solutions. On failure it can receive evaluation feedback for at most two retries.
- Python/Bash/SQLite candidates run in isolated containers with no network, read-only filesystem, UID 65534, 128 MiB memory, one CPU, 32-process limit, all capabilities dropped, no-new-privileges and a timeout/output cap. Compose is evaluated as declarative JSON with semantic contracts rather than deploying services.
- Scoring: 60 correctness, 15 edge cases, 10 maintainability, 10 security, 5 efficiency. The last three use automated proxies. Pass@1 requires passing all checks on the first attempt; best pass uses the strongest observed attempt per exercise. Backend errors and truncated responses remain recorded separately.
- Temperature 0, top-p 1; seed unspecified. Default output budget 4,096 for off, 8,192 for high. The Q5 and supplemental trials use 16,384. Comparisons across these budgets confound quantization and budget effects. Off and high sessions are independent.
- The earliest `qwen4-first` pilot had a Python loader bug and is excluded from accuracy conclusions. The corrected `qwen4-valid` run has 122 requests across both modes. Qwen3's 16K pilot was interrupted for low RAM; its official run contains 78 requests. Q4 Colibri's 256K pilot was interrupted for low speed. The official Q4 run was resumed after B09's supplemental run with a fresh engine cache. The original Q5 run stopped after P01. The later B10 and X05 trials cover only two selected exercises.
- The data is from one hardware configuration and one run per main setup. No repeated randomized trial or confidence interval was measured. Different checkpoint quantizations, context/cache layout and server timing semantics limit causal comparisons.

## Additional inference experiments

FreeToken Qwen4 achieved **132,363 real multimodal tokens** (132,310 input + 53 output) with all three markers and image colors returned correctly, on the 135,168 context configuration. Prefill 385.36 t/s, generation 54.59 t/s, TTFT 344.22 s. PNG, JPEG, WebP, two different images and OCR were tested. One two-nearly-identical-image count failed. Raw historical measurements are in `results/`.

The 48-request FreeToken hybrid/offload tuning matrix found 8 CPU threads with automatic fetch at 60.24 t/s generation versus 28.25 t/s offload, and 245.61 t/s cold-prefix prefill. The best settings were restored before the official Qwen4 benchmark. More detailed measurements and errors are preserved in the performance HTML.

```bash
./s_bench_qwen4_freetoken.sh --quick
./s_bench_qwen4_freetoken.sh --vision
./s_bench_qwen4_freetoken.sh --context 132512 --multimodal-only-context
./s_bench_qwen4_freetoken.sh --tune --context 4096
```

The `--tune` command restarts the local model repeatedly and should be run as a separate experiment. It changes runtime settings during the experiment; restart with the validated `.env` afterwards.

## Repository layout

```text
Dockerfile, Dockerfile.qwen4      FreeToken runtime images
.env.example, config/             Validated settings and historical bandwidth profiles
s_start_*.sh                      Model launchers
lib/                              Query, inference, vision, context and telemetry utilities
coding-benchmark/                 Frozen tasks, reference tests, sandbox, evaluator and reporting
coding-benchmark/runs/            Original coding results and per-attempt artifacts
coding-benchmark/reports/         English offline HTML comparisons
colibri/                          Native launchers and host-pool experiment
colibri/evidence/                 Checkpoint hashes, startup plans and measured host pools
results/                          Inference and long-context measurements
REPORT.md                         English result summary
```

Regenerate all archived English reports offline:

```bash
python3 coding-benchmark/regenerate_reports.py
python3 results/regenerate_performance_report.py
# Optional PDF regeneration (requires uv and ReportLab):
uv run --with reportlab python results/generate_comparison_pdf.py
```

No model files are included. The benchmark does not require network access during inference or candidate execution once dependencies and model files are downloaded.

## License

The original benchmark harness and repository material are distributed under the [GNU General Public License, version 3](LICENSE), as selected in the GitHub repository. Third-party runtimes and checkpoints retain their upstream licenses.
