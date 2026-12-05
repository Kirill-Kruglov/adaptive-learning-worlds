# Asset Studio M1 architecture decision

**Status** · Provisional for Issue #25 and subject to owner review.

## Browser workbench and one operations layer

The GUI is a standalone local Node service with a browser frontend. Both the GUI and agents call `/api`. The project service validates operations, freezes the brief and profile versions, schedules jobs and records decisions. Running the GUI requires neither a package install nor an active model. The Playwright dependency is for tests only. A native or bundled desktop shell could improve distribution later at the cost of another runtime and packaging workflow. The prototype uses the installed browser and its native media controls. Media decoding depends on that browser.

`MockWorker` provides deterministic samples and portable failures in tests. `UbuntuWorker` resolves supported reference roles from the worker, maps local immutable IDs to v1 records, and verifies bytes before importing outputs. Stable machine identifiers allow the worker to reuse a pinned profile after Studio restarts while the GUI keeps the author's display name. Studio marks interrupted local jobs as failed and can submit their briefs again. Resumable reattachment and remote job reconciliation would need durable transport job IDs and idempotent submission. Worker cancellation is cooperative. Local and worker review records are written in separate systems, so a mid-operation failure can require retrying the review.

Review and preservation apply to the exact revision and its files. Targeted corrections preserve both the prior revision and its unchanged slots. Local originals and worker delivery files have different purposes. The Studio authoring manifest has its own identifier and keeps local originals. The coordinated runtime manifest contains worker-generated WebP, Ogg or MP4 derivatives and accompanies exact approved worker revisions. Studio verifies the worker manifest and media, then writes those verified entries to a clean ZIP. Reproducible packaging verifies inputs and bytes. The same prompt and seed need compatible models and tool versions to reproduce generation.

## Local storage and Issue #26

The initial storage provider keeps private, single-writer local projects. Blob paths are content-addressed and segregated by access class. The complete project catalog persists in an atomic versioned index. Private voice authorization and reference material depend on local OS access controls. There is no multi-user role system or browser-to-Drive link.

[Issue #26 coordination](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/26#issuecomment-7433283389) proposes explicit transfers of immutable versions and SHA-256 verified manifests. Keep Drive credentials outside the repository and retain exclusive access for restricted voice records. A future provider should stage and verify approved artifacts, keep local queues private, and surface transfer conflicts. An automatically mirrored mutable index would introduce conflicting authors and partial copies. Sharing policy, owner setup and quota remain decisions for Issue #26.

## Media provenance

The mock renderer creates original synthetic images, GIF frames and WAV tones using code in this application. The video and Opus test clips are synthetic FFmpeg fixtures. They carry no speaker recording, third-party character, model output or child data. Reuse within the project follows repository terms. Authored inputs and provider outputs retain their independently recorded source and rights. Review is a human decision and the application records rights fields as claims.

## Ubuntu integration after the independent review in PR #27

The review of PRs #28 and #29 found separate revision, review and recovery authorities in the worker and GUI. The Ubuntu path gives the Python worker ownership of the local registry and retains the Node GUI as a localhost proxy. The original GUI mock, bridge, and standalone worker remain available as regression baselines. Keeping the Node index as the authority would require Python callers to use Node for their commits. A separate registry process would add service coordination to a single-workstation workflow. Retaining both authorities would leave cancellation, review and recovery dependent on a sequence of writes across services.

SQLite transactions group registry updates and the filesystem holds content-addressed media. This keeps backups inspectable and ordinary transfers independent of workstation paths. An interrupted write can leave a harmless unreferenced blob. There is no automatic blob collection in this slice. Local portable ZIPs validate identity, immutable revisions and byte hashes on import. Approval and rights clearance attach to exact revisions in the receiving registry. Local private backup preserves consent history and registry identity for disaster recovery.

The owner designated Ubuntu Strix Halo as the development and generation host and reserves Windows for CUDA or Windows-specific workloads. Cross-machine transfers use manually exchanged packages. Google Drive and synchronization are deferred. Comfy Qwen image editing, Qwen TTS, procedural audio and pose assembly are verified adapters for owner review. This decision leaves model selection open.
