# Review the art through a separate presentation entry point

**Status** Proposed for the Issue #13 owner review. The underlying platform choices remain open.

Keep the reviewed placeholder in the normal Living World build. Use a separate Canvas 2D entry point in Content Factory research with the existing Pond state, observation recorder, input handlers and narration. Put only the animation and asset composition in the new presentation code. The review can compare skins within a single session, and the standalone export runs without a server or a GPU-specific engine.

The direct integration alternative would load both packs through the existing Pixi and Phaser renderers. It would exercise texture upload, shader behavior and offline caching in the candidate engines, but would also bring unapproved art into builds and require renderer changes before a direction has been selected. A static-only contact sheet would be easier to share, but it would omit how the look affects touch, movement and feedback. Full-scene generated video could show motion ideas, but its composited actors would be hard to place on independent semantic anchors.

The Canvas 2D measurements and checks apply to this preview. A later integration can carry over the selected atlas coordinates and layer order and test them in the prototype renderers on owner-operated hardware.
