# Windows + NVIDIA RTX 4060 8 GB — not yet inventoried

Status: **pending**. This directory reserves the platform slot from Issue #4. Nothing here has been
measured; no numbers for this machine should be cited until its own branch adds `REPORT.md` and
`results/`.

Suggested first steps when someone works on that machine (same no-install rule applies):

- Record Windows version, driver version, CUDA runtime visible to `nvidia-smi`, RAM and free disk.
- List existing runners (llama.cpp CUDA/Vulkan builds, Ollama, LM Studio, ComfyUI, TTS tools) and model
  files, without reading any credential or config files.
- `common/measure.py` (uses `nvidia-smi` sampling) and `common/llama_server_bench.py` are stdlib-only
  Python and are intended to run unchanged there; `inventory_linux.py` is Linux-only.
- Use the same test definitions as `strix-halo-ubuntu` so results are comparable. Expect 8 GB VRAM to
  be the binding limit: models above ~7 GB of weights will need partial CPU offload, which must be
  reported as such.
