# Integrated Living Pond owner review

This branch is stacked on [PR #18](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/18) at `05fa575eaafea5790a036f012641e2a5fa884c0b`. It runs that PR's Pond play tray, activity model, world transitions, input targets, and local observation export. The generated art comes from the [PR #19](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/19) owner bundle. The repository is public. Art and rights approval are pending, so only the integration code and its review notes belong in Git.

## Local preview

With the locked dependencies available, run from this directory on Ubuntu:

```sh
POND_OWNER_PACK_SOURCE=/absolute/path/to/pond-art-review/assets \
  POND_PREVIEW_HOST=<assigned-private-Wi-Fi-address> \
  ./scripts/start-owner-preview.sh
```

Use Node 24 and pnpm 11.25.0. The Ubuntu launcher can discover the existing user-local Codex runtime. Omit `POND_PREVIEW_HOST` for automatic private-address selection, and check that the printed address belongs to the intended interface. The expected source contains PR #19's `manifest.json` and its `a/` and `b/` textures. The builder verifies the texture hashes and sizes and stages the result in the ignored `.owner-review/dist/` directory. The owner preview listens on port 4318 on loopback and the selected private address. Use only a network trusted by the owner, since any reachable peer can connect. Stop the foreground launcher with Ctrl+C. The regular production workflow still runs independently on port 4173.

Open `http://127.0.0.1:4318/` on desktop or use the printed Wi-Fi address on Android. Open **Caregiver → Owner review art** to compare **Original placeholder**, **A · Illustrated encyclopedia**, and **B · Expressive painted world**. A and B offer a separate underwater illustration there. Use **Night** to compare the surface plates. `?pack=a` and `?pack=b` preselect a pack in this local build. `?engine=phaser` selects the Phaser placeholder renderer. A/B use the same Canvas 2D paint adapter in either session. Changing the art keeps active tray state and a single world session.

## Asset slots for the Windows follow-up

| Slot | Integrated or proposed presentation |
| --- | --- |
| Frog | A and B share atlas foot pivot (80, 104) across rest, crouch, jump, and land. At rest/landing the anchor is at the existing target (568, 315) plus 18 px vertically. Activity tiles use rest. |
| Frog development | A centered adult rest crop may be usable after review. Keep the three original stage placeholders until distinct, reviewed eggs, tadpole, and froglet images are available. |
| Spatial routes | Atlas `lily` maps to `lily_pad`, and `reeds` can illustrate an obstacle. Both packs lack a dedicated top-down route set and a stone sprite. Keep the original route silhouettes and stone. Reach and route traces describe the fictional game. |
| Water research | `leaf` keeps the center anchor (54, 53). Reuse the runtime's projected rings and leaf contact outline. Contact and gap prediction symbols should differ by shape. |

The related Windows follow-up for modules 2, 7 and 8 is [PR #20](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/20). Its additional models are outside this #18-based integration. The retained stone and the existing ripple cues come from the original placeholder set. The review art changes appearance and frog poses while activity choices, geometry, hit regions, and observation vocabulary come from the existing runtime.

## Verification

Run the owner-art browser checks against a running owner preview:

```sh
POND_OWNER_REVIEW_URL=http://127.0.0.1:4318/ pnpm exec playwright test owner-review.spec.js
node scripts/measure-owner-review.mjs http://127.0.0.1:4318/ .owner-review/metrics.json
```

`POND_CHROMIUM` accepts the path to an existing Chromium. `POND_SOFTWARE_GL=1` enables the documented software-rendering fallback. The measurement samples three fresh Chromium contexts per skin, with service workers blocked and the existing 240-frame workload. Browser heap readings omit decoded image, GPU, and total process memory. Android performance remains part of owner device review.

The 18 unit tests and both integrated browser regressions passed. Touch emulation reached both skins over the private Wi-Fi address and used the existing frog and Make a row controls. The ordinary production build excludes the owner textures. The standard suite passed 21 of 22 in the existing Chromium cache, with D7 isolated below.

### Ubuntu measurements

Strix Halo desktop loopback, Chromium 145.0.7632.6 at 1180 × 820. The placeholder used PixiJS with SwiftShader, and A/B used the Canvas 2D adapter while retaining the initialized placeholder renderer. Each load used a fresh browser context and timed navigation through scene readiness. The first placeholder sample includes first-process startup. Frame intervals measure requestAnimationFrame callback spacing.

| Skin | Ready, median (range) | Encoded resources at ready¹ | Frame median / p95 | JS heap at ready / after workload² |
| --- | ---: | ---: | ---: | ---: |
| Placeholder | 224 ms (222–1,224) | 123 KiB | 16.7 / 16.7–16.8 ms | 4.39 / 6.02 MiB |
| A · Illustrated encyclopedia | 440 ms (425–560) | 732 KiB | 16.7 / 16.7–16.8 ms | 4.05 / 5.05 MiB |
| B · Expressive painted world | 315 ms (282–318) | 758 KiB | 16.7 / 16.7–16.8 ms | 4.03 / 5.02 MiB |

¹ Same-origin resource bodies, excluding the HTML navigation. ² The median of the three readings. There were three intervals above 25 ms in A's first run and zero in the other runs. Chromium reported `navigator.deviceMemory` as a coarse 8 GiB indicator. Decoding each pack's five textures to RGBA represents about 7.93 MiB before canvas, browser, and GPU overhead. These desktop samples do not establish Android memory use, interaction latency, or an A/B speed ranking.

## Separate D7 diagnosis

On the unchanged #18 build, warm Pixi on a disposable loopback preview and confirm the worker controls the page. The shell cache then has the Pixi key only. In cached Chromium 145 with the Playwright client, `context.setOffline(true)` returned all warmed Pixi aliases and unexpectedly returned HTTP 200 for unseen Phaser. Server-side request logging recorded the worker's Phaser navigation reaching the live preview during the emulated offline window.

With the same preview listener physically closed, all three Pixi aliases still rendered from the worker and the unseen Phaser navigation failed with `net::ERR_FAILED`. After restarting that disposable listener, warming Phaser, and closing it again, the Phaser alias rendered from the worker. This reproduces the D7 assertion failure as an emulation limitation on this setup. A future D7 harness can serve the candidate build from a disposable listener and stop or gate that origin for the cold-renderer assertion. The assertion and worker remain outside this integration diff. The diagnostic covers desktop loopback renderer shells. It leaves Android secure-context acceptance and A/B asset eviction to separate review.
