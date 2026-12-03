# ADR 0005 — World-first runtime boundary

**Status** · Proposed for owner review in Issue #22.

## Decision

Make the spatial map the entry point of this vertical slice. Landmarks and hotspots open local dedicated views. A separate Vite root lets the owner run the slice beside the earlier renderer and tray prototypes, while leaving their entry points, workers and observation fixtures intact. New activities are spatially attached. The **Places** control offers camera shortcuts for accessibility and review.

| Boundary | Responsibility |
| --- | --- |
| [Map](../world-first/src/map.js) and [camera](../world-first/src/camera.js) | A 2400 × 1460 logical map starts at its upper-left corner. The first axis increases right and the second down. Camera center and zoom convert logical units to CSS pixels. Device pixel ratio scales the rendering surface. |
| [Scene](../world-first/src/scene.js) and controls | Ground, paths and water draw before anchored props and actors. Ground-anchor y and stable IDs order that layer, followed by effects. The DOM contains independently sized focusable hit targets. A presentation pack may use a pose-specific atlas pivot while preserving the world anchor and its hit geometry. |
| [Gestures](../world-first/src/gestures.js) | A tap remains pending until release or movement passes a threshold. Dragging terrain or a tap-only target pans. A leaf drag owns the object until release. A second pointer rolls back an uncommitted leaf move and takes camera ownership. The remaining finger after a pinch cannot generate a trailing tap. Blur, cancellation and capture loss drop uncommitted work. Activity return and inventory drop have separate screen-space input surfaces. |
| [World state](../world-first/src/world.js) | Each paper token belongs to exactly one place among the garden, basket and nest. Placement and takeback are reciprocal. Replay creates a new nest instance and releases its placed tokens to the garden. Activity exit keeps the current camera and the in-progress world. The nest and workshop have visible world projections. |
| [Save](../world-first/src/save.js) | A versioned, local, allowlisted snapshot stores world, camera and navigation preferences. Opening restores the snapshot. Commit points autosave, and reset requires confirmation. Unknown or malformed data is preserved until explicit reset. An unavailable store leaves the active session usable. |

The bird uses fictional leaf/wave paper tokens and two spaces per mark. Wrong groupings are reversible; the response is a change to the toy world. The pond adopts the inputs, thresholds and controlled comparison logic from PR #20 at `30853886`. It has the same near/far thresholds, spread limits and one-variable comparison semantics. The first-person visual representation uses its own projected diagram. The workshop models connected pieces and a switch in a fictional lantern.

The local interface uses `garden.token.*`, `grove.bird`, `grove.nest`, `pond.research`, `workshop.circuit` and the existing frog, leaf and water semantics. The [coordination confirmation](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/22#issuecomment-7389989823) records common axes, anchors and art expectations. All code in this slice uses original placeholders. The packaged asset manifest and production A/B integration are separate approvals. This ADR proposes no shared observation or evidence schema changes.

## Tradeoffs

- Canvas 2D and native controls provide a compact, WebGL-independent reference. The existing renderer abstraction and approved engine decision remain independent. Motion is stoppable and rendering is bounded to the viewport. Physical performance and screen-reader behavior need device verification.
- Button and keyboard navigation coexist with drag, pinch and swipe return. The dedicated views were chosen so inventory and gameplay can use stable touch targets on narrow displays without locking the user into a progression.
- Autosave retains the latest state for one browser origin and one owner session. Concurrent tabs use last-write-wins local storage. No learner identity, raw input history, export, synchronization or telemetry ships in this slice. The existing recorder and Issue #11 stay outside this save. Same-origin offline reload needs a later owner decision for the new preview.
- An adult can observe token placement, counting or a condition comparison. Shape matching, trying combinations, copying and prior familiarity can yield the same result. The prototype draws what changed in the world without inferring learning. Child testing remains gated.
