# Issue #25 owner-review evidence

Adult owner review, Ubuntu/Strix Halo, 2026-12-05. Tests and generated media used the installed tools. The source-only PR carries the workflow, rights basis and measurements. View the media under the ignored local demo directory. The containing repository is public.

## Production run

Each row used two worker jobs and retains both immutable revisions. Wall time includes generation and derivative encoding but excludes queue wait. The image run started with a fresh Comfy model load. Other figures are single demonstrations rather than aggregate benchmarks.

| Example | Production and targeted change | Original / correction wall time |
| --- | --- | ---: |
| Lantern | Conditioned Qwen image edit on an original reference drawing. The correction used the rendered lantern as its reference and changed the teal glaze to terracotta. The handle, frame, lamp and composition stayed visibly aligned in this pair. | 105.443 s / 53.425 s |
| Round Bot | One 320×320 rig produced rest, reach and jump PNGs with a shared (160, 280) anchor. The correction raised the reach arm. Rest and jump retained their exact master and derivative hashes. | 0.436 s / 0.150 s |
| Animation | Four ordered pose images gave a 384×384, 16 fps, 24-frame MP4. The correction kept the same pose images, reduced vertical lift and extended the shot to 32 frames. | 0.595 s / 0.683 s |
| Chime | Original seeded Foley, 560 Hz / 650 ms. Correction changed it to 390 Hz / 420 ms with the seed fixed. | 0.216 s / 0.208 s |
| Speech | Qwen generated new speech conditioned on a locally generated CMU Kal16 stock synthetic WAV and its transcript. The second take shortened the instruction while retaining the same pinned voice profile and reference hash. | 27.663 s / 19.358 s |

The image graph used ComfyUI 0.46.0, Qwen-Image-Edit-2511 FP8, the four-step Lightning LoRA, local Qwen VL encoder and Qwen Image VAE at 512×512 with seed 29. The scene edit prompts preserve the handle, centered lamp, composition and lighting. Each revision record contains the effective prompt and normalized graph hash. Terms for the different image model components and publication rights remain pending review.

The speech model used Qwen3-TTS-12Hz-1.7B-Base snapshot `fd4b254389122332181a7c3db7f27e918eec64e3`, qwen-tts 0.1.1, Torch 2.9.1 ROCm 7.2.4, and seed 19. GPU PyTorch peak allocated memory was 4.46 GiB in both takes. The model's measured synthesis segment took 10.738 s and 9.934 s, with 2.48 s and 2.56 s resulting WAV durations. The reference is a synthetic rendering of original text using the [Flite stock engine and voice](https://github.com/festvox/flite/blob/master/COPYING). The [Qwen model card](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) lists Apache-2.0. Model terms and technical packaging checks leave publication approval to the owner.

An offline faster-whisper-large-v3-turbo CPU pass, using PCM decoding and 16 kHz resampling, transcribed both takes as written:

- “Place the lantern here and listen for the chime.”
- “Set down the lantern. Listen for the chime.”

ASR checks text content for these two samples. Owner listening is the review gate for voice character, artifacts and appropriateness. The GPU reference-style commit logs per-job seeds, refs and output hashes but samples do not establish cross-host byte determinism. Per-job image GPU memory was unavailable in this run. The previous [infrastructure measurements](../../research/infrastructure/platforms/strix-halo-ubuntu/REPORT.md) used different image settings.

## Reproducibility and review

- The demo downloads and checks every master and runtime derivative against its recorded SHA-256, verifies child/parent links, and compares untouched slots byte-for-byte.
- The runtime ZIP builds twice with the same bytes when revision order is reversed. The executed archive was 192,435 bytes, SHA-256 `d3a8c1aafdb0c923a538a8cf5a7eb6eafb0611b7c5694e16a51eb4fedf54e0e4`.
- Unit and HTTP contract checks cover unsupported reference rejection, queue and running cancellation, explicit backend failure, restricted voice input and media routing, profile versioning, manual target replacement, immutable ancestry, package hashes, approval withdrawal and a repeatable Opus derivative.
- Live Windows UI integration depends on its separate authoring service. The loopback contract test exercises the confirmed Windows field names. Owner usability, cross-host transport, alpha video portability and publication approval remain pending.
