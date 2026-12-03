# PR #7 cross-review resolution

This follow-up addresses the [independent review at `cd60aa5`](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/7#issuecomment-7374721779) and the [project coordination comment](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/7#issuecomment-7374859972). PixiJS is the provisional Alpha renderer. Phaser remains a runnable comparison behind the same frame API.

## Confirmed defects

| Finding | Resolution | Regression evidence |
| --- | --- | --- |
| **D1 · Landscape bounds** | Limit the landscape shell to the viewport height after allowing for the header and controls. Keep the short-landscape layout for phones. | The emulated 1024×600 and 1280×720 viewports check the bottom of the scene and all three controls against the viewport. Before the fix, controls reached 705 px and 746 px respectively. |
| **D2 · Interrupted drag** | Roll back the leaf and release pointer capture when the page blurs, hides or becomes invisible. A cancellation produces no completed movement. | Three touch tests interrupt a captured drag without ending the pointer. They check rollback, release of the drag state, and frog and keyboard input before the original pointer terminates. |
| **D3 · Stalled requests** | Use cache-first reads for loaded build assets and a two-second network budget for the HTML shell. Save a shell only after its entry and loaded assets match. | One test stalls asset requests and confirms readiness with zero such requests. A second stalls HTML and confirms the cached shell opens after the timeout. |
| **D4 · Reduced-motion model prompt** | Describe the fixed ring in reduced motion and the expanding ring in full motion. Keep the real-water explanation distinct from the still representation. | The browser switches the setting and checks the caregiver copy. A unit test also compares ring scale at two times for each prompt. |
| **D5 · Visible and accessible labels** | Use stable visible labels `Night`, `Sound` and `Reduce motion` as the accessible names. Icons and `aria-pressed` express state. | The browser compares each accessible name with the visible text before and after toggling. |
| **D6 · Input provenance** | For the local spike payload, non-pointer water activation retains visual feedback and exports `input: "non_pointer"` without coordinates. Arrow-key leaf movement records `input: "keyboard"` and the object's observed positions. Existing pointer payloads retain the actual coordinates. | The browser exports Enter, coordinate-free activation, a pointer tap and an arrow-key move. A unit test verifies visual feedback without exporting the fallback point. |
| **D7 · Offline entry URLs** | Associate a cached shell with its renderer so `/`, `/?engine=pixi` and `/index.html` share the same cached Pixi build. The Phaser aliases use a separate cache entry. | The browser opens Pixi aliases offline, confirms an unseen Phaser variant is unavailable, then warms Phaser and opens its alias offline. |

All 11 [browser regression checks](tests/review-regressions.spec.js) failed against the original runtime build and passed after the fixes. The final run passed 8 Node tests, 17 browser tests, a production build, the desktop comparison, and screenshot capture. The frozen lockfile was verified using the local pnpm cache.

## Architectural risks

| Risk | Disposition |
| --- | --- |
| **R1 · Stream completeness** | The spike keeps only the current in-memory stream. Cancellation, caregiver UI, narration, session lifecycle and timing remain outside the learner-action export, and older entries can be dropped. The next contract needs to make boundaries, missing events and cancellation unambiguous while keeping assistance `unknown` when unverified. [Issue #11 handoff](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/11#issuecomment-7375114060) |
| **R2 · Optional activity architecture** | The scene still owns free exploration. Optional pattern activities need a catalog-versioned identity, scoped state and entry/exit, and trial instance lifecycle, with the scene shell remaining available. This belongs to the shared design and browser-to-Python replay in Issue #11. |
| **R3 · Science and fiction** | D4 aligns text with the displayed ripple in both motion modes. Model identity and semantics still live in authored content. The instant light change, hop and synthesized croak are stylized. A shared behavior contract can later link model references and distinguish them from story or feedback cues. Authentic frog audio remains a content task. |
| **R4 · Render density** | Both adapters use the same fixed 960×540 canvas scaled with CSS. A higher-DPR texture and rendering budget needs measurement on real tablets, including GPU memory and touch responsiveness. |
| **R5 · Contract divergence** | The local spike still uses `schema_version: 1`, `living-world.pond` and `tap`/`move`/`toggle`. The Adaptive Lab proposal uses a different version marker, experience/session ID conventions and a trial vocabulary. D6 repairs payload meaning locally. A shared schema, activity catalog and an integration adapter are tracked in Issue #11. |
| **R6 · Ripple capacity coupling** | State and render-layer allocation use the same `maxRipples` constant. A unit test checks capacity against the number of available ring layers. |
| **R7 · Browser test setup** | The default uses installed Chrome. `POND_BROWSER=chromium` selects Playwright-managed Chromium for reviewers with that binary available. [Reproduction commands](README.md#verify) |

## Remaining verification

Physical phone and tablet touch, device-floor performance, high-DPR rendering, screen-reader feedback, Safari, Firefox, browser restart/eviction, service-worker build upgrades and device audio remain unverified. The current cache does not prune old build entries. The renderer study measures load payloads and snapshots of JS heap. Its headless scheduler and CPU-submission samples could not discriminate runtime rendering speed. [Measurements and method](evidence/MEASUREMENTS.md)
