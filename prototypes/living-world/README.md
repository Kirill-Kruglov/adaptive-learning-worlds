# The Pond runtime spike

A touch-first landscape scene for [Issue #2](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/2). Tap the frog for a hop and a short synthesized croak, tap the water to make a ripple, and drag the golden leaf. The day/night, sound and reduced-motion controls sit below the scene. Sound starts muted. The caregiver panel is optional and offers separate water-model and make-believe prompts.

![Day scene in PixiJS on desktop](evidence/pond-day.png)

![Night scene in Phaser in emulated touch landscape](evidence/pond-night-touch.png)

## Run locally

Use Node 24 and pnpm 11.25.0. The package manager, rendering engines, build tool and browser test runner are pinned. Run these commands from `prototypes/living-world/`.

```sh
pnpm install --frozen-lockfile
pnpm run build
pnpm run preview --port 4173 --strictPort
```

Open `http://127.0.0.1:4173/` for PixiJS, the provisional demo renderer. Open `http://127.0.0.1:4173/?engine=phaser` for the Phaser comparison. `pnpm run dev` runs a development server without offline caching. Use a WebGL-capable browser at the root of a dedicated local origin.

The production page caches the exact URL and WebGL assets for each variant after its first successful load. Keep the same URL, origin and browser profile for a subsequent offline reload. Visit each variant live before switching between them offline. Cleared storage, a new browser profile, a hard reload that bypasses the worker, insecure non-localhost HTTP and private browsing policies can prevent offline reuse. A clean dependency install needs access to the registry or a populated pnpm store. Build and serve the project locally after installation. Narration uses an optional local English OS voice when the browser exposes one. Visual and synthesized cue feedback are available independently.

## Verify

Close any preview server on port 4173 before the browser commands. Playwright starts and stops its own loopback server and uses the installed Google Chrome.

```sh
pnpm test
pnpm run build
pnpm run test:browser
pnpm run measure
pnpm run capture
```

The browser suite exercises both variants with mouse, keyboard, emulated landscape touch, and offline reload. Touch tests include dragging and cancellation, and check the reduced-motion default and target size. Both renderers use the same vector sources and observations. Metrics go to `test-results/`; `capture` writes the two screenshots above. `POND_SOFTWARE_GL=1` is an optional Chromium fallback for machines without usable hardware WebGL. Report that setting if used.

### Physical-device coverage

This run used desktop Chrome and emulated touch. Physical phones, tablets and low-end hardware remain untested. Narration availability and device loudness also need actual-device checks. See [desktop measurements and method](evidence/MEASUREMENTS.md).

## Runtime boundaries

- [State and observations](src/state.js) handle one captured pointer, bounded movement, cancel/rollback, environment toggles and a monotonic observation sequence. A keyboard user can focus the leaf and move it with arrow keys. Mouse and touch share the same coordinate conversion and behaviors.
- [Presentation](src/presentation.js), [vector art](src/art.js) and the [render adapters](src/renderers/) share a 960×540 scene. [Narration and cues](src/narration.js) stay independent of state. The caregiver text labels the ripple as a simplified model and the talking frog as fiction.
- The optional caregiver export writes a versioned JSON file locally. Up to 256 recent observations live in memory until reload. The export reports discarded records and carries no names, timestamps, device IDs or mastery claims. [Deterministic example](tests/fixtures/pond-observations.json)
- There is no backend, account, analytics or remote runtime asset dependency. WebGL is required for this comparison. There is an explicit failure message if it cannot initialize.

See the [runtime ADR](adr/0001-shared-pond-runtime.md), [offline and observations ADR](adr/0002-local-offline-observations.md) and [asset provenance](PROVENANCE.md).
