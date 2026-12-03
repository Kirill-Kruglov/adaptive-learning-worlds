# The Pond runtime spike

A touch-first landscape scene for [Issue #2](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/2). Tap the frog for a hop and a short synthesized croak, tap the water to make a ripple, and drag the golden leaf. The day/night, sound and reduced-motion controls sit below the scene. Sound starts muted. The caregiver panel is optional and offers separate water-model and make-believe prompts.

![Day scene in PixiJS on desktop](evidence/pond-day.png)

![Night scene in Phaser in emulated touch landscape](evidence/pond-night-touch.png)

## Run locally

Use Node 24 and pnpm 11.25.0. The package manager, rendering engines, build tool and browser test runner are pinned. Run these commands from `prototypes/living-world/`.

```sh
pnpm install --frozen-lockfile
pnpm run build
pnpm run preview
```

Open `http://127.0.0.1:4173/` for PixiJS, the provisional Alpha renderer. Open `http://127.0.0.1:4173/?engine=phaser` for the Phaser comparison. `pnpm run dev` runs a development server without offline caching. Use a WebGL-capable browser at the root of a dedicated local origin.

**Pond play** opens optional ripple comparisons, pattern rows, sorting baskets and free composition. The [owner walkthrough](OWNER_WALKTHROUGH.md) covers the tray and the caregiver prompts. The activity model is shared by both renderers. The [activity event proposal](ACTIVITY_EVENTS_PROPOSAL.md) tracks the open contract questions in Issue #11.

The tray also includes frog development, a fictional route board and a prediction-and-comparison experiment within Ripples. See the [Alpha module review notes](ALPHA_MODULES_REVIEW.md) for scientific sources and limits on interpretation. The walkthrough documents the separate port 4190 for owner LAN review.

### Owner-operated phone and tablet preview

On the owner's Ubuntu machine, this checked-in command finds and verifies Node 24 and pnpm 11.25.0 from either the normal shell `PATH` or the existing user-local Codex runtime. It does not install or download a toolchain. After the frozen dependency install, it rebuilds the production bundle and serves it on strict port 4173:

```sh
./scripts/start-owner-preview.sh
```

The underlying pinned-toolchain command remains `pnpm run start:lan`. The launcher deliberately avoids package-manager argument forwarding. It selects the RFC1918 address on the default route, binds only that address and loopback, and refuses wildcard or public addresses. Another device on the same trusted private network can open `http://<private-LAN-IP>:4173/`; `?engine=phaser` selects the comparison renderer.

A private bind is not authentication: any device with a route to that address may connect. The default route can also belong to a VPN interface with an RFC1918 address. Check the printed `Trusted LAN` URL before sharing it; set `POND_PREVIEW_HOST` to an assigned Wi-Fi address when the automatic choice is not the intended interface. Do not use this command on an untrusted network, add router port forwarding, or expose port 4173 to the public internet. Press `Ctrl+C` in the server terminal to stop it; run the same command to rebuild and restart it.

Plain HTTP on a non-loopback LAN address is not a browser secure context, so it is suitable for renderer and interaction checks but not for validating service-worker installation or offline reload. For trusted USB testing on Android, keep the loopback preview running and use Android platform tools from a separate terminal:

```sh
adb reverse tcp:4173 tcp:4173
```

Then open `http://localhost:4173/` on the device. Remove the tunnel with `adb reverse --remove tcp:4173`. This keeps the preview on loopback and gives the device a potentially trustworthy localhost origin. Local HTTPS with an owner-trusted development certificate is the alternative when USB debugging is unavailable; do not bypass certificate warnings for an offline acceptance run.

After a successful production load the worker caches the HTML shell and loaded build assets for that renderer. The Pixi aliases `/`, `/?engine=pixi` and `/index.html` share the cached entry. Phaser needs its own first live visit. The worker uses cached build assets immediately and gives HTML requests a two-second network budget before falling back to the cached shell. Keep the same origin and browser profile. Cleared storage, a hard reload that bypasses the worker, insecure non-localhost HTTP and private browsing policies can prevent reuse. A clean dependency install needs access to the registry or a populated pnpm store. Narration uses an optional local English OS voice when the browser exposes one. Visual and synthesized cue feedback are available independently.

## Verify

Close any preview server on port 4173 before the browser commands. Playwright starts and stops its own loopback server and uses the installed Google Chrome.

```sh
pnpm test
pnpm run build
pnpm run test:browser
pnpm run measure
pnpm run capture
```

Vite allows one preview per checkout. Use a separate checkout for browser verification while the owner reviews the preview. Set `POND_TEST_PORT` to an unused port if another checkout is using 4173. In PowerShell, use `$env:POND_TEST_PORT = '4185'`.

The browser suite exercises both variants with mouse, keyboard, emulated landscape touch and offline reload, including the [cross-review regressions](REVIEW_RESOLUTION.md). Metrics go to `test-results/`. `capture` writes the two screenshots above. `POND_SOFTWARE_GL=1` is an optional Chromium fallback for machines without usable hardware WebGL. Report that setting if used.

For Playwright-managed Chromium, provision its browser with `pnpm exec playwright install chromium` if needed, then set `POND_BROWSER=chromium` when running the browser commands. In PowerShell, use `$env:POND_BROWSER = 'chromium'`. The verification here used the installed Chrome.

### Physical-device coverage

The owner previously reported the manual UI/UX smoke checklist passing on an Oppo Find X6 Pro and a Huawei MediaPad in [Issue #15](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/15). Reproducible build hashes, exact Android/browser versions, renderer identity, secure-context offline behavior and quantitative device measurements remain pending. Narration availability and device loudness also need actual-device checks. See [desktop measurements and method](evidence/MEASUREMENTS.md).

## Runtime boundaries

- [State and observations](src/state.js) handle one captured pointer, bounded movement, cancel/rollback, environment toggles and a monotonic observation sequence. A keyboard user can focus the leaf and move it with arrow keys. Mouse and touch share the same coordinate conversion and behaviors.
- [Presentation](src/presentation.js), [vector art](src/art.js) and the [render adapters](src/renderers/) share a 960×540 scene. [Narration and cues](src/narration.js) stay independent of state. The caregiver text labels the ripple as a simplified model and the talking frog as fiction.
- The optional caregiver export writes a versioned JSON file locally. Up to 256 recent observations live in memory until reload. Pointer water taps record a scene position. Non-pointer activation labels the input and omits the visual fallback coordinate. A leaf arrow-key movement labels the input as keyboard. Assistance is unknown in all modes. [Deterministic example](tests/fixtures/pond-observations.json) · [Shared-contract coordination](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/11)
- There is no backend, account, analytics or remote runtime asset dependency. WebGL is required for this comparison. There is an explicit failure message if it cannot initialize.

See the [runtime ADR](adr/0001-shared-pond-runtime.md), [offline and observations ADR](adr/0002-local-offline-observations.md) and [asset provenance](PROVENANCE.md).
