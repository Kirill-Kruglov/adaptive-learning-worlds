# ADR 0005 — Local spatial entry point for Issue #22

Status: provisional slice for owner review. Engine, pack format and content approval remain open.

## Context

The owner asked for continuous exploration with activity entry from the world. The legacy Pond spike, the #18 tray and #20 modules, and the A/B owner-review build are reference builds. The Windows and Ubuntu work split is recorded in the [Issue #22 handoff](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/22#issuecomment-7389989823).

## Decision

Ubuntu owns the illustrated map, interaction design, art pack, camera and spatial integration. Windows owns its independently runnable reference and any follow-up revisions to reusable activity models. Both use the same spatial conventions and semantic IDs for shared activities. Each reference may place objects at different authored map coordinates.

The projection is orthographic three-quarter and its world rectangle is 2400 × 1460 logical units. The origin is upper left, x increases rightward and y increases down. Camera zoom is CSS pixels per logical unit. Device pixel ratio scales the render surface independently, with a 2× and 2.5-megapixel cap. Camera centers clamp to the world. The whole-map view fits the defined rectangle, with room for letterboxing. Pointer coordinates are relative to the viewport, then transformed into world space for picking. A pan, pinch or cancelled pointer suppresses the tap. Buttons and a keyboard-operable list offer the same destinations and actions.

The shared semantic IDs are `garden.token.leaf`, `garden.token.wave`, `grove.bird`, `grove.nest`, `pond.research`, and `workshop.circuit`. The Ubuntu garden adds `garden.berries` and `garden.basket`. Semantic hit rectangles and ground anchors live with the map. The asset manifest supplies presentation-layer offsets and bitmap pivots. Frames default to `idle` and preserve the attachment point as a bird looks or hops. Terrain precedes water and water glints. In the foreground, props and actors share ascending ground-y order with stable ID ties. Foreground response cues and screen-space DOM controls sit over the water and props.

The optional manifest v1 describes `packId`, `bounds`, `layers`, `sprites` and `files`. Each layer has an ordered ID, a file, and a world-space rectangle. Each kind/pose has a file and a bitmap-space pivot. Each file has dimensions, byte length, SHA-256, source, review and license fields. A pack can replace visuals independently of actions. The player uses the illustrated pack when explicitly staged and a code-drawn fallback otherwise. The pack manifest is emitted by `scripts/prepare-world-pack.py` and validated for asset hashes before staging. The played build validates decoded dimensions.

The trail stores one phase per inventory object, source → carried → placed. Berries go to the basket. The leaf and wave are fictional paper tokens for the toy chime. The wildlife actor reacts through animation. Replay starts a new local attempt and restores the three pickup items. The spatial dock entry consumes #20's research and ripple modules unchanged at `30853886eac59be57ea9f9c01baee8681eb3914d`, with the unchanged distance table extracted from the #18 model in the same pinned tree. The workshop's fictional bridge and switch model lives with the slice. Entry, exit, resume and resets are controlled by the local presentation. Camera and activity drafts retain their values on exit.

The v1 local save is namespaced to this world at its origin. It stores the camera, trail attempt, activity drafts and settings. Invalid versions are left on disk while play continues in memory. Closing or reloading clears the active view and retains drafts. This save lives outside the observation path. The shared observation envelope and playback remain owned by Issue #11.

## Alternatives

- Add spatial navigation inside the prior Pixi/Phaser entry point. That would allow a single URL but entangle two small scenes, service workers, and pending owner-review builds. A dedicated Vite entry keeps both launch paths available and reuses the same toolchain, local-LAN address selection, icons, optional sound bus and selected art and activity models.
- Base the work directly on PR #20. That would bring prior tray work into the build and introduce a review dependency. Pinning the small unchanged model subset against current main keeps the diff independently runnable. Move model ownership to the shared runtime once the owner chooses the upstream activity path.
- Use tiles and streaming, or a single flattened painting. Streaming adds complexity to a map of this size. A flat painting makes prop state and poses hard to replace. The current preview layers one base plate with registered water, transparent actors and props, and dynamic overlays. It has one illustrated direction and can load other geometry-compatible packs for review.
