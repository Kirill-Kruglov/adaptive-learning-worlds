# Local compute research

This inventory supports the Pond and Adaptive Lab prototypes. AI workflows here are for offline authoring with synthetic fixtures and adult review. The interactive runtime consumes approved assets and bounded behaviors. See the [MVP specification](../../docs/MVP_SPEC.md), [safety and privacy requirements](../../docs/SAFETY_AND_PRIVACY.md), [content provenance](../../docs/CONTRIBUTOR_TRUST.md), and [Issue #4](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/4).

| Hardware platform | Evidence |
| --- | --- |
| [Windows RTX 4060 laptop](windows-rtx4060/README.md) | Local inventory and CUDA, CPU, NVENC and audio measurements |
| [Ubuntu Strix Halo](ubuntu-strix-halo/README.md) | Issue-specified target and reproduction procedure. Host access and measurements pending |

## Benchmark conventions

- Run workloads serially. Record the power mode if known, available memory immediately before testing, model revision and precision, library build and backend, and the device that actually ran the workload.
- The model script reports a model-load time, one warm-up, three timed repeats by default, and peak memory across the process. It synchronizes CUDA or HIP around timing. PyTorch allocated and reserved peaks describe its allocator. Host working set is a separate metric, so on unified memory the numbers should be reported independently.
- FFmpeg reports elapsed time and process maximum resident memory for each trial. The optional NVIDIA sampling uses device-wide VRAM at roughly 100 ms plus query time. It includes background graphics activity and can miss short peaks.
- Use local paths and files you already have. The scripts generate their own inputs and emit metrics. Publish sanitized results with model identifiers, dependency versions, commands and settings. Keep caches, model weights, absolute personal paths, generated media and learner data out of the PR.

## Local content workflows

These proposals follow the Windows inventory. Tool adoption and any installation or model download require approval.

| Workload | First production trial | What to measure or review |
| --- | --- | --- |
| LLM inference | Evaluate a quantized instruct GGUF in [llama.cpp](https://github.com/ggml-org/llama.cpp) once a local model and runner are available. Draft short Pond narration and candidate Adaptive Lab prompts against reviewed learning objectives. Start with a small model on Windows and try longer contexts on Strix Halo after confirming available memory and backend. | Prompt processing and generation tokens/s separately, first-token latency, peak memory and actual offload, then adult review of facts, age suitability and structure. |
| Illustration | Use the measured local SD 1.x Diffusers path for a 512 px Pond concept. Ask an artist to review and assemble separate water, reeds, frog and fish layers. Pilot the existing ComfyUI assets only once the editor runtime and workflow dependencies are confirmed. | Seconds per image and per batch, peak memory, silhouette and touch readability, layer consistency, source rights and provenance. |
| Animation | Animate reviewed sprite layers in the prototype scene graph for taps, drag and day/night. A frame or sprite export can be assembled with the existing FFmpeg for preview. Consider a short Wan draft on Strix Halo only after verifying the encoder, VAE, precision and memory headroom. | Frame time on the target tablet and clip generation time on the authoring host. Benchmark generation and encoding separately. |
| Narration | Use the measured Windows desktop voice for placeholder narration, or evaluate [Piper](https://github.com/OHF-Voice/piper1-gpl) with an approved local voice and language. Use scripted lines, local WAV export and adult listening review. | Audio duration per wall second, peak host memory, pronunciation, pacing, intelligibility and voice license. |
| Music | Prototype short original note patterns with procedural tones for rhythm and sequence, then consider [LMMS](https://docs.lmms.io/user-manual/) for edited loop and stem exports. | Loop seam, playback headroom, listening level and timing between interaction and playback. |
| Audio processing | Use FFmpeg/ffprobe to trim and fade reviewed WAVs, inspect loudness and clipping, and encode compact delivery copies. Include a reviewed source for the Pond frog sound and an audio toggle in the experience. | Output duration, encode speed, decoded loudness and peaks, loop seams and playback on the target device. [FFmpeg documentation](https://ffmpeg.org/ffmpeg.html) |

Pin the source and model revision, input or prompt, seed and graph settings where applicable, output hash, rights and reviewer decision for each candidate asset. Keep scientific explanation and fictional narration separately reviewable.
