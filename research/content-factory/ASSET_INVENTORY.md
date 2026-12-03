# Asset inventory · Living Pond

Sample files are generated research material. “Proposed” denotes work before the owner-facing Alpha. Activity art supplies presentation primitives only. Shared experience and evidence definitions stay with [Issue #11](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/11).

| Group | Generated in this study | Proposed for Alpha |
| --- | --- | --- |
| Surface views | Opaque day and night plates share the shoreline. | Final background review, paint-over corrections, a quiet optional weather variant only if the art and device budgets hold. |
| Underwater view | Third opaque plate, with an independent fish frame and an aligned plant-stem landmark. | Separate plant parts where movement adds meaning, species review for any factual depiction, underwater entry and exit framing. |
| Foreground | One transparent reed frame reused on both edges in the motion study. | Check offscreen sweep, overlap with hit areas, manual tint consistency, and whether a second reed silhouette is worthwhile. |
| Frog | Rest, crouch and air in one atlas with a shared ground anchor. | Landing and optional blink/call poses, adult review of identity and continuity on small screens. |
| Interaction parts | Separate transparent lily pad, golden leaf and fish, with per-frame trim and anchor metadata. | Keep the water ripple runtime-driven and verify it against the scientific prompt. Add simple task props only once optional activity requirements are agreed. |
| Pattern representations | Pencil-plan only. | Distinct silhouette tokens for nature, original short sound pairs for music, and shape-coded pieces for construction. Avoid solving a repeating-unit task by a single color, salience, layout or loudness cue. Owner and instructional reviewers approve the visual grouping before use. |
| Environment and interaction audio | One stylized PCM water tap cue. | Rights-cleared natural water, reeds and frog sources, trimmed loops or one-shots, and separate mixing controls. No natural sound was recorded or imported for the study. |
| Narration and caregiver material | Art-direction text draft only. | Script review, consenting adult take, transcript, language tag, provenance and intentionally optional playback. |
| Review material | Contact sheet, independent sprite animation composed into a short preview, and SHA-256 manifest. | Draw-over notes, device captures, audio QA, and approvals tied to exact hashes. |

## Mobile starting budgets

These are initial constraints to validate on the device floor. They describe assets separately from JS and never substitute for measurements.

| Measure | Proposed starting budget | Evidence for the sample |
| --- | --- | --- |
| Startup media payload | ≤1 MiB for day, core sprites and one cue. Fetch alternate plates after readiness while ensuring required variants are available offline. | Day PNG, atlas PNG/JSON and cue WAV total **229,350 bytes (224.0 KiB)** on disk. |
| Texture availability | One active 960×540 plate and one core 512×512 atlas. Consider further atlases or higher-density art only after physical-device trials. Owner-facing draft cap **12 MiB** for resident scene textures during transition. | One plate plus atlas is **2.98 MiB** at 4 bytes/pixel, before renderer overhead. All three plates plus atlas is **6.93 MiB** on that estimate. These are storage calculations, with no GPU or browser-memory measurement. |
| Atlas packing | File start at 512×512, split by scene if it grows. Use unrotated trimmed frames, 2 px edge extrusion, and a common pose pivot. | Seven recoverable RGBA sprite crops and non-overlapping padded regions verified by the generator. |
| Animation | Target responsive 60 Hz interaction, using 16.7 ms as a starting end-to-end frame budget. Evaluate p95 frame intervals, input latency, dropped frames and memory during interaction on physical low-end devices. | Offline preview is 24 frames at 83 ms each. Its encoded cadence reflects the export recipe. No device performance measurement was taken. |
| Audio | Mono 48 kHz lossless source for one-shots and speech, with small offline delivery encodes after a decode check. Optional ambient bed fades and sits below the cue and narration gains. | 0.480 s mono 48 kHz PCM16 WAV, 46,124 bytes. Sample level does not establish sound pressure on a device. |

For the first runtime integration, try opaque plates as local PNG or lossless WebP and keep the alpha atlas in PNG. Compare decode and edge quality before choosing alternative codecs. Separate art resolution from display DPR, cap decoded texture demand and profile peak residency during day/night or underwater transitions. Compare cache reloads, target readability and touch latency with both sound and reduced motion settings. [PixiJS asset loading](https://pixijs.com/8.x/guides/components/assets) · [WebGL texture and memory guidance](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices)
