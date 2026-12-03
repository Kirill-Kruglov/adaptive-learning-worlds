# Local compute inventory and benchmarks

Tracking issue: [#4 Local compute inventory and reproducible benchmarks](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/4).

The question this research answers: **which content-production workflows (LLM text, illustration,
animation, speech, music/audio) can the project run on hardware the team already owns, how fast,
and with what limitations?** It is an input to the Content Studio stage of the
[roadmap](../../docs/ROADMAP.md); it does not select a production stack.

## Layout

```
research/infrastructure/
  README.md                      this file: method and conventions
  common/                        platform-neutral, stdlib-only helpers
    measure.py                   run a command while sampling GPU/host memory, power, temperature
    llama_server_bench.py        throughput client for any running llama.cpp server
    inventory_linux.py           read-only, privacy-preserving Linux inventory -> Markdown
    summarize_llm.py             LLM result files -> Markdown table
    check_results.py             privacy + schema + script checks (run before committing)
  platforms/
    strix-halo-ubuntu/           AMD Ryzen AI Max+ 395, 128 GB unified memory, Ubuntu 24.04, ROCm in Docker
      REPORT.md                  findings, measured vs theoretical, limitations, workflow proposals
      scripts/                   platform-specific benchmark drivers
      results/                   raw outputs (JSON + logs), inventory.md
    windows-rtx4060/             NVIDIA RTX 4060 8 GB, Windows, CUDA (companion PR #5)
      REPORT.md                  Windows inventory, measurements and limitations
      scripts/                   Windows benchmark drivers
      results/                   measured Windows trials
```

One directory per hardware platform. A platform directory is self-contained: its scripts take every
machine-specific path from environment variables, and its `results/` holds only what was measured there.

The Windows platform is delivered independently in [PR #5](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/5). Use that PR for the Windows report until it lands. Windows BERT input slots per second and Ubuntu autoregressive generation tokens per second measure different workloads.

## Rules for this study

- **No installs, downloads or system changes** without explicit owner approval. Benchmarks only use
  software, container images and model weights already present on the machine. Containers run with
  read-only model mounts; benchmark containers that do not need a port run with `--network none`.
- **No secrets or personal data.** Inventory never reads tokens, env vars, history or network config;
  `check_results.py` fails if results contain the local home path, user/host name, e-mail addresses
  or token-like strings. Images unrelated to AI/media work are omitted from the inventory.
- **Measured vs theoretical are labelled separately.** Every number in a report table is either
  *measured* (with the script and raw result file that produced it) or *theoretical/vendor spec*.
- **No child data**, ever. Synthetic prompts, synthetic sketches and package-bundled demo audio only.
- **Shared machine caveat.** Workstations may run other services during benchmarks; reports record
  the GPU-memory baseline at start and note any contention.

## Reproducing

```bash
# 1. inventory (read-only)
python3 research/infrastructure/common/inventory_linux.py --models ~/models > inventory.md

# 2. platform benchmarks (see the platform REPORT.md for the exact environment variables)
research/infrastructure/platforms/strix-halo-ubuntu/scripts/bench_llm.sh
COMFY_DIR=... HF_DIR=... research/infrastructure/platforms/strix-halo-ubuntu/scripts/bench_media.sh

# 3. checks before committing
python3 research/infrastructure/common/check_results.py research/infrastructure/platforms/strix-halo-ubuntu
```

## Adding a platform

1. Create `platforms/<vendor-gpu-os>/` with `scripts/`, `results/` and `REPORT.md`.
2. Reuse `common/` (all stdlib Python; `measure.py` reads amdgpu sysfs or `nvidia-smi`).
3. Keep the same test definitions where possible (pp512 / tg128 at depth 0 and 4096 for LLMs; 1024²
   4-step image edit; 480p 33-frame I2V; TTS real-time factor + ASR round-trip WER/CER) so platforms
   are comparable.
4. Run `check_results.py` and commit on a platform branch.
