# Ubuntu Strix Halo with ROCm

## Access and status

Issue #4 identifies a separate Ubuntu Strix Halo system with 128 GB of unified memory. The Windows session had no access to that host. The actual CPU/GPU SKU, OS/kernel, ROCm version, free memory, runners and weights remain unverified. Throughput and peak memory are pending a run on the Ubuntu machine.

AMD lists Strix Halo in the `gfx1151` family. Check the installed release and actual kernel against AMD's roster and kernel requirements. System RAM, GPU-visible VRAM/GTT pools and available process memory describe different limits. Check all three before choosing model size and context. [AMD hardware roster](https://rocm.docs.amd.com/en/develop/about/release-notes.html) · [AMD kernel requirements](https://rocm.docs.amd.com/en/docs-10.2.0/reference/system-optimization/rdna3-5.html)

## Read-only inventory

Run from the repo root on Ubuntu. Use the existing Python environment that belongs to the AI runtime.

```bash
bash research/infrastructure/benchmarks/ubuntu-inventory.sh
"$PYTHON" -B -c 'import torch; print(torch.__version__, torch.version.hip, torch.cuda.is_available()); print(torch.cuda.get_device_name() if torch.cuda.is_available() else "no GPU")'
ffmpeg -hide_banner -version
ffmpeg -hide_banner -hwaccels
ffmpeg -hide_banner -encoders
```

Set `PYTHON` to an installed interpreter path first. If an existing Ollama server is loopback-only, `ollama list` can enumerate its local tags. Otherwise inventory the configured local model roots and the already installed runners. Check the actual weight files and companion configs/tokenizers. Record approved model identifiers, revisions or hashes, weight sizes and available formats. Keep absolute paths out of the report.

If the same BERT snapshot, diffusion pipeline and VAE are present, run the shared probes. The PyTorch interface uses `cuda` for HIP devices too. The build and detected GPU in the JSON show which backend was used.

```bash
"$PYTHON" -B research/infrastructure/benchmarks/model.py bert "$BERT_SNAPSHOT" --iterations 20
"$PYTHON" -B research/infrastructure/benchmarks/model.py diffusion "$DIFFUSION_SNAPSHOT" --vae "$VAE_SNAPSHOT"
"$PYTHON" -B research/infrastructure/benchmarks/media.py h264-cpu
"$PYTHON" -B research/infrastructure/benchmarks/media.py opus
```

Supply the existing snapshot directories through the variables. Record the model revisions before comparing platforms. NVIDIA NVENC applies to the Windows host. A VA-API or other video encoding path needs a separate encoder/device test.

## Generative LLM benchmark when a local runner and model exist

With an already installed HIP-enabled `llama-bench` and a local instruct GGUF in `GGUF`, run the same shape on CPU and GPU. The same flags also apply to a CUDA build.

```bash
llama-bench --list-devices
/usr/bin/time -v llama-bench -m "$GGUF" -ngl 0  -p 512 -n 128 -t 4 -r 3 -o json
/usr/bin/time -v llama-bench -m "$GGUF" -ngl 99 -p 512 -n 128 -t 4 -r 3 -o json
```

If full offload fails to fit, record the failure and repeat at a fixed lower `-ngl`. Capture actual offload and runner build, prompt-processing and token-generation rates, host RSS and observed peak VRAM/GTT using the available sysfs counters during the run. Label device-wide samples and state the sampling interval. A GPT-style token-generation rate and the BERT input-slot rate describe different workloads. [llama-bench documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md)
