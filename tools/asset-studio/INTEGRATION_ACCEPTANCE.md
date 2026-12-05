# Ubuntu integration acceptance for Issue #25

Tested on the owner’s Ubuntu Strix Halo host on 2026-12-05 with Python 3.12.3 and Node 24.22.3. The launch command, API and backup instructions are in [Ubuntu](UBUNTU.md). This workspace uses a new private `/data/asset-studio` registry. Earlier PR implementations and their data remain available for comparison.

## Browser and generation

The Chromium automation used the existing PR #29 authoring GUI. It imported an original lantern reference, submitted an image brief to the installed ComfyUI Qwen Image Edit adapter, reviewed the output, corrected the glaze and manually replaced the selected file. The three revisions share one logical asset ID. It generated and reviewed an interactive WebP flipbook, a keyframe sequence, an MP4 video clip, a procedural chime, and a Qwen TTS spoken instruction with a locally licensed synthetic Flite Kal16 reference. It exercised approval, license clearance, portable project download and SHA-256-checked reimport. The project package omitted the restricted speech. The voice was a synthetic technical fixture.

| Operation | Observed worker wall time |
| --- | ---: |
| Qwen Image Edit lantern candidate | 80.304 s |
| Qwen Image Edit targeted glaze correction | 52.314 s |
| Manual replacement | 0.025 s |
| Interactive flipbook | 0.154 s |
| Keyframe sequence | 0.028 s |
| MP4 clip | 0.491 s |
| Procedural chime | 0.191 s |
| Qwen TTS synthetic phrase | 23.583 s |

The browser run took approximately 2.8 minutes. The measurements cover generation and media preparation on this host. Peak memory was not measured. A second browser test downloaded a licensed runtime chime and imported the project ZIP through a separate Ubuntu GUI into a second registry. The owner review project remains in the local registry. The GUI artifacts and generated media are kept outside Git.

## CLI and storage

The CLI acceptance used the Pillow image adapter independently of browser actions. It took an original reference through a saved brief, two-slot candidate, targeted color correction, approval and license clearance. The unedited slot and the first revision retained their hashes. The test checked separate approval and license failures before runtime export, generated all three ZIP kinds, verified their hashes and imported the project into a second local registry. The receiving registry accepted eight new records and returned the exact same corrected revision. In a repeat run, the two Pillow jobs took 0.061 s and 0.031 s.

Python and Node tests cover the original implementations. Unified tests cover dependency closure, rejecting mismatched bytes and same-ID conflicts, repeat import, review scope across registries, restricted voice withdrawal, private backup, restore and restored voice restrictions. Samples are technical fixtures for owner review. No rights determination for publication follows from these tests.

## Remaining limits

The prototype is single-owner and process-local. Larger transfers need a streaming format or smaller selections. Restricted recordings and generated speech stay in the local privacy boundary. Voice permission revocation cannot recover external copies. Unused blobs may require manual retention decisions later. Image editing, clip assembly and voice conditioning expose only operations tested or declared by the installed adapters. WAN generation is out of scope on this build.
