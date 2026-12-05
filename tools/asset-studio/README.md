# Asset Studio worker

Standalone local backend for [Issue #25](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/25). Python 3.12, Pillow 10.2, FFmpeg and ffprobe 6.1 were used on Ubuntu. The Windows authoring app connects through the versioned HTTP contract. This package imports no Pond application or world state.

## Run and produce the local review bundle

From this directory with the tools already installed:

```sh
python3 -B -m asset_studio serve --port 8250
python3 -B -m asset_studio capabilities
python3 -B -m asset_studio.demo .studio/owner-samples
```

Start the worker and run the client commands in a second terminal. The demo creates a fresh destination and writes five original/corrected pairs, per-revision evidence, and a local runtime ZIP. It uses the original lantern drawing as an image reference, produces three poses from a shared robot profile, animates the actual pose images, synthesizes a confirmation chime, and uses a synthetic Flite stock reference to derive speech pacing. The stock-voice adapter reads timing from the reference WAV and transcript. It cannot condition timbre from that clip. The synthetic demonstration uses [Flite's permissive terms](https://github.com/festvox/flite/blob/master/COPYING); the worker records the source and keeps reference audio in private storage.

For model-backed examples, start an existing dedicated ComfyUI instance on loopback with the Qwen edit weights described in the [local benchmark](../../research/infrastructure/platforms/strix-halo-ubuntu/REPORT.md). Set the offline Qwen TTS cache root to the directory containing `hub/`. The worker checks the endpoint and weights on startup, and inspects the local ROCm image without pulling it.

```sh
STUDIO_COMFY_URL=http://127.0.0.1:18225 \
STUDIO_QWEN_HF=/path/to/existing/hf-cache \
STUDIO_QWEN_IMAGE=tts-rocm:local \
python3 -B -m asset_studio serve --port 8250
python3 -B -m asset_studio.demo .studio/model-samples --image comfy-qwen-edit --voice qwen-tts
```

The [Qwen speech model](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) uses the exact authorized WAV and transcript. The image adapter uses the supplied reference pixels in the Qwen image conditioning node with a four-step operator-pinned workflow. Off-host Comfy endpoints, models from untrusted locations, and adding backend executables through HTTP are outside this local worker. Stop the foreground worker with Ctrl+C. Generated bundles belong in the ignored `.studio/` directory.

## Capabilities in this slice

| Adapter | Operation and accepted inputs |
| --- | --- |
| `comfy-qwen-edit` | Reference-conditioned raster image editing. One PNG/JPEG/WebP. Requires the configured ComfyUI endpoint and local model components. |
| `pillow-art` | Pixel-based recoloring from one image, or transparent poses from a pinned character profile. Explicit parameters control the renderer. The prompt is provenance for this deterministic adapter. |
| `pose-animation` | Opaque MP4 built from 2–8 ordered transparent image keyframes. The animator uses the actual frames, not a video-generation model. |
| `procedural-foley` | Seeded sound synthesis with pitch and duration. Reference audio conditioning is unsupported. |
| `qwen-tts` | Reference-conditioned speech with one restricted WAV and pinned voice profile. Requires the existing ROCm container and cached Base snapshot. |
| `flite-pacing` | Installed Kal16 voice with pace estimated from a synthetic WAV and transcript. Restricted voice profile required. |
| `manual` | Create or replace a slot from imported general media. Imported video and audio can be packaged as manual assets. |

The infrastructure inventory includes Wan I2V weights and an existing benchmark workflow. Set `STUDIO_COMFY_MODEL_DIR` to the installed model root to see the local Wan inventory check. The capability list leaves Wan unavailable and accepts only pose images in the animation adapter. Video-clip conditioning, audio-conditioned Foley and voice style transfer are outside this slice.

## Operator CLI

```sh
python3 -B -m asset_studio import drawing.png --media image/png --license 'original, local review' --source 'local author'
python3 -B -m asset_studio profile profile.json
python3 -B -m asset_studio submit job.json
python3 -B -m asset_studio status JOB_ID
python3 -B -m asset_studio wait JOB_ID
python3 -B -m asset_studio cancel JOB_ID
python3 -B -m asset_studio revision REVISION_ID
python3 -B -m asset_studio review REVISION_ID approved --reviewer owner --note 'Approved for the intended export scope'
python3 -B -m asset_studio export REVISION_ID --out reviewed.zip
python3 -B -m unittest discover -s tests -v
```

The CLI and GUI bridge use the [same contract](API.md). Local imports and outputs are limited to 24 MiB each and clips to 120 seconds. Keep distinct Studio roots for distinct operators. This first slice has one Ubuntu worker process per local root and a single generation slot. The service is bound to loopback with an explicit optional browser-origin allowlist. The local OS user is the access boundary. No remote hosting or credentials are required.

## Storage and packaging

Each job appears immediately, emits progress, and terminates with a revision or an explicit cancellation/failure. A restarted worker marks interrupted jobs failed. A targeted correction creates a child revision and shares unchanged slot records and hashes. Filesystem storage uses atomic records and content-addressed blobs. Voice reference bytes live in a distinct private partition. The Windows UI can compare masters and derivatives without raw voice references.

Reviewed export consists of a versioned manifest plus hashed runtime derivatives. Runtime image assets preserve alpha in lossless WebP. Sound and speech use mono Opus at 48 kHz. Video uses opaque H.264 MP4. Normalize and package again when changing the tool version if byte-level reproducibility matters. Packaging exact reviewed revision IDs twice produces the same ZIP bytes. Approval attaches to a revision hash and scope carried by the rights and review notes. Demo approvals are local technical checks, with publication still pending.

[Architecture decisions and review limits](DESIGN.md) · [Demo measurements](EVIDENCE.md)
