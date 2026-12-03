# Living Pond world-first owner review

[Issue #22](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/22) starts in a continuous map. Use the garden, dock, bird grove and workshop through their map objects. The prior Pond runtime and its owner-review builds have their own entry points and ports.

## Launch

Use Node 24 and pnpm 11.25.0. Run from `prototypes/living-world` with the existing pinned dependencies.

```sh
pnpm install --frozen-lockfile
node scripts/build-world-review.mjs
node scripts/start-world-review.mjs
```

Open `http://127.0.0.1:4322/`. The build above uses the original code-drawn placeholder. For the illustrated owner build, supply the private pack directory containing `manifest.json`:

```sh
POND_WORLD_PACK=/absolute/path/to/pack node scripts/build-world-review.mjs
node scripts/start-world-review.mjs
```

The build verifies the pack's declared file lengths and SHA-256 hashes, then stages only the listed textures and manifest in `.world-review/site/world-pack/`. To serve the same build on the owner's trusted Wi-Fi, give the launcher the machine's assigned private IPv4 address:

```sh
POND_PREVIEW_HOST=192.168.1.138 node scripts/start-world-review.mjs
```

The launcher binds to loopback and the requested assigned RFC1918 address on strict port 4322. Open the address printed by the launcher on a device connected to that network. The build uses same-origin requests and can run without external internet access. Warming the site for offline reload requires a secure-context browser origin such as loopback. Plain Wi-Fi HTTP supports interaction review. Each origin has its own local save.

The separately delivered bundle contains `site/`, `pack/`, art sources and prompts, and local screenshots and measurements. To open the built bundle on another desktop with Python 3 available, run `python3 -m http.server 4322 --bind 127.0.0.1 --directory site` from the extracted bundle. Open the loopback URL above.

## Walkthrough

1. Pan with one finger or a mouse. Pinch to zoom, or use the zoom controls and place buttons. **Explore** offers four pan buttons and a list of all interactive objects. With the map focused, the arrow keys pan, + and − zoom, and Home shows the whole map. Settings can show text on the zoom controls.
2. In the garden, pick berries and place them in the basket. Pick up the paper leaf and wave, then visit the grove and put the tokens into the toy chime. The leaf makes one yellow ring and the wave makes two blue rings. The watcher bird can also react when selected directly. Toy audio is optional in Settings.
3. At the dock, open **Look closer**. Predict if the ripple will touch the leaf, then make a ripple. Change one condition and compare the two most recent trials. The ripple is a simplified water model.
4. At the workshop, connect the two bridges and close the switch. Reopen any bridge or the switch to extinguish the lantern. The board is fictional.
5. Return with **Back to map**, Escape, or a downward swipe on the activity header. The map returns to the same camera. Reload to check the satchel and activity drafts. **Explore → Replay the trail** returns the berries and paper shapes to their pickup locations while retaining the workshop and pond drafts.

## Implementation and review

- The [spatial ADR](adr/0005-world-first-spatial-preview.md) records the agreed contract and work split. The [Windows confirmation](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/22#issuecomment-7389989823) pins the reusable activity model revision and records the separately authored Windows geometry.
- The map source plate and sheets were generated with built-in ImageGen. Pillow crops, aligns and packages the images. The bird's look and hop frames derive from the same transparent sprite around one foot pivot. The PR #19 pack B leaf is the sole prior raster reused. It is used in the dock close-up, where its centered anchor and viewing angle suit the experiment. The earlier surface plates show a different camera angle.
- The owner pack manifest records SHA-256, byte lengths, original dimensions, review status, publication license status, and source hashes for all 15 textures. The art and rights are pending owner review. This repository has no approved publication license for those images. The raster resources, their screenshots and original generated prompts stay in the local bundle.
- Source map SHA-256 `c7e866e05ee06a6fb3bf3509a4c01c0597a6f08bc7fa6f420f0b36733716abf6`. Source sheet SHA-256 `3d8a3f1c06602e372dc5cd09d400760586add29c07c59139bc7f3f75a75d5b5c`. The reused B atlas is pinned by hash in the pack preparation script. ImageGen's backend version, seed, inference time and memory were unavailable.
- As the source maps were registered by eye, the water isolation follows the interior of the shoreline and the dock stays on the base layer. Pose changes are simple anchored transforms. Physical phone/tablet performance and input, screen reader review, art and rights approval, and educational review remain open. There is no child testing, telemetry, evidence integration or learning inference in the preview.

## Verification commands

```sh
node tests/world.test.js
POND_WORLD_EXPECT_PACK=living-pond-woodland pnpm exec playwright test --config world.playwright.config.js
node scripts/measure-world-review.mjs
```

Set `POND_CHROMIUM` to an existing compatible Chromium executable if the pinned Playwright browser is unavailable. `POND_WORLD_TOUCH_URL` overrides the loopback URL for the touch case. Omit `POND_WORLD_EXPECT_PACK` for the placeholder build. The measurement tool writes JSON and screenshots to `.world-review/evidence/`, using three fresh Chromium contexts in each viewport, with service workers blocked and 120 sampled animation-frame intervals per context. The offline regression stops a disposable listener before it reloads the warmed build. Earlier previews can stay running during all these checks.

## Recorded results

The illustrated and code-only builds succeeded. Six world-model tests and five Chromium tests passed. Tests covered persistence and isolated replay, pan and pinch with tap arbitration, touch swipe exit, accessible controls, loss of pack assets, and reload after stopping a disposable server. The original Pond production build and its 13 state and LAN unit checks also passed. Regeneration reproduced the illustrated manifest and every WebP byte for byte with Pillow 10.2.0 and libwebp 1.3.2.

Loopback run on Ubuntu Strix Halo with Chromium 145.0.7632.6.

| Viewport | Ready time median (range) | Median / p95 frame interval | Canvas buffer pixels |
| --- | ---: | ---: | ---: |
| Desktop, 1320 × 900 at 1× | 119 ms (116–140) | 16.7 / 16.7–16.8 ms | 747,864 |
| Portrait touch emulation, 430 × 830 at 2× | 112 ms (111–118) | 16.7 / 16.7 ms | 1,005,280 |

No measured frame interval exceeded 25 ms in the idle animated scenes. The encoded same-origin resource bodies totaled 1.76 MiB, excluding the HTML navigation. The pack would occupy about 12.15 MiB as decoded RGBA surfaces before canvas, browser and GPU overhead. These runs measure frame callback spacing and ready timing on the desktop host. Physical-device latency, power, memory and frame throughput remain unmeasured.
