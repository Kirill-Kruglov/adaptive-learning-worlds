# Desktop renderer comparison

Measured on 2026-12-03 with headless Chrome 158.0.8127.89 on Windows 11 x64, Intel Core i7-14700HX. Both contexts reported WebGL 1 through ANGLE/D3D11 on the integrated Intel UHD GPU. The browser did not use the laptop's discrete GPU. Viewport 1180×820 CSS pixels, device pixel ratio 1, canvas 960×540 pixels, both engine-provided render loops disabled. [Raw per-run measurements](desktop.json)

| Metric | PixiJS 8.23.0 | Phaser 3.90.0 |
| --- | ---: | ---: |
| Initial encoded response bodies | 118.3 KiB | 321.3 KiB |
| Initial decoded response bodies | 395.2 KiB | 1,192.3 KiB |
| Document and resource entries | 12 | 5 |
| RAF frame interval, median / p95 | 4.2 / 4.3 ms | 4.2 / 4.3 ms |
| JS projection and render submission, median / p95 | 0.1 / 0.3 ms | 0.1 / 0.2 ms |
| Intervals over 25 ms across three runs | 0 of 717 | 0 of 717 |
| JS heap snapshot, before / after workload | 4.96 / 5.98 MiB | 11.81 / 13.50 MiB |

Use `pnpm run measure` after the production build. Each engine had three fresh browser contexts with alternating engine order, cold resource loads and the service worker blocked. The initial-size total sums same-origin response bodies for the document and assets up to scene readiness, excluding the benchmark helper. SVG source bytes are included in the app bundle. Encoded size reflects what this localhost preview sent, excluding HTTP headers. Decoded size reflects the source bytes the browser received after decompression.

Each run draws 240 frames with the same scripted frog hops, ripples, leaf nudges and light switches. Engine code receives the same sprites, transforms, blend opacity and logical time. The frame interval uses successive `requestAnimationFrame` timestamps, and the submission measure times scene projection and the draw call on the main thread. Timing columns report medians of the three per-run statistics. RAF pace reflects this Chrome session's scheduling and refresh conditions. CPU submission does not wait for the GPU, and heap readings are two Chromium snapshots, with no forced garbage collection. GPU memory, process RSS, paint completion and input-to-display latency were unmeasured.

PixiJS loaded a smaller payload and used less JS heap in this spike. The tiny, matched workload showed similar frame pacing. Vite warned about Phaser's minified chunk size. This compares the selected JS package versions and adapters for one scene. Emulated touch verified behavior on the desktop browser. Physical phone, tablet and low-end device performance and Godot remain unmeasured.
