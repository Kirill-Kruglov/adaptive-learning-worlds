# Desktop renderer comparison

Measured on 2026-12-03 with headless Chrome 158.0.8127.89 on Windows 11 x64, Intel Core i7-14700HX. Both contexts reported WebGL 1 through ANGLE/D3D11 on the integrated Intel UHD GPU. Viewport 1180×820 CSS pixels, device pixel ratio 1, canvas 960×540 pixels, both engine-provided render loops disabled. [Raw per-run measurements](desktop.json)

| Metric | PixiJS 8.23.0 | Phaser 3.90.0 |
| --- | ---: | ---: |
| Initial encoded response bodies | 118.5 KiB | 321.5 KiB |
| Initial decoded response bodies | 395.8 KiB | 1,193.0 KiB |
| Document and resource entries | 12 | 5 |
| JS heap snapshot, before / after workload | 4.97 / 5.97 MiB | 11.83 / 13.53 MiB |

Use `pnpm run measure` after the production build. Each engine had three fresh browser contexts with alternating engine order, cold resource loads and the service worker blocked. The initial-size total sums same-origin response bodies for the document and assets up to scene readiness, excluding the benchmark helper. SVG source bytes are included in the app bundle. Encoded size reflects what this localhost preview sent, excluding HTTP headers. Decoded size reflects the source bytes the browser received after decompression.

Each run draws 240 frames with the same scripted frog hops, ripples, leaf nudges and light switches. Engine code receives the same sprites, transforms, blend opacity and logical time. Heap readings are two Chromium snapshots with no forced garbage collection.

The raw log includes `requestAnimationFrame` callback intervals and CPU submission timings as diagnostic context. Callback intervals track the browser scheduler. Both adapters were around 4.2 ms on this Windows session and around 16.7 ms in the independent Linux review. CPU submission returns before the GPU finishes. This workload cannot distinguish renderer speed. GPU memory, process RSS, paint completion, input-to-display latency, and physical phone and tablet performance remain unmeasured. Both adapters are pinned to WebGL 1 for the comparison, and Godot was outside the measured scope. [Independent review](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/7#issuecomment-7374721779)

PixiJS loaded a smaller payload and used less JS heap. The independent Linux review of the original build also timed cold startup to `data-ready` at 242 ms for PixiJS and 376 ms for Phaser, using medians of five local SwiftShader runs. That startup result applies to the review setup and is separate from rendering performance. Load and heap evidence support the provisional Alpha default. Vite still warns about Phaser's minified chunk size. [Independent startup measurements](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/7#issuecomment-7374721779)
