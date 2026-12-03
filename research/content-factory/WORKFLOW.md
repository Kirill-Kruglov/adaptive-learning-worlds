# Local generation and review workflow

## Reproduce the generated study

From the repository root, point `$python` to an already installed interpreter with Pillow. The Windows run used Python 3.12.9, Pillow 11.0.0, libwebp 1.4.0 and zlib 1.3.1. Matching builds can reproduce the bytes. Other library builds may encode the same pixels differently.

~~~powershell
$python = 'path\to\existing-python.exe'
$study = 'research/content-factory'
& $python -B "$study/scripts/build_sample.py" --out "$study/samples"
& $python -B "$study/scripts/build_sample.py" --check "$study/samples"
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,duration "$study/samples/water-cue.wav"
~~~

The generator draws original curves at double resolution, downsamples, trims sprites, extrudes atlas borders, and exports an assembled review-only preview. A fixed seed controls paper marks and synthesized water noise. Checks reconstruct sprite crops from the atlas, inspect alpha, verify padded regions and shared frog anchors, count preview frames and verify PCM bounds. The `--check` run regenerates all artifacts in a temporary directory and compares them byte-for-byte, including the manifest. PNG plates and the atlas are delivery candidates pending review. The contact sheet and motion study are reviewer outputs.

The Windows check reproduced all nine generated files, validated both manifests and confirmed their SHA-256 references. The existing PixiJS 8.23.0 spritesheet parser accepted the seven frame definitions and their shared frog pivot using a size-only texture source. This exercised metadata parsing. Texture upload and rendering remain device checks. FFmpeg 9.0.2 encoded the 0.480 s sample into a 2,710-byte mono Opus file in scratch and decoded it successfully. The committed sample remains PCM. Codec support and sound levels in the interactive player need a device check.

## Proposed production steps

