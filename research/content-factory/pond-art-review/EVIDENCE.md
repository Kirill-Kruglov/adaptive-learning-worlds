# Generation and review evidence

## Delivered masters

The two art packs use eight original outputs from the Codex built-in ImageGen tool. The [source log](imagegen-sources.json) contains each exact prompt, reference relationship, transparency request, source dimensions, filename, SHA-256 and measured tool-call wall time. The tool did not expose the backend model build, seed, inference-only time or memory usage. Tool wall time includes routing, service queueing and output transfer. The motion timings come from the preview code.

The A day scene was the composition master. Its reference-conditioned night edit held the willow, boulder and shore visibly in place. The same A day plate was the reference for the B style edit. B night used the B day reference and changed the lighting. Independent underwater generations kept the left root and right boulder as landmarks. Their surface line, rock outline and bottom terrain vary. A strictly registered cross-section would need a shared layout or mask. The contact sheet records the finished composition from the browser, with no manual alignment added to the captures.

One transparent sprite sheet per direction gave the frog poses a shared palette, three-quarter orientation, markings and silhouette. Limb foreshortening and some facial proportions still vary. By grouping the pose generations, using explicit eye/marking anchors, trimming each cell by hand-picked gutters and registering a fixed runtime pivot, the preview keeps the frog attached to the same lily pad when the image changes. A and B share one set of pivots and target locations. This comparison is an art QA observation from this batch. Two uncoupled prompts or the seed alone cannot establish reproducibility. Exact repeatability has been verified for the post-processing stage.

Pillow 10.2.0 resized the plates to 960×540 and exported lossy WebP at quality 90. The tool’s native alpha was preserved through sprite cropping, with low-alpha speckle removed by a fixed remapping curve and antialiased edges retained. Sprites were packed into 512×512 sheets and encoded as lossless WebP. The night grade changes only sprite RGB. The build validates frame bounds and transparent gutters and checks that the masks for day and night are identical. See [asset manifest](assets/manifest.json).

## Local Strix Halo experiment

