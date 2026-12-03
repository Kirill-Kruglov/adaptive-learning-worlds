# Windows RTX 4060 laptop

Observed on 2026-12-03 for [Issue #4](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/4). This report covers Windows only. The measured Ubuntu inventory and shared methods are maintained in [PR #6](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/6). The benchmarks used synthetic inputs and files already present. No drivers, packages or models were installed or downloaded.

## Hardware and environment

| Component | Observed |
| --- | --- |
| OS | Windows 11 Home x64 25H2, build 26200.9974. PowerShell 7.6.9 |
| CPU | Intel Core i7-14700HX, 28 logical processors visible |
| System RAM | 15.72 GiB usable, 4.01 GiB available during the inventory snapshot |
| Discrete GPU | GeForce RTX 4060 Laptop GPU, compute capability 8.9, 8,188 MiB reported VRAM and 7,956 MiB free at the inventory snapshot. Driver 617.42, WDDM |
| Integrated GPU | Intel UHD Graphics, Windows driver 32.0.101.6790. No inference or encoding test on this adapter |
| CUDA | NVIDIA driver reports CUDA UMD 13.4. The local compiler installations are CUDA 12.6.85 and 12.8.93. PyTorch used its own 12.8 build and saw native BF16 and cuDNN 9.7.1. |
| Developer tools | Git 2.55.0.windows.3, Node 24.22.3, uv 0.13.4. uv discovered local CPython 3.12.9, 3.12.10 and 3.14.7. The shell's Windows Store `python` and `py` aliases did not launch. WSL reported unavailable. |

Windows power mode and GPU power limit were not captured. GPU clocks, free memory and background load can vary between runs.

## Installed runtimes and content tools

| Area | Observed | Compatibility |
| --- | --- | --- |
| ComfyUI workspace | Existing workspace with a functioning Python 3.12.9 virtual environment. PyTorch 2.7.0+cu128, torchvision 0.22.0+cu128, torchaudio 2.7.0+cu128, Transformers 4.52.3, Diffusers 0.33.1, Accelerate 1.7.0, Safetensors 0.5.3 | Benchmarks use the interpreter directly. Editor version and custom nodes were outside the inference check. CUDA initializes even though the build's reported compile targets do not include an explicit `sm_89` entry. |
| Other ML packages in that environment | JAX 0.6.1, TensorFlow 2.19.0, both ONNX Runtime CPU 1.22.0 and GPU 1.18.0 distributions. ONNX Runtime imported as 1.18.0 and listed CUDA, TensorRT and CPU providers. | Provider enumeration does not exercise provider DLLs or kernels. The overlapping ONNX installations make import order and version important when choosing an environment. JAX, TensorFlow and ONNX execution providers were not benchmarked. |
| Text generation | No Ollama, LM Studio, llama.cpp, KoboldCpp or vLLM runner detected in checked commands, app locations or package allowlist. No GGUF appeared in the reviewed caches or ComfyUI weight tree. | BERT is an encoder with a masked-token head. Autoregressive inference speed and context limits remain unknown. |
| Video and audio | FFmpeg 9.0.2 full build with ffprobe and ffplay. FFmpeg lists H.264, HEVC and AV1 NVENC, CPU x264, AAC, and Opus. OBS Studio 32.2.1 is registered. | H.264 NVENC, CPU x264 and CPU Opus ran successfully. HEVC/AV1, Quick Sync and OBS capture remain untested. |
| Synthesis and transcription | Registry lists Windows English and Russian voices. CTranslate2 4.6.0 saw one CUDA device and faster-whisper 1.1.1 is present. No local Whisper weights were found in the checked caches. | Windows System.Speech synthesized in the standard desktop context. Voice discovery failed in the restricted shell. Russian voices and ASR remain untested. CUDA discovery in CTranslate2 confirms only device enumeration. |
| Other creative tools | Blender, Krita, Inkscape, Godot, Audacity, Piper, SoX, FluidSynth and LMMS were not detected in the checked inventory surfaces. | ComfyUI weights, Python and FFmpeg are the confirmed local authoring assets. A separate desktop or music authoring workflow needs verification. |

## Local weights

The Hugging Face cache contained BERT Base Uncased (420 MiB), Realistic Vision V4.0 noVAE (3.66 GiB of UNet and text-encoder weights), its separately cached SD VAE (319 MiB), and SD 1.5 inpaint ControlNet (1.35 GiB). XXMix 9Realistic V4.0 had some cached weights but lacked key pipeline weights at the inspected revision. A SigLIP cache directory contained no usable weight files. Torch Hub contained AlexNet (233 MiB).

The ComfyUI model tree contained 3 checkpoints (24.51 GiB total), including FLUX.1 and an SD 1.5 filename, plus 3 diffusion weights (35.94 GiB total) including Wan 2.2, 5 LoRAs, Wan VAEs, a UMT5 text encoder, CLIP vision, SAM, Grounding DINO, IP-Adapter, U2Net and other supporting weights. Families are based on local filenames. The full model graph and license provenance need verification before production. File sizes describe storage. Loading high-precision FLUX or Wan weights and their companion components unmodified may exceed the laptop's 8 GiB VRAM and 15.72 GiB of usable system RAM. Chosen precision, quantization, offload and graph composition determine the workable envelope.

## Measurements

See [per-trial data](results/windows-benchmarks.json). Times and rates are medians of three serial repeats. PyTorch reports allocator peaks across model loading, warm-up and timing. The NVIDIA device-wide peak comes from polling and can miss short spikes. CPU BERT used four PyTorch threads. BERT and AlexNet were FP32, batch size one. The NVENC and x264 presets exercise different encoder configurations. FFmpeg throughput includes generation of the test signal and encoding to a null muxer.

| Workload | Median latency or runtime | Median throughput | Peak host MiB | Peak GPU MiB |
| --- | ---: | ---: | ---: | --- |
| BERT masked-token inference, CUDA | 9.0 ms per forward | 3,555 input slots/s | 1,454 | 437 allocated / 474 reserved |
| BERT masked-token inference, CPU | 41.1 ms per forward | 778 input slots/s | 1,348 | — |
| AlexNet forward pass, CUDA | 1.5 ms per image | 685 images/s | 1,367 | 248 allocated / 266 reserved |
| Realistic Vision + SD VAE, CUDA FP16, 512×512, 20 steps | 2.657 s per image | 0.38 images/s | 6,388 | 2,675 allocated / 3,248 reserved |
| H.264 x264 veryfast, 300 frames at 1080p | 2.426 s | 124 frames/s | 330 | — |
| H.264 NVENC p4, 300 frames at 1080p | 0.719 s | 417 frames/s | 544 | 192 device-wide sampled |
| Mono tone, attenuate and encode Opus, 30 s at 48 kHz | 0.118 s | 254 audio seconds/s | 21 | — |
| System.Speech, Microsoft Zira Desktop, 6.75 s of mono PCM | 0.0227 s | 298 audio seconds/s | 125 | — |

BERT used 32 padded input slots per forward pass. Autoregressive LLM generation throughput was unmeasured on Windows. The model checks validate finite outputs and a non-constant image.

## Production rights and workflow candidates

The published model cards list Apache-2.0 for BERT, CreativeML Open RAIL-M for Realistic Vision and MIT for the SD VAE. The Torchvision documentation calls for checking pretrained weight and dataset terms separately. AlexNet weights, the Windows voice, other cached models and the rights to redistribute derivative media remain unverified. These are benchmark-only until an owner verifies the exact revisions, model and asset terms, provenance and intended distribution. This report ships no weights or generated media. [BERT](https://huggingface.co/google-bert/bert-base-uncased) · [Realistic Vision](https://huggingface.co/SG161222/Realistic_Vision_V4.0_noVAE) · [SD VAE](https://huggingface.co/stabilityai/sd-vae-ft-mse) · [Torchvision weights](https://docs.pytorch.org/vision/stable/models.html)

For offline authoring, try a small approved local instruct GGUF for drafts, the measured diffusion path for concept art and reviewed sprite layers for the Pond's interactive animation. Use FFmpeg for previews and audio cleanup. The built-in voice can supply temporary narration for internal timing tests. Evaluate a licensed local voice for release, and start music trials with original procedural note patterns or an approved sequencer. Record tool and model revisions, source rights and reviewer decisions, keeping scientific explanations and fictional narration separately reviewable.

## Reproduce from the repository root

Use an existing ComfyUI interpreter and current local cache snapshots. This machine used BERT revision `86b5e0934494bd15c9632b12f734a8a67f723594`, Realistic Vision revision `1685907c0283c7278ba26c5fe561506f564b48d3` and VAE revision `31f26fdeee1355a5c34592e401dd41e45d25a493`. Resolve those revisions explicitly if cache refs change.

```powershell
$scripts = 'research/infrastructure/platforms/windows-rtx4060/scripts'
$python = 'path\to\existing-ai-env\Scripts\python.exe'
$hf = Join-Path $env:USERPROFILE '.cache\huggingface\hub'
$bert = Join-Path $hf 'models--bert-base-uncased\snapshots\86b5e0934494bd15c9632b12f734a8a67f723594'
$image = Join-Path $hf 'models--SG161222--Realistic_Vision_V4.0_noVAE\snapshots\1685907c0283c7278ba26c5fe561506f564b48d3'
$vae = Join-Path $hf 'models--stabilityai--sd-vae-ft-mse\snapshots\31f26fdeee1355a5c34592e401dd41e45d25a493'
$alexnet = Join-Path $env:USERPROFILE '.cache\torch\hub\checkpoints\alexnet-owt-7be5be79.pth'

nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free,compute_cap --format=csv
nvidia-smi --version
& $python -B -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
ffmpeg -hide_banner -hwaccels
ffmpeg -hide_banner -encoders

& $python -B "$scripts/model.py" bert $bert --iterations 20
& $python -B "$scripts/model.py" bert $bert --device cpu --iterations 20
& $python -B "$scripts/model.py" alexnet $alexnet --iterations 100
& $python -B "$scripts/model.py" diffusion $image --vae $vae
& $python -B "$scripts/media.py" h264-cpu
& $python -B "$scripts/media.py" h264-nvenc --sample-vram
& $python -B "$scripts/media.py" opus
& "$scripts/windows-speech.ps1"
```

Run the speech probe in a regular Windows desktop PowerShell session with an enabled local voice for the selected culture. It synthesizes a fixed line into a disposable memory stream at 22,050 Hz. The working set includes PowerShell and describes the current process.

For LLM benchmarking after an existing CUDA-enabled `llama-bench` is available, set `$gguf` to a local instruct model and use the same prompt and generation lengths as on Ubuntu.

```powershell
llama-bench --list-devices
llama-bench -m $gguf -ngl 0  -p 512 -n 128 -t 4 -r 3 -o json
llama-bench -m $gguf -ngl 99 -p 512 -n 128 -t 4 -r 3 -o json
```
