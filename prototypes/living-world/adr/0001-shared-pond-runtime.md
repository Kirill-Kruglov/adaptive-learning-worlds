# ADR 0001 · Shared pond runtime and provisional renderer

**Status:** PixiJS is the provisional Alpha renderer, with the renderer boundary retained. [Project coordination](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/7#issuecomment-7374859972)

Both engines render the same original textures, dimensions, layer order, viewport scaling and motion projection. DOM buttons and Pointer Events provide common accessible taps and pointer-captured dragging. Pure state transitions emit observations. Renderer code receives frame state only. The play loop renders on interaction and during active effects. The comparison drives both adapters through one `requestAnimationFrame` schedule.

**PixiJS 8 as the provisional default.** Its sprite and texture APIs keep the renderer a small layer over the common runtime. It loaded less code and used less measured JS heap. The independent review also found lower cold startup cost in its local setup. The matched headless workload did not discriminate runtime rendering speed. [Measurements](../evidence/MEASUREMENTS.md) · [Independent review](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/7#issuecomment-7374721779)

**Phaser 3 as a runnable comparator.** Its scene and camera system provides more game infrastructure, including input, physics, scaling and lifecycle. The spike disables engine-owned input, audio and its tick loop to match Pixi's workload. A larger game may benefit from those built-ins. Phaser 4 and engine-native input or physics were outside this comparison. [Phaser 3.90 Game implementation](https://github.com/phaserjs/phaser/blob/v3.90.0/src/core/Game.js)

**Godot 4 as a future alternative.** The scene editor, animation tooling and native exports may fit a larger living world. The web export uses WebAssembly and WebGL 2 in compatibility mode. Threaded exports add cross-origin isolation requirements, and screen-reader controls and the JS observation boundary would need separate integration. The spike did not run a Godot build, so there are no size or performance results for it. [Godot web export docs](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html)

Revisit the default after testing on the device floor, weighing touch latency, editor workflow, richer animation and offline packaging. Neither adapter establishes a project-wide engine decision.