The installed stack generated two reference edits of the earlier [PR #14 procedural day plate](../samples/plate-day.png). Both runs used seed `13013` and the existing infrastructure graph at 960×544. The sampler used Euler, simple scheduler, 4 steps, CFG 1.0 and denoise 1.0. The first run loaded the models. The second reused the warm server and the same seed. See the [lighting graph](local-study/lighting.graph.json), [style graph](local-study/style.graph.json), [raw measurements](local-study/results.json) and the owner bundle’s `strix-halo.webp`.

| Run | ComfyUI execution | Client wait | Host GTT first / sampled peak | Server RSS high-water |
| --- | ---: | ---: | ---: | ---: |
| Lighting · cold | 119.75 s | 120.38 s | 26.99 / 57.92 GiB | 21.87 GiB |
| Style · warm | 50.17 s | 51.09 s | 57.09 / 57.09 GiB | 21.87 GiB |

Execution time comes from ComfyUI history. Startup took 8.04 s. Host GTT was sampled at 0.5 s intervals and includes other processes. The server RSS high-water is cumulative since startup. GPU memory attributable solely to the job was unavailable. The cold/warm numbers describe these two prompts and timing conditions.

The lighting edit preserved the major horizontal contours but kept the bright disk and added a crescent, introduced side trees and modified the reflections. The style edit kept the hills, disk and cloud broadly in place but introduced reeds and trees and moved the water detail. The unchanged seed and reference were insufficient to lock all landmarks. The ImageGen edits were chosen for the runtime packs after visual comparison because they preserved the intended composition more closely. The comparison uses different references and tools and supports only this batch selection. Local candidates are included in the research sheet for inspection.

The local stack used the cached image `comfy-rocm:local` at image ID `sha256:b91a7ff5f4b01f8320d972eb737b020837128ca99e7522a41b84636aeb65d280`, ComfyUI 0.46.0 at `a2103ae69d98d8ef94c150f5a472b89775eed929`, and PyTorch `2.9.1+rocm7.2.4.git39497456`.

| Component loaded by ComfyUI | SHA-256 |
| --- | --- |
| `qwen_image_edit_2511_fp8mixed.safetensors` | `c9fdc158e46d3b61ef75f21ae866ca2fe808bf4a53643120d1c1e87c19280a4e` |
| `Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors` | `22226e8d05d354bb356627d428809f5afd7819399b077238a2b70a82883a904f` |
| `qwen_2.5_vl_7b_fp8_scaled.safetensors` | `cb5636d852a0ea6a9075ab1bef496c0db7aef13c02350571e388aea959c5c0b4` |
| `qwen_image_vae.safetensors` | `a70580f0213e67967ee9c95f05bb400e8fb08307e017a924bf3441223e023d1f` |

The [runner](tools/compare-local.py) reuses [the infrastructure graph](../../infrastructure/platforms/strix-halo-ubuntu/scripts/bench_comfy.py). It was run with a read-only checkout and model tree, a fresh scratch output directory and networking limited to loopback inside the container. On the configured host, set `POND_COMFY_DIR` to the existing checkout with the model tree available at `models/`. Run from repository root. The GTT sampler uses the Strix Halo device at `card1` on this machine and records null if the counter is unavailable.

```sh
pond_study=$(mktemp -d)
mkdir -p "$pond_study"/{input,output,temp,user}
cp research/content-factory/samples/plate-day.png "$pond_study/input/reference.png"
docker run --rm --pull never --network none --read-only --tmpfs /tmp:exec,size=2g \
  --shm-size=1g --device /dev/kfd --device /dev/dri --user "$(id -u):$(id -g)" \
  --group-add "$(getent group video | cut -d: -f3)" --group-add "$(getent group render | cut -d: -f3)" \
  -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -e TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1 \
  -v "$POND_COMFY_DIR:/comfy:ro" -v "$pond_study:/run_io" \
  -v "$PWD/research/infrastructure/platforms/strix-halo-ubuntu/scripts/bench_comfy.py:/runner/bench_comfy.py:ro" \
  -v "$PWD/research/content-factory/pond-art-review/tools/compare-local.py:/runner/compare-local.py:ro" \
  comfy-rocm:local python /runner/compare-local.py
```

## Verification

- Re-exported all ten runtime images and the manifest from the exact ImageGen originals. All hashes matched on Pillow 10.2.0 and libwebp 1.3.2.
- Chromium 145.0.7632.6 passed the A/B preview harness over HTTP and on the standalone file. It captured the three views per pack, saw crouch, jump, and landing in sequence, moved the leaf, changed packs underwater, and confirmed identical exported actions and payloads. It also exercised touch input, a canceled drag, 48 px frog target and reduced motion in a mobile viewport.
- The existing placeholder build and both Node test files passed. The Pixi/Phaser Playwright run passed 16 of 17 tests with software WebGL and the same Chromium. The D7 test expected the unseen Phaser navigation to reject while offline; Chromium returned a navigation response. The focused failure also occurred on a clean build of main at `a09aeab`, using a different local port. Issue #13 files were outside both placeholder builds.
- The release decision still requires owner selection, art and rights review, scientific review before species-level labels, and device testing of these packs. The optional pattern activities, educational evidence interpretation and natural recordings belong to the subsequent Alpha assembly. The current preview implements the art-comparison slice and uses the existing local JSON replay export.

## Rights and review status

Review material is derived from original prompts, generated references made for this issue and the repository’s procedural plate. OpenAI’s published terms describe output ownership between the parties and acknowledge possible output similarity. The applicable account terms, third-party rights and project publication license remain subject to owner review. [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/) · [OpenAI Services Agreement](https://openai.com/policies/services-agreement/)

Qwen and LightX2V identify Apache 2.0 on their upstream release pages. Review of the repackaged local variants and license obligations remains pending. The hashes identify the exact cached files used. The graphs and timings are in the PR, and the visual evidence is in the owner bundle. [Qwen model card](https://huggingface.co/Qwen/Qwen-Image-Edit-2511) · [LightX2V model card](https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning)

All ImageGen and Qwen output remains owner-review only. Original sound synthesis and the optional installed browser voice come from the existing runtime. There are no recorded voices, field samples, commercial characters, child inputs or analytics in the packs.
