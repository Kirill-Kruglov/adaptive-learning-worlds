# Strix Halo workstation (Ubuntu 24.04, ROCm in Docker): inventory and benchmarks

Issue: [#4](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/4) · Date of measurements: 2026-12-03 ·
Branch: `infra/strix-halo-ubuntu` · Status: **research input, not a stack decision**

Legend used throughout: **[M]** = measured on this machine by the scripts in `scripts/` (raw data in
`results/`); **[T]** = theoretical / vendor specification / derived estimate, not measured here.

## 1. Summary

- **Hardware.** AMD Ryzen AI Max+ 395 (16 Zen 5 cores), Radeon 8060S iGPU (gfx1151, 40 CU), 128 GB
  unified LPDDR5X. Linux sees 123.5 GiB. The GPU can use up to 91.6 GiB of system memory through GTT, plus a
  2 GiB dedicated carve-out **[M]**. There is no discrete GPU and no CUDA.
- **AI runtimes live only in Docker images.** There is no ROCm on the host. llama.cpp (ROCm 7.2.0), PyTorch
  2.9.1 + ROCm 7.2.4, ComfyUI and Qwen3-TTS/Whisper all run in images that already existed on the machine.
  We installed and downloaded nothing **[M]**.
- **LLM inference works well for MoE models.** Qwen3-30B-A3B generates **~57 tok/s** with ~1000 tok/s prompt
  processing. gpt-oss-20b reaches 66 tok/s, and Qwen3-Next-80B-A3B (45 GiB) still reaches **43 tok/s**.
  Dense 27–31B models reach only **10–12 tok/s**, because memory bandwidth limits generation (§4) **[M]**.
- **Illustration works.** Qwen-Image-Edit-2511 with the 4-step Lightning LoRA turns a flat layout sketch
  into a 1024×1024 picture-book illustration in **~45 s per image warm** (~113 s on the first run) **[M]**.
- **Animation works, but slowly.** Wan2.1 I2V 14B 480p with the 4-step distill LoRA turns that illustration
  into a 2 s, 832×480 clip in **~205 s warm**, about 100× slower than real time. It is useful for previews
  and ambient loops, not for interactive runtime animation **[M]**.
- **Speech works after one setting.** Qwen3-TTS 1.7B on the GPU had a real-time factor of **~15–17** with
  default MIOpen settings. The cause is a convolution-kernel search for every new audio length. Setting
  `MIOPEN_FIND_MODE=FAST` brings it to **~1.9**. faster-whisper large-v3-turbo on the CPU transcribes the
  narration back with **0% WER** (English and Russian) at 4–6× faster than real time (§6) **[M]**.
- **Gaps:** no music-generation model or tool; no NPU runtime (the NPU device exists but is unused); no
  Vulkan llama.cpp build to compare with ROCm; no host monitoring tools (`amd-smi`/`rocm-smi`).
- **Storage.** There are two 2 TB NVMe drives. During this study, the unallocated half of the second drive
  became a 960 GiB `/data` volume. Model weights (396 GiB) now live there, bind-mounted at their old paths.
  Free space is now **508 GiB on the system drive** (was 113 GiB) and **564 GiB on `/data`** (§2.1) **[M]**.
- **Main risks:** the machine is **shared** (a llama-server holding 25 GiB of GPU memory and other services
  run permanently); sustained load reaches **88–91 °C** at the ~129 W package limit; the `/data` drive has
  low write endurance, so it must stay read-mostly.

## 2. Machine

| Item | Value | |
|---|---|---|
| CPU | AMD Ryzen AI Max+ 395, 16 cores / 32 threads, up to 5.19 GHz | [M] |
| GPU | Radeon 8060S, gfx1151, 40 CU, wave32, shader clock up to 2.9 GHz | [M] (rocminfo) |
| Memory | 128 GB LPDDR5X unified; 123.5 GiB visible to Linux; 8 GiB swap | [M] |
| GPU-usable memory | 2 GiB carve-out + GTT 91.6 GiB (`ttm.pages_limit=24000000`); ROCm reports 93,750 MiB | [M] |
| Memory bandwidth | ~256 GB/s (256-bit LPDDR5X-8000) | [T] vendor spec |
| GPU peak compute | ~29.7 TFLOPS FP32 / ~59 TFLOPS FP16 (40 CU × 2.9 GHz, dual-issue/WMMA) | [T] derived |
| NPU | XDNA 2 (`amdxdna` driver loaded, `/dev/accel/accel0`); ~50 TOPS vendor claim | device [M], perf [T] |
| Package power | `power1_average` idle ~50 W, sustained AI load avg 93–117 W, max ~129–130 W | [M] |
| Temperature | 76–91 °C max during runs (APU sensor) | [M] |
| OS / kernel | Ubuntu 24.04.5 LTS, Linux 6.17.0-42 | [M] |
| Storage | 2 × 2 TB NVMe: system `/` 1.83 TiB (**508 GiB free**), `/data` 960 GiB (**564 GiB free**) | [M] |

Full auto-generated inventory: [`results/inventory.md`](results/inventory.md).

### 2.1 Storage

| Drive | Layout | Role | Free (after migration) |
|---|---|---|---|
| Samsung SSD 990 PRO 2 TB | EFI 1 GiB, `/boot` 2 GiB, LUKS → LVM → ext4 `/` 1.83 TiB | OS, Docker images/build cache (~370 GB), projects, HF caches, scratch | **508 GiB** |
| Kingston OM8TAP42048K1 2 TB (OEM; owner reports low write endurance) | EFI, MSR, Windows BitLocker 929 GiB (unused), Recovery 1.3 GiB, **`/data` ext4 960 GiB** | read-mostly model weights | **564 GiB** |

What changed on 2026-12-03, at the owner's request and with the owner running the root steps:
- **New volume.** The 977 GiB unallocated region on the Kingston became an ext4 partition labelled `data`.
  It is mounted at `/data` via `/etc/fstab` by label, with `noatime,nofail`.
- **Weights moved.** `~/models` (20 GGUF files, 338 GiB) and the ComfyUI `models/` tree (58 GiB) were copied
  to `/data` with `rsync -aHAX`. A full `rsync --checksum` pass then showed the copies identical to the
  originals, and the originals were deleted.
- **Old paths kept.** Both directories are **bind-mounted back at their original paths**
  (`x-systemd.requires-mounts-for=/data`), so existing projects and `docker run -v` commands work unchanged.
  Docker's recursive bind also exposes the nested `comfy/models` mount inside a container that mounts the
  parent ComfyUI directory. Both checks passed **[M]**.
- **Checked after the move [M].** systemd generates `data.mount` and the two bind units, all wanted by
  `local-fs.target`. The bind units require `data.mount`: if the Kingston is missing at boot, the system
  still boots (`nofail`) and the bind paths stay empty rather than pointing at wrong data. llama-bench from
  the new location matches the earlier run (Llama-3.2-3B pp512 2390 vs 2391 tok/s, tg128 69 vs 71 tok/s).
- **Copy throughput: 1.2–1.6 GB/s sustained** for 425 GB written (Samsung → Kingston), with no write-cache
  cliff observed **[M]**.

Kept deliberately on the system drive:
- Docker data and build cache, swap and scratch: these are write-heavy and would wear the low-endurance drive.
- `~/.cache/huggingface`: it contains a credential file, and `/data` is not encrypted.
- The 13 GiB TTS/ASR HF cache: it contains root-only files that a non-root copy cannot reproduce.

Wear (`percentage_used`, TB written) could not be read: it needs `nvme-cli` or `smartmontools` plus root.

## 3. Software inventory and compatibility

### Runtimes

| Runtime | Where | Version | Works on gfx1151? | Notes |
|---|---|---|---|---|
| llama.cpp + llama-bench | image `self-agent-llama-server:latest` | b8651 (d3416a4aa), ROCm 7.2.0 | yes [M] | Cannot load `qwen35`/`qwen35moe` GGUFs (Qwen3.6/3.8): `missing tensor blk.N.ssm_conv1d.weight`. **Hangs** on `qwen3next` (80B): weights load, then 26 min at ~1% GPU busy, so it was stopped. |
| llama.cpp server (newer) | image `chattest/llama-next:latest` | build 1-8d60873 (Nov 2026), ROCm 7.2.0 | yes [M] | Runs every architecture tested, including qwen3next and qwen35. Ships no `llama-bench`, so these models were measured through the server API. |
| llama.cpp (old) | `ghcr.io/ggerganov/llama.cpp:server-rocm` | 2024, ROCm 5.6 | not tested | Predates gfx1151 support; obsolete [T]. |
| PyTorch | images `comfy-rocm:local`, `tts-rocm:local` (base `rocm/pytorch:rocm7.2.4…2.9.1`) | 2.9.1 + ROCm 7.2.4, Python 3.12 | yes [M] | `torch.cuda.is_available()=True`; 91.6 GiB device memory. AOTriton SDPA is experimental (`TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1`). No flash-attn. |
| ComfyUI | existing checkout (other local project, path omitted) | 0.46.0, commit a2103ae; KJNodes, VideoHelperSuite, WanVideoWrapper | yes [M] | Mounted read-only; outputs redirected to scratch. |
| MIOpen (inside PyTorch) | same images | ROCm 7.2.4 | yes, but slow by default [M] | Default find mode searches kernels for each new conv shape (§6). |
| CTranslate2 / faster-whisper | `tts-rocm:local` | 4.9.1 / 1.2.1 | **CPU only** [M] | CTranslate2 has no ROCm backend. |
| Vulkan | host Mesa 25.2.8 RADV ICD | — | driver present; no Vulkan llama.cpp build | Not benchmarked; comparison proposed (§9). |
| VA-API | host Mesa 25.2.8 | H.264/HEVC/AV1/VP9 encode | yes [M] | See §7. |
| NPU (XDNA 2) | kernel driver only | — | **no user-space runtime** (no XRT / Ryzen AI SW) | Unused. |
| Host ROCm / CUDA | — | — | not installed | By design: GPU stacks are containerised. |

### Models present (selection; full list in `results/inventory.md`)

- **LLM GGUF (338 GiB, 20 files):** Llama-3.2-3B, gpt-oss-20b, Qwen3-30B-A3B-Instruct-2507, Qwen3.6-27B,
  Qwen3.6-35B-A3B, Qwen3.8-27B (Q4/Q6), Qwen3-Next-80B-A3B-Thinking, Qwen3.8-Flash-Next (IQ3_XXS, 76 GiB,
  3 shards), Gemma-4-26B-A4B (2 quants), Gemma-4-31B, GLM-4.7-Flash, plus embedding models (nomic-embed-text
  v1.5, gte-small).
  *Excluded from benchmarking and from any proposed child-content workflow:* fine-tunes marketed as
  uncensored (Dolphin-Mistral-24B-Venice-Edition, Qwen3.8-27B-Uncensored). Also excluded is Muse-Glimmer-30B:
  its provenance is unknown and it declares a custom architecture tag (`muse-glimmer`). *Not run:* Qwen3.8-Flash-Next. At 76 GiB plus KV cache it would
  only fit after stopping the permanent 25 GiB llama-server, which this study must not do.
- **Image / video (ComfyUI, 58 GiB):** Qwen-Image-Edit-2511 fp8 + Lightning 4-step LoRA + Qwen2.5-VL-7B
  text encoder; Wan2.1 I2V 14B 480p fp8 + lightx2v 4-step LoRA + UMT5-XXL encoder + CLIP-vision-H; Wan2.1
  InfiniteTalk (audio-driven talking head, not benchmarked). No upscalers, ControlNets or SDXL/Flux checkpoints.
- **Speech:** Qwen3-TTS-12Hz-1.7B-Base (+ tokenizer), VoxCPM2 (no ready runtime in the images), F5-TTS
  package (no weights), OmniVoice package (no weights), faster-whisper-large-v3-turbo, whisper-small
  (config/tokenizer only, **no weights**), speaker-verification ECAPA, HuBERT, BigVGAN.
- **Vision helpers in the HF cache:** SAM 2.1 / SAM 3, Grounding-DINO, BiRefNet (background removal),
  DINOv3, TRELLIS / TRELLIS.2 (image-to-3D). Present but not benchmarked in this issue.

### Content tools on the host

ffmpeg 6.1.1 (x264, x265, SVT-AV1, Opus, Vorbis, MP3, VA-API), GIMP 3.2.8 (snap), Inkscape 1.2.2,
ImageMagick 6.9, Node 20, Python 3.12 (numpy and Pillow only), Docker 29.10.
**Not present:** Blender, Godot, Krita, any DAW (Ardour/LMMS/Audacity), MuseScore, FluidSynth, sox (host),
espeak/Piper, Rive/Spine.

## 4. LLM inference [M]

Method: `scripts/bench_llm.sh`. We used **llama-bench** (b8651: pp512, tg128 at context depth 0 and 4096,
3 repetitions) where the build can load the model. Otherwise we used **llama-server** (newer build) with
`common/llama_server_bench.py` (greedy, `ignore_eos`, 3 repetitions). All layers run on the GPU (`-ngl 99`)
with flash attention. Qwen3-30B-A3B was measured both ways as a cross-check: generation 56.8 vs 58.5 tok/s,
prompt processing 1010 vs 979 tok/s, which agree within noise.

| Model | Type | Method | pp512 tok/s | tg128 tok/s | tg @4k ctx | Peak GPU mem Δ GiB |
|---|---|---|---:|---:|---:|---:|
| Llama-3.2-3B Q4_K_M | dense 3B | bench | 2391 | 70.9 | 54.9 | 2.9 |
| gpt-oss-20b Q4_K_M | MoE | bench | 491 | **66.1** | 64.6 | 11.2 |
| Qwen3-30B-A3B-2507 Q4_K_M | MoE 3B active | bench | 1010 | **56.8** | 50.5 | 18.1 |
| Gemma-4-26B-A4B QAT Q4_K_XL | MoE 4B active | bench | 443 | 52.3 | 45.3 | 14.4 |
| Qwen3.6-35B-A3B Q4_K_M | MoE 3B active | server | 846 | 43.2 | 43.7 | 20.7 |
| Qwen3-Next-80B-A3B Q4_K_M | MoE 3B active | server | 867 | 42.9 | 41.4 | 45.7 |
| GLM-4.7-Flash Q6_K | MoE 3B active | bench | 567 ± 98 | 38.2 | 37.2 | 23.7 |
| Qwen3.8-27B Q4_K_M | dense 27B | server | 192 | 12.0 | 11.8 | 15.5 |
| Qwen3.6-27B Q4_K_M | dense 27B | server | 331 | 11.8 | 11.6 | 16.4 |
| Gemma-4-31B Q4_K_M | dense 31B | bench | 275 | 9.8 | 9.0 | 19.5 |
| Qwen3-Next-80B-A3B Q4_K_M | — | bench (b8651) | **hang** | — | — | 45.4 |

Full table with standard deviations, power and temperature: [`results/llm/SUMMARY.md`](results/llm/SUMMARY.md)
(regenerate with `common/summarize_llm.py`).

**Interpretation.** Token generation is limited by memory bandwidth. Dividing ~256 GB/s **[T]** by the
weight bytes read per token gives a theoretical ceiling. The dense 27–31B models reach **70–78%** of that
ceiling: Gemma-4-31B 9.8 vs ~13.9 tok/s, Qwen3.6-27B 11.8 vs ~15.2. Llama-3B reaches ~56%, because fixed
per-token overhead matters more for small models. MoE models read only their active experts, which is why
an 80B MoE generates ~4× faster than a 27B dense model. **Prompt processing** is compute-bound and much
lower than on a discrete GPU of the same price class **[T]**. This matters for long-context work, such as
summarising sources or reviewing whole curricula: a 30k-token prompt takes ~30 s at ~1000 tok/s.

**Memory headroom.** With the permanent 25 GiB server loaded, 66–68 GiB of GTT remains. That fits any
single model here except Qwen3.8-Flash-Next (76 GiB). Running two large models at once, or an LLM next to
ComfyUI, requires checking the sum against the 91.6 GiB GTT limit.

## 5. Illustration and animation [M]

Method: `scripts/bench_comfy.py` (driven by `bench_media.sh image|video`). Each stage starts a throw-away
ComfyUI container with read-only model mounts. The input is a synthetic flat-colour pond layout drawn by
the script, so no third-party art is used. Timings are ComfyUI's own `execution_start` → `execution_success`.

| Workflow | Model stack | Output | First run (incl. load) | Warm per item | Peak GPU mem Δ | Avg / max W |
|---|---|---|---:|---:|---:|---:|
| Sketch → illustration | Qwen-Image-Edit-2511 fp8 + Lightning 4-step, Qwen2.5-VL-7B fp8 encoder | 1024×1024 PNG | 113 s | **45.3 s** (45.3 / 44.5 / 46.1) | 34.7 GiB | 98 / 129 |
| Illustration → animated clip | Wan2.1 I2V 14B 480p fp8 + lightx2v 4-step, UMT5-XXL fp8 | 832×480, 33 frames @16 fps (2.06 s) | 238 s | **205 s** | 33.3 GiB | 96 / 130 |

ComfyUI startup is 8 s. Throughput is therefore about 80 illustrations per hour, or about 17 two-second
clips per hour, when nothing else uses the GPU.
Qualitative check (one sample each, not a quality study): the illustration keeps the sketch's composition
(pond, lily pad, frog, reeds) and the requested watercolour picture-book style. The clip keeps the style
consistent across frames, and the frog blinks as prompted. See
[`results/image/samples/`](results/image/samples/). These images are AI-generated test outputs, not
reviewed project art.

## 6. Speech [M]

Method: `scripts/bench_tts.py` inside `tts-rocm:local` (driven by `bench_media.sh tts`). TTS uses
Qwen3-TTS-12Hz-1.7B-Base in bf16 on the GPU, ICL voice-clone mode. The reference voice is the public demo
clip bundled inside the `f5-tts` package. No personal voice data was used. The script synthesises 4
original pond-narration lines (2 English, 2 Russian), 2 takes each. ASR transcribes every take back and
compares it with the input text (WER/CER) as an automatic intelligibility proxy.

**TTS (Qwen3-TTS 1.7B, GPU).** Real-time factor (RTF) = synthesis time ÷ audio duration; below 1 is
faster than real time.

| Variant | MIOpen settings | RTF per take (8 takes) | Typical time for 6–9 s of speech | Result file |
|---|---|---|---:|---|
| default | defaults, no persistent cache (container is `--rm`) | 14.7–16.9 (one outlier 2.3) | 104–132 s | `tts_asr.default.measure.json.log` |
| fastfind, empty cache | `MIOPEN_FIND_MODE=FAST` + user DB on a scratch volume | 1.84–1.91 | 11–16 s | `tts_asr.fastfind-coldcache.json` |
| fastfind, warm cache | same, second run | **1.84–1.90** | 11–16 s | `tts_asr.fastfind.json` |

Model load takes 2.1 s, building the voice-clone prompt 1.7–3.2 s, and peak PyTorch allocation is 4.7 GiB
(+5.6 GiB GTT). With default settings, MIOpen runs an exhaustive kernel search for every new convolution
shape in the audio codec decoder, and every new output length is a new shape. The log shows hundreds of
`GemmFwdRest` workspace warnings. `MIOPEN_FIND_MODE=FAST` removes almost all of that cost; the persistent
cache adds nothing measurable on top. The remaining RTF of ~1.9 comes from autoregressive token generation
in eager PyTorch (no flash-attn, no compiled decoding). This is fine for offline batch narration, roughly
30 minutes of compute per 15 minutes of audio, but not for live speech.

Synthesised audio is not committed: it is a clone of a third-party demo voice and serves only as test data.

**ASR (round-trip check).**

| Engine | Device | Load | Per clip (6–9 s) | RTF | WER / CER over 8 takes (en + ru) |
|---|---|---:|---:|---:|---|
| faster-whisper large-v3-turbo int8 | CPU, 16 threads | 0.8 s | 1.4 s | 0.16–0.25 | **0.00 / 0.00** on all 8 |
| transformers whisper-small fp16 | ROCm GPU | — | — | — | **not run**: the local cache entry has only config/tokenizer files, no weights |

Every synthesised take was transcribed back exactly, in English and in Russian. That confirms the TTS
output is intelligible and that the round trip works as an automatic gate. It says nothing about prosody
or child-appropriateness, which still need a human listener.

Compatibility issues found in the existing `tts-rocm:local` image **[M]**:
1. MIOpen default find mode makes TTS ~8× slower (above); fix with the `MIOPEN_FIND_MODE=FAST` env var.
2. faster-whisper 1.2.1 cannot decode files with the image's PyAV (`av.open() got an unexpected keyword
   argument 'metadata_errors'`). Workaround: decode with soundfile/librosa and pass arrays (done in the script).
3. CTranslate2 has no ROCm backend, so Whisper via faster-whisper runs only on the CPU. It is still
   4–6× faster than real time.

## 7. Audio / video processing [M]

Host ffmpeg 6.1.1 (`bench_media.sh ffmpeg`). Video test: 60 s of synthetic 1080p30 `testsrc2` (1800
frames). This synthetic content compresses far more easily than real animation, so read the numbers as
relative speeds between encoders, not absolute ones.

| Task | Encoder | Wall time | Speed | Output size | Avg package W |
|---|---|---:|---:|---:|---:|
| H.264 | libx264 `medium` CRF 20 (CPU) | 4.8 s | 372 fps | 63.6 MB | 112 |
| AV1 | libsvtav1 preset 8 CRF 32 (CPU) | 15.1 s | 119 fps | 47.1 MB | 116 |
| H.264 | `h264_vaapi` QP 20 (GPU VCN) | 4.2 s | 426 fps | 87.1 MB | 62 |
| HEVC | `hevc_vaapi` QP 22 (GPU VCN) | 2.5 s | 717 fps | 91.4 MB | 63 |
| Loudness | `loudnorm` EBU R128, 60 s 48 kHz tone | 0.44 s | 136× real time | — | 54 |

The hardware encoders run at about half the package power and leave the CPU free. At these fixed QP
settings they produce larger files than the CPU encoders; quality was not compared. For final app assets,
CPU AV1/H.264 is fast enough. VA-API suits previews and bulk transcoding, and the GPU is free while it runs.

**Music:** there is no music-generation model and no music tool (DAW, notation, synth or soundfont player)
on the machine, so nothing could be measured. See §9.

## 8. Limitations and caveats

- **Shared machine.** A llama-server (Qwen3-30B-A3B, 25 GiB GTT) and many unrelated containers ran
  throughout. The server was idle (no requests in the logs; GPU busy 1–2% before each run), but any request
  to it during a run would have taken GPU time. Peak-memory numbers are deltas over a baseline of ~25 GiB.
- **Unified-memory accounting.** GTT use and the drop in host `MemAvailable` count overlapping bytes
  (page cache plus GPU mappings of the same RAM), so they must not be added together. Host deltas also
  include the page cache filled while reading model files.
- **Power and thermals.** `power1_average` is APU package power (CPU + GPU + SoC), not GPU-only. Runs hit
  the ~129 W limit and 88–91 °C, so sustained batch jobs may throttle more than these short runs did. The
  first LLM runs had no cool-down between models, so their "idle" baseline power (50–74 W) is inflated. The
  script now waits 20 s between models.
- **Small samples.** 3 repetitions for LLMs, 3 warm images, 1 warm video clip, 8 TTS takes. Numbers
  are throughput indications, not quality evaluations. Output quality was spot-checked, not measured.
- **Two llama.cpp builds.** llama-bench (b8651) and server (Nov 2026 build) numbers are comparable for
  Qwen3-30B-A3B (cross-checked), but newer kernels may change other models. A newer `llama-bench` build was
  not available without building one.
- **Cold-cache effects.** Model files (338 GiB) exceed the page cache, so "first run" numbers include
  NVMe reads and vary with the cache state.
- **Licences not audited.** Each model's licence and acceptable-use terms must be checked before outputs
  ship in the product. The same applies to voice cloning: it needs written consent from the voice owner.
- **Not covered:** Windows / RTX 4060 machine (separate platform directory, pending), NPU, Vulkan,
  embeddings, vision helpers (SAM, BiRefNet, TRELLIS), InfiniteTalk, VoxCPM2.

## 9. Proposed workflows and additional tools (after the inventory)

These are proposals, not decisions. Every AI output stays a *draft*: per ARCHITECTURE and PRINCIPLES,
human review, provenance and the facts-versus-fiction separation apply before anything reaches a child.

### Workflows possible today with existing assets

1. **Text drafting (narration, parent guidance, activity variants).** Use Qwen3-30B-A3B or Qwen3.6-35B-A3B
   through the existing llama-server (~45–57 tok/s, so a 500-token draft takes about 10 s), and a dense 27B
   model (~12 tok/s) for slower second-pass critique. The LLM is never the source of scientific facts.
   Embedding models (present) can de-duplicate and search drafts.
2. **Illustration.** A human draws a rough layout sketch; Qwen-Image-Edit turns it into a styled
   illustration (~45 s each); a human selects and retouches it in GIMP/Inkscape. Log the prompt, seed,
   model file hashes and LoRA for every asset (provenance requirement in CONTRIBUTOR_TRUST).
3. **Animation.** Interactive runtime animation for the pond prototype (tap the frog, drag objects) must
   be rig- or sprite-based (Rive/Spine/PixiJS) for interactivity, offline use and low-end devices.
   Generated video (Wan2.1, ~205 s per 2 s clip) fits *concept previews, ambient background loops and
   motion reference* for animators. It is not a runtime asset pipeline.
4. **Narration audio.** Qwen3-TTS with a consented voice actor's reference clip (consent recorded), run
   with `MIOPEN_FIND_MODE=FAST`. An automatic ASR round-trip check rejects
   takes with high WER/CER, then a human listens. Finally ffmpeg loudness-normalises (EBU R128 / −16 LUFS)
   and encodes to Opus/AAC.
5. **Audio QA.** faster-whisper on the CPU can transcribe and verify all narration offline (§6).

### Additional tools to consider (not installed; each needs owner approval)

| Need | Candidate(s) | Why / what to measure first |
|---|---|---|
| Music & sound effects | human composer + MuseScore / LMMS / Ardour; FluidSynth with a CC0/permissive soundfont; evaluate a local music model (e.g. ACE-Step, Stable Audio Open, MusicGen) only after a licence review | No music capability today. Children's content needs clean, licence-clear audio. |
| LLM backend comparison | a newer llama.cpp image that includes `llama-bench`, built with both ROCm and **Vulkan (RADV)** backends | One build for all architectures; Vulkan is often competitive on RDNA3.5 iGPUs (hypothesis, to measure). |
| Fast draft TTS | Piper or Kokoro (small, CPU) | Rapid iteration on scripts before final Qwen3-TTS takes. |
| Audio cleanup | sox, ffmpeg-normalize, DeepFilterNet | Repeatable loudness and noise processing for recorded voice. |
| 2D animation authoring | Rive or Spine (license cost) vs open tools (Godot, Blender Grease Pencil, Synfig) | Must match the runtime choice in Issue #2. |
| Image upscaling | an upscaler model for ComfyUI (e.g. Real-ESRGAN family, licence check) | Tablet-resolution assets from 1024² generations. |
| Host monitoring | `amd-smi` (ROCm host tools) or `nvtop` | Better per-process GPU memory than sysfs totals. |
| Disk health | `nvme-cli` or `smartmontools` | Track the wear of the low-endurance `/data` drive. Space itself is no longer a constraint: 508 + 564 GiB free (§2.1). New weights go to `/data`. |
| NPU | AMD XRT + Ryzen AI SW (Linux support is still maturing) | Low-power always-on tasks (ASR, small models); measure before relying on it. |

## 10. Reproducing

All commands run from the repository root. Nothing is pulled from the network: the images must already
exist locally. Override any default with the environment variables in `scripts/env.sh`.

```bash
# Inventory (read-only)
python3 research/infrastructure/common/inventory_linux.py --models ~/models \
  --comfy "$COMFY_DIR" --hf ~/.cache/huggingface "$HF_DIR" > research/infrastructure/platforms/strix-halo-ubuntu/results/inventory.md

# LLMs: default list (~25 min), or selected files; MODE=server uses the newer llama.cpp server image
research/infrastructure/platforms/strix-halo-ubuntu/scripts/bench_llm.sh
MODE=server research/infrastructure/platforms/strix-halo-ubuntu/scripts/bench_llm.sh Qwen3-Next-80B-A3B-Thinking-Q4_K_M.gguf
python3 research/infrastructure/common/summarize_llm.py research/infrastructure/platforms/strix-halo-ubuntu/results/llm

# Illustration, animation, speech (both TTS variants), ffmpeg
export COMFY_DIR=/path/to/ComfyUI HF_DIR=/path/to/hf-cache WORK=/path/to/scratch
research/infrastructure/platforms/strix-halo-ubuntu/scripts/bench_media.sh image video
TTS_VARIANT=default  research/infrastructure/platforms/strix-halo-ubuntu/scripts/bench_media.sh tts
TTS_VARIANT=fastfind research/infrastructure/platforms/strix-halo-ubuntu/scripts/bench_media.sh tts
research/infrastructure/platforms/strix-halo-ubuntu/scripts/bench_media.sh ffmpeg

# Checks (privacy, schema, script syntax)
python3 research/infrastructure/common/check_results.py research/infrastructure/platforms/strix-halo-ubuntu
```

Container image IDs used for each result set are recorded in `results/*/images.txt`.