1. **Establish masters.** Approve the shoreline, actor anchors, foreground masks and the day palette. Maintain one frog model sheet with silhouette, face and patterned markings, two or three in-between key poses and a common ground pivot. Layered masters should remain editable, with source hashes and AI-assisted contributions recorded.
2. **Build the variants.** Paint day, then regrade the same geography for night. Draw the underwater view around the same surface landmark. Keep movable features out of the background plates. Optionally use a local model to suggest paint treatments before a human redraw or a reviewed derivative is prepared.
3. **Animate independently.** Animate frog poses and world coordinates, reed pivot motion and any fish tail frames separately. Keep ripple semantics under the runtime's reviewed behavior. Evaluate a rig when reusable parts have a clear advantage over a small pose set. Full-scene generated clips can serve as storyboards for timing. Interactive assets need stable pivots, silhouettes, controlled motion and alpha masks.
4. **Export a review bundle.** Use straight-alpha sprites, lossless masks, canonical pivots and trim offsets. Regenerate the atlas from masters with padding and edge extrusion. Check edges on day, night and underwater colors at 1× and higher DPR. Bundle only approved variants and cues for offline delivery. [PixiJS spritesheet fields](https://pixijs.download/release/docs/assets.Spritesheet.html)
5. **Evaluate on hardware.** On the chosen physical phone and tablet floor, capture cold readiness, variant switch, memory pressure, frame intervals during overlapping interactions and touch-to-visible response. Inspect pixel readability and sample volume on speaker/headphones through the actual mix controls. Retain the connection between caption, motion setting, cue and modeled behavior.

## Existing local models · Proposed uses

The numbers below are Issue #4 infrastructure measurements. This study ran the authored reproducible path above. Candidate model or graph output, GPU time, seed portability and rights for a production derivative are separate validation work.

| Existing capability | Evidence | Proposed role and reproduction |
| --- | --- | --- |
| Windows RTX 4060 · Diffusers 0.33.1, Realistic Vision V4.0 noVAE + SD VAE | 2.657 s median at 512×512, FP16, 20 steps. 3,248 MiB PyTorch-reserved peak. [Windows report](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/blob/73d7eaa8bab2bbf8bceb810d666866d6936c7a2c/research/infrastructure/platforms/windows-rtx4060/REPORT.md) | Reproduce the published cached-snapshot benchmark with the referenced `model.py diffusion` command and seed 4. After rights clearance, try an original rough layout for concept thumbnails. Compare palette and shape consistency against the approved sheet before any redraw or asset adoption. |
| Ubuntu Strix Halo · existing ComfyUI/ROCm with Qwen-Image-Edit-2511, Lightning LoRA and local encoders | 45.3 s median warm at 1024×1024, four steps, 34.7 GiB reported peak GPU use. [Ubuntu report](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/blob/c8f80b6fc9c94665dc0947c0f7cf2825892f62d7/research/infrastructure/platforms/strix-halo-ubuntu/REPORT.md) | The documented `bench_media.sh image` path uses existing container images and read-only weights. Preserve its original benchmark inputs and run a separate approved experiment on an owned sketch. Export the exact graph to reproduce a candidate. |
| Ubuntu Strix Halo · Wan2.1 I2V 14B, four-step LoRA | One warm 832×480, 33-frame candidate took about 205 s. [Ubuntu report](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/blob/c8f80b6fc9c94665dc0947c0f7cf2825892f62d7/research/infrastructure/platforms/strix-halo-ubuntu/REPORT.md) | The `bench_media.sh video` stage depends on the image stage. Consider it for review-only motion concepts after rights checks. Check identity and timing manually, then author controlled isolated frames. |
| Existing offline OS speech and local TTS/ASR in the infrastructure reports | Windows System.Speech rendered benchmark PCM. The Ubuntu speech benchmark used a separately bundled reference voice with benchmark-only provenance. | Use a rights-cleared adult recording for the first narration. An installed stock voice can be considered for preview only after its terms and offline availability are checked. Leave the benchmark reference voice out of production. ASR may flag mismatches in a spoken take, with a human responsible for pronunciation, tone and final listening. |

For a concept experiment keep the layout and camera fixed and change one variable at a time. A candidate prompt is “Original matte picture-book pond. Preserve the shoreline and lily coordinates from the supplied sketch. Rounded sage hills, gently brushed teal water, small ochre accents. Clear silhouettes, sparse center, paper grain. Keep the character sheet's eye spacing and cheek markings.” Use owned outlines and masks. Prefer an isolated render from the same master over independently sampling each frame.

Keep a record of the exact prompt and exclusions, input and mask hashes, model and component revisions and file hashes, graph export, seed, scheduler/sampler, steps, guidance, resolution, precision, runtime and device. Record manual paint-over and export settings as a separate reproducible step. A seed is a rerun aid on a pinned stack. Different devices and runtimes may produce different outputs.

## Environmental audio and narration

Capture or source natural sounds as independent, short raw files. For original field audio, keep capture method, creator, rough context, species certainty and release status. Reject audible bystanders and incidental third-party media, remove location/device metadata before any redistribution, and keep the unprocessed master controlled separately from review exports. If a recording is sourced externally, log the exact item, creator, license page, retrieved revision, attribution and edits. An owner can evaluate CC0 or attributed material after verifying the uploader and rights for the recording. [CC0 deed](https://creativecommons.org/publicdomain/zero/1.0/) · [CC BY 4.0 deed](https://creativecommons.org/licenses/by/4.0/)

Use a consenting adult for narration, with written terms that specify recording, distribution and whether synthesis is permitted. The baseline proposal uses an original recording and no voice cloning. Store only a rights reference in the manifest. Keep raw takes and permissions access-controlled. Put script ID, language, transcript, pronunciation notes and cue purpose with the clip. Review natural frog audio for species and context if it carries a factual label.

For each cleared master, trim noise and fades by ear first. Create a mono PCM master and a compact derivative from it, keeping editions with and without the ambient bed mixable independently. These illustrative FFmpeg commands are for owner-cleared material. Assess actual loop seams and cue overlap on the device. Use loudness and true-peak analysis where the clip length supports it and check physical playback level separately.

~~~sh
ffmpeg -nostdin -i "$MASTER" -map_metadata -1 -ac 1 -ar 48000 -c:a pcm_s16le clean.wav
ffmpeg -nostdin -i clean.wav -map_metadata -1 -c:a libopus -b:a 48k delivery.ogg
ffmpeg -nostdin -i delivery.ogg -af ebur128=peak=true -f null -
~~~

[FFmpeg audio filters](https://ffmpeg.org/ffmpeg-filters.html)

## Provenance and human approval

Before distribution, check exact rights for original inputs, model and derivative components, outputs and any voices. On the Windows concept route, the published cards list CreativeML Open RAIL-M for Realistic Vision and MIT for the VAE. A card label supplies provenance but does not clear every dependency, intended output or distribution path. Review the cached revisions and license text. The Ubuntu graph also needs rights review for its base weights, LoRA, encoder, VAE, custom nodes and resulting outputs. [Realistic Vision card](https://huggingface.co/SG161222/Realistic_Vision_V4.0_noVAE) · [SD VAE card](https://huggingface.co/stabilityai/sd-vae-ft-mse)

Attach review records to exact content hashes. The suggested order is technical and rights check, visual and scientific plausibility check where applicable, age/accessibility and sound check, then owner sign-off on the assembled coherent scene. Store reviewer role, decision, date, reviewed hash and known limitations. Keep a superseded-hash or withdrawal record. The repository's general licensing decision and asset release approvals remain pending. [Contributor trust](../../docs/CONTRIBUTOR_TRUST.md) · [Safety and privacy](../../docs/SAFETY_AND_PRIVACY.md)
