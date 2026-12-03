# Living Pond art review

Owner review for [Issue #13](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/13). A is a watercolor naturalist illustration. B uses saturated painted light, a more expressive frog silhouette and wider animation arcs. Both use the same interaction targets, local observation recorder and scene layout. Art and rights approval are pending.

The local review bundle includes the two complete art packs and the side-by-side scene, sprite and Strix Halo contact sheets. The public review PR carries the code, hashes, provenance and test evidence. The generated imagery is stored separately for the owner.

## Open the preview

Open the standalone `living-pond.html` from the owner bundle directly in a browser. It embeds the textures and the two A/B contact sheets. To compare the source preview, use the local checkout with the owner art files present. From the repository root, run the local preview on loopback.

```sh
python3 -m http.server 4313 --bind 127.0.0.1
```

Open [A · Illustrated encyclopedia](http://127.0.0.1:4313/research/content-factory/pond-art-review/?pack=a) or [B · Expressive game art](http://127.0.0.1:4313/research/content-factory/pond-art-review/?pack=b). The pack switch keeps the leaf position, view, sound, motion preference and current local observation session. Tap the frog or the water, drag the loose leaf, and switch between night and underwater. Tap the dragonfly or fish for a short movement. Use the caregiver panel to read the existing water model and story prompts or export the synthetic-session JSON.

To produce a standalone HTML file that opens directly from disk, use the dependency installation documented in the [Living World README](../../../prototypes/living-world/README.md), then run the exporter from the repository root. The exported file embeds the same preview code, textures and A/B contact sheets.

```sh
node research/content-factory/pond-art-review/tools/export-preview.mjs /tmp/living-pond.html
```

For the existing placeholder, run the original Living World entry point and use its Pixi and Phaser URLs in the [Living World README](../../../prototypes/living-world/README.md). The preview lives entirely under Content Factory research. Only the reviewed placeholder is included in the normal prototype build. Keep these art packs and exported HTML in adult owner review.

## Art and interaction

- Each pack has three 960×540 plates and two 512×512 RGBA atlases. Canvas compositing places the opaque plate behind ripples and interactive objects, then draws near reeds or underwater weeds in a foreground pass. The surface uses separate lily pad, leaf, frog and dragonfly frames. The underwater view uses separate fish and plants.
- All four frog frames use the same atlas-local pivot, `(80, 104)`, placed at World `(568, 333)` at ground contact. The crouch, jump and landing fit inside the original 420 ms frog feedback window. Reduced motion keeps the rest image and adds a static ring. The tested inputs use the prototype’s hit geometry and separate observable actions.
- Camera changes and fish or dragonfly reactions are local preview presentation. Existing observations cover frog/water taps, leaf movement and light/sound toggles. The preview uses the existing synthetic water/frog cues and the browser’s optional locally installed English voice. Play and recording work without any voice. Audio is a placeholder and the art has no species-level labels.
- Each pack uses about 606 KiB (A) or 633 KiB (B) on disk. The five textures per loaded pack represent 7.93 MiB at 4 bytes per pixel before browser overhead. Both packs may stay decoded after switching. Those figures are calculations from the manifest, with browser memory and device-floor performance pending.

## Verify and rebuild

The browser harness runs the same test flow through both skins, checks the exact exported action and payload parity, and exercises touch, drag cancellation and reduced motion. Pass a local file URL to exercise the portable HTML. An optional output directory captures six canvas renders for the environments contact sheet.

```sh
node research/content-factory/pond-art-review/tools/check-preview.mjs \
  http://127.0.0.1:4313/research/content-factory/pond-art-review/ /tmp/pond-captures
python3 research/content-factory/pond-art-review/tools/contact-sheets.py /tmp/pond-captures
```

The browser harness uses the existing Playwright installation. Set `POND_CHROMIUM` to use an existing Chromium executable. The contact sheet script uses Pillow, DejaVu fonts and the captured canvas PNGs. For post-processing checks, extract the owner bundle’s original ImageGen PNGs. The [source log](imagegen-sources.json) identifies each PNG by filename and SHA-256. Run the command once without `--check` to build the images in a fresh checkout. Use `--check` to verify the ten textures, shared manifest, independent alpha bounds and day/night masks. This reproduces the export stage on matched library versions with no generation service call.

```sh
python3 research/content-factory/pond-art-review/tools/build-assets.py /path/to/originals --check
```

[Generation evidence and review limits](EVIDENCE.md) · [Presentation decision](ADR.md) · [Render asset manifest](assets/manifest.json) · [Contact sheet and study hashes](review-evidence.json)
