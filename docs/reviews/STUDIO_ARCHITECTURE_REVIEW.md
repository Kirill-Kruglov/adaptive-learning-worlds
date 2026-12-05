# Independent architecture review: Studio milestones M1–M3

**Status:** independent review, not a decision. **Date:** 2026-12-05. **Scope:** [STUDIO_MILESTONES.md](../STUDIO_MILESTONES.md), Issue #25 (M1 Asset Studio) and Issue #26 (shared media storage), including the two coordination comments on each issue as of this date.
**Baseline:** `main` at `b089027`. Supporting context: [ARCHITECTURE](../ARCHITECTURE.md), [VISUAL_REPRESENTATIONS](../VISUAL_REPRESENTATIONS.md), [WORLD_FIRST_DESIGN](../WORLD_FIRST_DESIGN.md), [CONTRIBUTOR_TRUST](../CONTRIBUTOR_TRUST.md), [SAFETY_AND_PRIVACY](../SAFETY_AND_PRIVACY.md), the content-factory study in `research/content-factory/` and the Ubuntu inventory in `research/infrastructure/platforms/strix-halo-ubuntu/REPORT.md`.

This review proposes no platform and contains no implementation. It tells the owner and the two M1 implementers (Ubuntu worker, Windows authoring UI) where the proposed design is likely to cost them later, and what M1 has to prove. Every recommendation is a proposal for owner review.

**Evidence conventions.** **[V]** means checked against a primary source on 2026-12-05: the repository's own LICENSE file through the GitHub API, the Hugging Face model card's license field through the Hub API, or the linked specification. **[R]** means already recorded in this repository. **[J]** marks reviewer judgment. None of this is legal advice. License observations show what each project declares, not whether a given use is cleared.

---

## 1. Summary

The three-milestone split is sound. Asset production, object assembly and world composition carry different risks and have different users, and gating them separately is the right call. The M1 coordination already gets several hard things right. Revisions are immutable and content-addressed by SHA-256. Review records attach to exact revisions. Reference roles are typed and capability-declared. Voice references have their own access class. Storage is kept separate from the protocol, and nothing depends on Drive at runtime.

The main risks are omissions, not over-engineering. These are the ten that matter most, ranked by how expensive they become if left until after M1:

| # | Finding | Severity | Section |
|---|---|---|---|
| 1 | Two services would mint revisions: the worker for generated ones and the authoring service for manual children. Nothing yet owns the revision graph. | High | 3.1 |
| 2 | Revisions have no stable logical asset ID, no approval pointer and no lock semantics. M2 will have nothing stable to bind to. | High | 3.2 |
| 3 | Consent revocation for voices conflicts with "immutable" and "no destructive cleanup". Derived speaker data (clone prompts, embeddings, caches) is not yet classed as restricted. | High (legal/ethical) | 3.6 |
| 4 | Hashes are taken over re-serialized JSON. Python and the Windows stack will produce different bytes for the same document. | High | 3.7 |
| 5 | "Animation" covers generated video, frame sequences and rigs, but only frame sequences or rigs can drive interactive states. | High for M2 | 3.4 |
| 6 | No asset-kind contracts. "Slots" exist, but no kind says which slots and metadata a sprite, loop or speech line must carry. | Medium-High | 3.2 |
| 7 | Licenses don't propagate from model components to outputs to exports. Several plausible audio models are non-commercial. | Medium-High | 3.10, 4.3 |
| 8 | The cross-machine transport is unspecified. The worker API is loopback on Ubuntu, but the UI runs on Windows. | Medium | 3.1 |
| 9 | Drive scope: `drive.file` cannot see an owner-created folder unless it was opened through a picker, and the full `drive` scope is Restricted. | Medium | 3.8 |
| 10 | The stack has gaps against M1 acceptance. There is no local sound-effect or music generator with a clear license. Qwen3-TTS Base needs a reference voice for every take. | Medium (scope) | 3.5 |

The biggest cost driver for M2/M3 is not on this list because it is not an M1 defect. It is the decision whether to **build custom visual editors** (state machines, timelines, spatial and event-condition-action editors) or to **adopt or embed an existing open editor**. That needs an ADR before any M2 code. See §6.

---

## 2. What the proposal gets right

These should be kept. They are listed so that later refactoring doesn't erode them.

- Immutable revisions with parent links, and review records kept outside the revision, as `CONTRIBUTOR_TRUST.md` requires ("attach approvals to exact content hashes") [R].
- Typed reference roles reported per operation by `GET /capabilities`, with unsupported modes reported explicitly instead of silently dropped [R].
- Restricted references are never served by the normal media endpoints and are never packaged [R].
- Generation and packaging are separated, and the doc explicitly says packaging must be reproducible while generation need not be [R].
- One API for the GUI and for agents, and the editor works with no AI at all [R].
- Local filesystem first, Drive later, with Drive as transfer and archive only and no shared mutable database [R].
- The scope is restrained: no plugin marketplace, no multi-tenant service, no new large downloads.

---

## 3. Findings by focus area

Each finding is labelled as a **trap** (the current direction leads to a costly problem), a **missing abstraction**, or an **unnecessary abstraction**.

### 3.1 Authority, topology and the job model

**Trap: two revision authorities.** In the coordination comments, the worker creates revisions from jobs (`GET /revisions/{id}`). The Windows authoring service also creates "manual child" revisions and holds the workspace index. With two minting services, a parent link can point into the other store, IDs can collide or diverge, and no single view shows the whole lineage of an asset. Reviews and exports would then have to query two systems.

*Recommendation [J]:* pick one owner of the revision graph before writing code. The simpler choice is to make the **authoring service the store** for revisions, reviews, approvals and packages, and to make the **worker an executor**. A job produces *output blobs plus a generation record* (recipe, component hashes, timings, failures). The store ingests that result as a new revision. The worker keeps only a bounded job cache. That keeps the worker replaceable, and a second worker or a Windows-local backend needs no change to the graph. If the owner prefers the worker as the store, the authoring service must never mint revisions and must call the worker for manual imports as well.

**Trap: "loopback" across two machines.** The worker API is loopback-only on Ubuntu, and the authoring UI runs on Windows. Something has to carry the traffic. *Recommendation:* an SSH local port forward from Windows to the Ubuntu loopback port. It needs no host configuration change, it is authenticated by existing SSH keys, and nothing is exposed on the LAN. Write the bridge down explicitly. Do not bind the worker to `0.0.0.0`.

**Missing: idempotency and admission control.** Agents retry. Without an `Idempotency-Key` on `POST /jobs` and `POST /imports`, one retried request creates two GPU jobs or two imports. The GPU is also shared. The inventory records a permanent 25 GiB llama-server, about 35 GiB peak for Qwen-Image-Edit and about 33 GiB for Wan I2V, against a 91.6 GiB GTT limit [R]. The queue should know each backend's declared memory class and run one heavy job at a time. Without that, a second job fails partway through with an out-of-memory error that the UI cannot explain.

**Trap: ComfyUI cancellation is global.** ComfyUI's `POST /interrupt` stops whatever is executing, and pending items are removed through `POST /queue` [V: docs.comfy.org comms_routes]. If the worker shares a ComfyUI instance with another project (the inventory notes the existing ComfyUI checkout belongs to "other local project" [R]), cancelling one Studio job can kill someone else's work. Use a dedicated ComfyUI container per worker, as the benchmarks did [R], and map Studio job IDs to ComfyUI `prompt_id`s.

**Unnecessary [J]:** a distributed task queue (Celery, Redis, RabbitMQ), a workflow engine on top of ComfyUI (ComfyUI already is one), microservices per media type, GraphQL, or an event-sourcing framework. An in-process queue backed by SQLite or the existing JSON store is enough for one GPU and one owner.

### 3.2 Asset identity, kinds and contracts

**Missing: logical asset identity.** A revision chain without a name is unusable once M2 exists. M2 needs to say "the frog's *idle* animation", and that should survive a re-approval. Proposed minimal concepts [J]:

| Concept | Mutable? | Purpose |
|---|---|---|
| **Asset** `asset_id`, `kind`, `kind_version`, display name | metadata only | Stable logical identity. Never reused. |
| **Revision** `revision_id`, `asset_id`, parents, slots → blob SHA-256, generation or import record | immutable | One concrete candidate. Allow several parents for merges or composites. |
| **Review** `revision_id`, reviewer role, decision, notes, viewed derivative hash | append-only | A judgment about exactly the bytes that were reviewed. |
| **Approval / channel** `asset_id` → `revision_id`, by whom, when | append-only log, latest wins | "Currently approved" is computed from the log, never written in place. |
| **Package lock** a list of exact `revision_id`s and blob hashes | immutable | What M2 and the runtime consume, like a dependency lockfile. |

M2 objects then reference `asset_id` in authoring and the package lock pins exact revisions, the same split as `package.json` and its lockfile. Without it, M2 must choose between pinning raw revision IDs (every art fix forces object edits) and binding by filename (no integrity).

**Missing: asset-kind contracts.** Typed slots exist, but nothing says what a valid *sprite* or *speech line* is. Proposed M1 kinds, each with a small versioned JSON Schema [J]:

| Kind | Required slots and metadata |
|---|---|
| `image.still` | master raster, pixel size, color space |
| `image.sprite` | straight-alpha raster, pivot (normalized, Y-down, untrimmed canvas), named anchors, trim rect |
| `animation.frames` | ordered frames or atlas, per-frame duration in rational time, loop mode, registration pivot, named clips |
| `media.clip` | video file, frame rate and duration as rationals, alpha yes/no, *non-interactive by contract* |
| `audio.sfx` / `audio.loop` | mono or stereo PCM master, sample rate, loop points, integrated loudness and true peak (measured) |
| `audio.speech` | PCM master, locale (BCP 47), transcript, script line ID, voice profile version, consent grant ID, captions (WebVTT) |

Pivots, anchors and the `untrimmed canvas` convention match what the content-factory study and the #22 handoff already agreed [R], so the contract formalizes existing practice rather than inventing it. **Hit regions, states and behavior stay out of M1 kinds.** They belong to M2 objects, which refer to asset coordinate spaces.

**Contract versioning [J].** Keep three version axes separate:

1. the API envelope (`alw.asset-studio.api.v1`),
2. document schemas (`revision.v1`, `package.v1`), and
3. kind schemas (`image.sprite.v1`).

Use JSON Schema 2020-12 files in the repo with valid and invalid fixtures that both implementations test against. Unknown fields: ignore them in descriptive metadata. Reject unknown values in *security-relevant* fields (`access_class`, `consent_basis`, license gate), so an older client cannot silently downgrade a restriction.

**Unnecessary [J]:** a general-purpose ontology of asset types, inheritance between kinds, or OpenAssetIO-style resolver plugins (§4). Five or six kinds cover M1.

### 3.3 Reference-conditioned generation and iterative revision

**Strong as proposed:** typed roles, declared capabilities, explicit unsupported modes.

**Trap: "honored" is not "accepted".** A backend can accept a reference and ignore most of it. The Studio cannot verify conditioning. It can only record what it passed. *Recommendation:* record the exact executed graph (the ComfyUI API-format prompt JSON as a blob), with every input hash bound to its node. Present roles as "passed to the backend", not as "the result follows this reference". Where a role is lossy or emulated (for example, a style reference merely concatenated into a multi-image edit), the capability should say so with a `fidelity: native|emulated` hint.

**Missing: structured revision requests.** "Targeted correction" in the M1 acceptance needs a machine-readable form, so that a human in the GUI and an agent through the API produce the same thing:

```json
{ "parent_revision_id": "…", "target_slot": "master",
  "region": { "mask_blob": "sha256:…" },
  "instruction": "close the frog's left eye",
  "preserve": ["outside_region", "palette", "silhouette"] }
```

Masks are blobs like any other input, so a mask painted in the GUI and one supplied by an agent are equivalent. `preserve` is checkable for raster edits: measure the change outside the mask (acceptance test T-07). For image editing, a region tool such as Annotorious (BSD-3-Clause [V]) in the web UI avoids writing a custom mask editor for rectangles and polygons.

**Trap: linear history.** Iteration branches. The owner tries two corrections from the same parent and compares them. The data model already allows this, since parents are just links. The UI must show siblings, not only "previous/next".

**Unnecessary [J]:** a custom node graph editor. Reference and recipe templates should be data (ComfyUI API graphs with named parameter slots), not a new graph language.

### 3.4 Animation representations and future cutscenes

**Trap: treating generated video as animation.** Wan2.1 I2V produces about 2 s of 832×480 video per ~205 s warm run, with no alpha [R]. That is useful for storyboards, ambient loops and non-interactive cutscene shots. It cannot drive an interactive frog that must loop *idle*, then transition to *jump* from a stable pivot, over any background. Distinguish four representations from the start [J]:

| Representation | Interactive? | M1 source | Notes |
|---|---|---|---|
| `media.clip` (video) | No | Wan I2V, import | Cutscene shots, ambience. Alpha needs separate matting. |
| `animation.frames` (flipbook) | Yes | author-drawn key poses, frames extracted from a clip, import | Needs registration, alpha, loop points. The content-factory atlas is already this shape [R]. |
| cutout or skeletal rig | Yes | **import only** in M1 | Parts, bones, keys. Tool choice is an M2 decision (§6). |
| procedural or parametric | Yes | runtime code (for example the ripple) | Not an asset. It's a behavior with presentation parameters. |

Video → frames → matte → registered flipbook is a research pipeline, not an M1 promise. BiRefNet (MIT [V], already in the HF cache [R]) can matte frames, but per-frame matting tends to flicker and needs review. Qwen-Image-Layered (Apache-2.0 [V]) decomposes an image into RGBA layers [V: model card]. That is directly relevant to producing cutout parts for M2 rigs, but it is not on the host, so it needs download approval.

**For cutscenes (M2), adopt a time model now [J].** Store durations and frame times as *rationals* (value + rate) instead of floating-point seconds, as OpenTimelineIO does with `RationalTime(value, rate)` [V]. Mixed 16 fps generated clips, 24/30/60 fps runtime and 48 kHz audio then line up without drift. Give `animation.frames` and `media.clip` rational timing in M1 so M2 doesn't have to migrate.

### 3.5 Audio and authorized voice synthesis

**Gap against the M1 acceptance.** "Generate … sound" has no local generator with a clear license. The inventory lists no music or sound-effect model [R]. The obvious downloadable candidates are non-commercial or custom-licensed: MusicGen and AudioGen weights are CC-BY-NC-4.0, and Stable Audio Open 1.0 and small are gated under a Stability community license [V]. ACE-Step's code is Apache-2.0 (v1) or MIT (1.5) [V], but its weight licenses were not verified here. *Recommendation:* in M1, satisfy "sound" with procedural or DSP synthesis (as the content-factory water cue already does [R]) plus import of cleared recordings. Treat generative sound effects and music as a capability that reports *unavailable* until the owner approves a model and its license.

**Gap: Qwen3-TTS Base clones only.** The installed model is `Qwen3-TTS-12Hz-1.7B-Base`, used in voice-clone mode [R]. Every take needs a reference voice. The benchmark reference voice is explicitly excluded from project use [R]. So M1 speech needs one of the following, and it is an owner decision:

- (a) a consenting adult's recording with a written grant. This is the baseline in `WORKFLOW.md` [R].
- (b) download approval for `Qwen3-TTS-12Hz-1.7B-VoiceDesign` or `-CustomVoice`, both Apache-2.0 [V]. VoiceDesign creates a voice from a text description, which avoids cloning any real person.
- (c) an OS stock voice, after its terms are checked [R].

F5-TTS code is MIT, but its published weights are **CC-BY-NC-4.0** [V], so exclude it from production paths. The original Piper repository is archived. Its successor `piper1-gpl` is GPL-3.0 [V], and individual voices carry dataset-specific terms that need per-voice review.

**Missing: the full consent lifecycle.** A grant record should hold:

- speaker pseudonym (no real identity in Git),
- permitted uses, locales and products,
- synthesis permitted yes/no,
- term and expiry,
- revocation contact,
- evidence location (outside Git, access-controlled), and
- the voice profile versions it covers.

Jobs must cite a valid grant, and export must refuse speech whose grant is revoked or expired.

**Trap: derived speaker data leaking into general storage.** Restricting the raw reference clip is not enough. Qwen3-TTS builds a voice-clone prompt from the reference (measured at 1.7–3.2 s to build [R]). Speaker embeddings, cached prompt tensors, ASR transcripts of the reference and any speaker-verification embeddings are derived biometric data. All of them must live in the restricted class and must never appear in job logs, error messages or revision provenance. Only hashes and the grant ID belong there.

**Policy suggestions [J]:** no child voices, ever, as reference or target. Do not use InfiniteTalk (audio-driven talking heads, Apache-2.0 [V]) with any real person's likeness or voice. Mark synthetic speech as synthetic in metadata (§3.10). AudioSeal (MIT code and weights [V]) is a candidate inaudible watermark for synthetic speech if the owner wants machine-detectable marking.

**Review usability:** A/B comparison of audio must be **loudness-matched**, because the louder take nearly always sounds "better". Measure integrated loudness (ffmpeg `ebur128` is already used in WORKFLOW.md [R]) and normalize *playback*, not the master.

### 3.6 Immutability vs. revocation, deletion and retention

**Trap.** M1 says revisions are immutable, Issue #26 says "no destructive cleanup", and consent must still be revocable. CONTRIBUTOR_TRUST also requires a revocation path [R]. Those cannot all hold literally. Specify now [J]:

- **Withdrawal** is an append-only record (`revision withdrawn: reason, by, date`) that blocks export and preview. Bytes may remain. This covers ordinary rejections and rights problems.
- **Purge** is the one destructive operation. The owner triggers it explicitly, for consent revocation or legal demand, it covers named blobs in every local store and Drive copy, and it leaves a tombstone with the hash and reason (not the content). Consider per-grant encryption of restricted blobs. Deleting the key ("crypto-shredding") then covers copies that cannot be found.
- **Exported packages** that contain withdrawn content are listed in a revocation list that runtimes and later packagers check. This is the "revocation lists and rollback paths" CONTRIBUTOR_TRUST already asks for [R].
- **Garbage collection** of unreferenced general blobs stays manual and dry-run-first. It is not needed in M1.

**Recommendation for #26:** in M1, do not sync restricted voice references to Drive at all. Revisit only after the consent policy and Drive access model exist.

### 3.7 Integrity and reproducibility

**Trap: hashing re-serialized JSON across languages.** If the Ubuntu worker hashes `json.dumps(…, sort_keys=True)` output (an early local draft did) and the Windows side re-serializes in JS or .NET, the same document can hash differently. Number formatting (`1.0` vs `1`, exponents), key ordering for non-ASCII keys and escaping all vary. Two compatible fixes [J]:

1. **Hash the stored bytes and never re-serialize.** A revision document is written once and its hash is the SHA-256 of exactly those bytes. Readers parse but never re-emit it for hashing. This is the simplest option.
2. If canonical re-serialization is unavoidable, use **RFC 8785 (JCS)**. It formats numbers per ECMAScript and sorts keys by UTF-16 code units [V], and implementations exist for Python, JS and .NET. Restrict documents to integers and strings where possible.

Also add a `.gitattributes` rule (`*.json -text` for hashed fixtures and manifests, or `eol=lf`). Otherwise Git on Windows with `core.autocrlf` changes fixture bytes and the cross-platform hash tests fail spuriously.

**Distinguish three reproducibility claims [J]:**

| Claim | Achievable? | How to state it |
|---|---|---|
| Regeneration of identical pixels or audio from a recipe | Not across GPUs, ROCm versions or drivers. Not even guaranteed on the same machine. | "Recipe recorded." Never "reproducible". |
| Derivative encoding (WebP or Opus from a master) | Only with pinned encoder builds. The content-factory study already notes this [R]. | Store derivatives as immutable blobs too, with tool versions recorded. |
| Packaging from approved revisions | Yes, byte-identical | Deterministic archive (below) plus acceptance test T-12. |

**Deterministic packages:** sorted entry order, fixed timestamps, fixed permissions and no extra fields. Use the ZIP **STORE** method, since media is already compressed, so zlib versions cannot change bytes. Use a manifest in the spirit of BagIt (RFC 8493), with a payload manifest of `sha256 path` lines and a tag manifest covering the metadata files [V]. Adopting BagIt's layout costs nothing and gives existing validators. A full BagIt profile is optional.

**Windows filename traps:** package entry names should be generated, not author-supplied. Use ASCII, lowercase, NFC, no reserved device names (`CON`, `NUL` …), no trailing dots or spaces, and a short total path. Display names stay in metadata.

### 3.8 Storage, synchronization and Google Drive

**Sync model [J].** All shared state should be either an immutable blob or an append-only record (revisions, reviews, approvals, withdrawals, grants), each with a globally unique ID and an origin device. Syncing then means a set union. "Current approved revision" and similar views are derived. Conflicts, such as two devices approving different revisions of one asset, become *visible facts to resolve*, not overwrites. This needs no database server and no CRDT library.

**Drive access scope: owner decision needed.**

- The `drive.file` scope is non-sensitive and recommended. It covers only files the app created, or files the user opened or shared with the app through the Google Picker [V: Google Drive API scopes guide]. rclone documents the same limit for its `drive.file` mode [V].
- The full `drive` scope is classed as **Restricted** [V]. That grants a local tool access to every file in the owner's Drive.

An "owner-created private root" is therefore *invisible* under `drive.file` unless the owner opens it through a picker flow. The options are:

- (a) the tool creates its own root folder under `drive.file` (smallest privilege; the owner then sees it in their Drive),
- (b) a picker step once, to grant the owner-created folder, or
- (c) the full scope plus rclone's `root_folder_id`, which is convenient but broad.

The reviewer recommends (a).

**Other Drive properties to design around:**

- Drive allows duplicate names in one folder (rclone documents this and provides `dedupe` [V]). Name objects by hash and check for existence before create.
- Drive exposes `md5Checksum`, `sha1Checksum` and `sha256Checksum` for binary files stored in Drive [V]. Verify the remote SHA-256 after every upload instead of trusting the transfer.
- There is no multi-file atomic commit. Use **manifest-last**: upload blobs, verify each checksum, then upload the package manifest. Readers trust only packages whose manifest exists and every listed blob verifies.
- Resumable upload sessions expire after one week [V].
- Quota: report `about.storageQuota` before large transfers.

**Replace the custom Drive adapter with rclone [J].** rclone is MIT [V]. It supports MD5, SHA1 and SHA256 on Drive (with a caveat for some older files), chunked uploads, `--immutable` (treat files as immutable and refuse modification) and `check` [V]. That covers most of #26's transfer requirements. A thin Studio adapter would call `rclone copy --immutable --checksum` and then verify. rclone is not on the host [R], so it needs owner approval as a project-local binary. Until then, the local filesystem backend is enough for M1, as the milestone doc already says.

**Unnecessary [J]:** a general "storage provider SDK" with many backends (rclone already has them), DVC (Apache-2.0 [V], but it duplicates the CAS and couples to Git workflows), tus resumable upload servers, or a mutable database on Drive.

### 3.9 Human and agent parity, and access control

The API-first approach is right. Parity also means agents must not have *more* power than the GUI, and the GUI must not have operations agents can't express [J]:

- Every GUI action maps to one documented API call. The CLI is a thin client of the same API, not a second implementation. A future MCP adapter is generated from, or thinly wraps, the same OpenAPI document. MCP is now Apache-2.0, transitioning from MIT [V].
- Every record carries an **actor**: `human:owner` or `agent:<pseudonym>`, never personal identifiers.
- **Policy, not plumbing:** agents may generate, import, review (as *advisory* reviews) and package *drafts*. Only a human principal can record an *approval* or *publish* a package, and only a human can create or revoke a voice grant. This follows CONTRIBUTOR_TRUST's separation of author and reviewer [R].
- **Scoped local tokens:** an agent token cannot read restricted blobs, cannot approve, and cannot purge. With one local owner this is cheap, and it prevents an agent from exfiltrating a voice reference through a "debug" call.
- Errors carry stable `code`s (already proposed) **and** a human-readable message suited to a non-programmer, because both audiences read the same response.

**Unnecessary [J]:** multi-user RBAC, organizations, SSO or an identity provider in M1.

### 3.10 Licensing and provenance

**Missing: license propagation.**

1. Each backend capability declares its *components*: base weights, LoRA, text encoder, VAE, custom nodes and the inference code, each with license ID and source URL.
2. Each job record copies them.
3. Each revision inherits the union.
4. Export applies a **gate**: block `NC`, `unknown`, or custom licenses the owner hasn't accepted.

ComfyUI usually loads *repackaged* weights. For example, `Comfy-Org/Qwen-Image-Edit` and `Comfy-Org/Wan-2.1` are tagged Apache-2.0 on the Hub [V], but the license must be traced to the upstream card and recorded per file hash. Use SPDX identifiers where they exist. Model a custom license as `LicenseRef-<name>` with the URL and the date it was checked.

**Provenance vocabulary [J].** Don't invent one.

- Map the record to **W3C PROV-O**, a W3C Recommendation since 30 April 2013 [V]: revision = `prov:Entity`, job or import = `prov:Activity`, actor or backend = `prov:Agent`, with `wasGeneratedBy`, `used`, `wasDerivedFrom` and `wasAttributedTo`. A JSON shape that maps 1:1 is enough. No RDF is needed.
- Record an **IPTC Digital Source Type** per revision [V], for example:
  - `trainedAlgorithmicMedia` ("Created using Generative AI")
  - `compositeWithTrainedAlgorithmicMedia` ("Edited using Generative AI")
  - `compositeSynthetic` ("Composite including generative AI elements")
  - `humanEdits`
  - `digitalCapture`
  - `algorithmicMedia` (for procedural sound)
- For exported media, **C2PA** manifests can be embedded or stored as an external `.c2pa` sidecar next to the asset [V: C2PA 2.2 §11.4, external manifests]. `c2pa-rs` is MIT/Apache-2.0 [V]. Not needed for M1 acceptance, but keep the fields so a later C2PA export is mechanical.

**Regulatory note (needs legal review).** EU AI Act Art. 50(2) requires providers of systems generating synthetic audio, image or video to mark outputs in a machine-readable, detectable way. It applies from 2 August 2026. The implementation timeline cites 2 December 2026 for systems already on the market [V: artificialintelligenceact.eu, timeline last updated 31 Aug 2026]. Whether and how it applies to a private, unpublished authoring tool, and to the open-source project later, is for the owner and legal counsel. Recording digital source type now is low-cost preparation either way.

**Open owner question.** The project license is undecided [R], and copyright in purely AI-generated output is uncertain in several jurisdictions. That affects what the "license" field of a generated revision can even claim. Until decided, record *facts* (model terms, human contributions, inputs) and leave the outgoing license as `pending-owner-decision`.

### 3.11 Usability for non-programmer authors

- **Vocabulary:** the UI should say *version* (not revision), *files* (not slots), *style guide* and *character sheet* (not profile), *generator* (not backend), and *send for approval / approve*. Keep the technical names in the API.
- **Capability-driven forms:** disable a reference drop zone the selected generator can't use, and say why ("this generator can't follow a motion reference"). Don't accept the input and then fail.
- **Long jobs need honest status:** queue position, phase, elapsed time and a measured typical duration for that backend (45 s per image and 205 s per clip [R]). Notify on completion. Cancelling should always work.
- **Comparison:** side-by-side and overlay or slider at identical scale, a flip-through of siblings, loudness-matched audio A/B, and an optional blind "A vs B" for the owner's own preference checks.
- **Manual editing without an in-app editor:** "Edit in GIMP / Inkscape → re-import as new version" (both installed [R]) should be one action, with the edited file becoming a child revision whose parent is the one exported. Don't build a paint program.
- **Plain-language failures:** "The generator ran out of GPU memory because another large model is loaded. Try again later or ask the owner." Not just `{code: "OOM"}`.
- Acceptance T-16 asks the owner to finish the workflow without a terminal and without reading developer docs.

### 3.12 Style and character consistency

**Trap: a profile that is a prompt string.** Prompts don't transfer between models and don't pin identity. A **style guide** or **character sheet** version should be a bundle [J]:

- canonical reference images (model sheet with turnaround, expressions and key poses),
- palette,
- do/don't notes,
- prompt fragments per backend,
- an optional trained adapter (a LoRA is itself an asset revision, with its training-set lineage and license), and
- a small **evaluation set**: 4–8 fixed briefs re-run whenever the profile changes.

"Calibration" means running that set and having a human approve the contact sheet. Embedding-similarity scores can be shown as *advisory* signals. DINOv3, a natural choice, uses a custom gated Meta license [V], so check it first. Such scores must never gate approval on their own.

**Separate presentation identity from semantic identity [J].** A *character sheet* is presentation. The *frog entity* (what it is, what it does, what it means scientifically) is an M2 object that can have several presentation packs, as VISUAL_REPRESENTATIONS already requires [R]. Don't let the M1 profile acquire behavior fields.

Jobs pin profile versions (already proposed). Changing a profile never alters existing revisions. It only marks them "made with an older sheet", so the owner can choose to regenerate.

Training tools for later adapters: ai-toolkit (MIT [V]) and musubi-tuner (Apache-2.0 per its README [V]; GitHub detects no license file). Not M1.

### 3.13 Extensibility

**Right-sized extension points for M1 [J]:**

1. a **backend adapter** interface, roughly `capabilities()`, `submit(job) → outputs + record` and `cancel(id)`, with ComfyUI graphs as data templates,
2. **kind schemas**, and
3. **export profiles** (for example "PixiJS atlas", "plain files").

That is all M1 needs.

**Unnecessary now:** a plugin loader, a third-party extension SDK, an extension marketplace, or a scripting sandbox. M2 calls for a "sandboxed extension mechanism". Defer its technology choice (WebAssembly via Extism, BSD-3-Clause [V], or an embedded JS engine) until declarative behaviors have been tried and their limits are known. Each sandbox is a permanent security surface for child-facing content.

### 3.14 Coupling to the observation contract (forward-looking)

M1 has no learner observations, and that's correct. M2 objects will emit actions that the runtime records under the provisional interop contract (`event_id`, `session_id`, `sequence`, `experience_id`, `action`, `object_id` …) [R, AGENTS.md]. Object Studio therefore must not invent a second action vocabulary. Object event names should *be*, or map explicitly to, observation `action` values. Coordinate this with Issue #11 before M2.

---

## 4. Open-source components that could replace custom work

Recommendations:

- **Adopt**: use as-is.
- **Backend**: run as a separate process behind an adapter.
- **Borrow**: copy the format or pattern, not the code.
- **Evaluate**: decide before M2.
- **Avoid**: not suitable.

Licenses were verified on 2026-12-05 from the repository LICENSE through the GitHub API, or the Hugging Face card [V]. "Last push" shows activity. Nothing below has been downloaded or installed.

### 4.1 Generation, editing and review tooling

| Component | License [V] | Last push | Recommendation | Why |
|---|---|---|---|---|
| ComfyUI | GPL-3.0 | 2026-12-05 | **Backend** (already present) | Documented HTTP API: `POST /prompt`, `GET /history/{id}`, `GET /view`, `POST /upload/image`, `POST /upload/mask`, `POST /interrupt`, `/ws` progress [V]. Keep it a separate process. If Studio is ever distributed, get a legal view on GPL interaction. |
| InvokeAI | Apache-2.0 | 2026-12-05 | **Evaluate** as an optional manual-edit app | Mature non-programmer image canvas with inpainting and references. Support for the installed Qwen-Image stack on ROCm is not verified. Installing it is a large download (needs approval). Doesn't cover audio, speech or provenance. |
| Krita + krita-ai-diffusion | GPL-3.0 (plugin) | 2026-12-04 | **Evaluate** (later) | Painting with regional generation through a ComfyUI backend, a strong fit for "manual edit + targeted correction". Krita is not on the host [R]. |
| GIMP 3.2.8, Inkscape 1.2.2 | (installed) | n/a | **Adopt** for manual edits | Already installed [R]. Use as an external editor round-trip and don't build a paint tool. |
| Annotorious | BSD-3-Clause | 2026-11-18 | **Adopt** in the web UI | Region and polygon annotation on images, for targeted-revision regions and review comments. |
| Kitsu / Zou (CGWire) | AGPL-3.0 | 2026-12-03 | **Borrow** concepts | Production tracking and review for animation studios: task, status, comment on version. Heavy server stack. The data model is worth reading. |
| OpenRV | Apache-2.0 (with component exceptions) | 2026-12-04 | **Avoid** for M1 | Frame-accurate review player for film pipelines. Overkill. |
| AYON (`ayon-core`) | Apache-2.0 | 2026-12-05 | **Avoid** | VFX pipeline framework. Far more than needed. |
| OpenAssetIO | Apache-2.0 | 2026-12-01 | **Borrow** the idea of entity references | Host/manager resolver API for VFX. Too heavy to adopt. |

### 4.2 Storage, integrity and provenance

| Component | License [V] | Recommendation | Why |
|---|---|---|---|
| rclone | MIT | **Adopt** for Drive transfer once approved | Drive hashes, chunked uploads, `--immutable`, `check` [V]. Replaces most of a custom Drive adapter. |
| DVC | Apache-2.0 | **Avoid** | Duplicates the CAS and assumes Git-centric data workflows. |
| BagIt (RFC 8493) | IETF RFC | **Borrow** the package layout | Payload and tag manifests with SHA-256/512 [V]. |
| RFC 8785 JCS | IETF RFC (Informational) | **Adopt** if re-serialization is ever needed | Cross-language canonical JSON [V]. |
| SQLite | Public domain | **Adopt** for local indexes if JSON files become slow | Embedded, no server. |
| W3C PROV-O | W3C Rec. 2013 | **Borrow** the vocabulary | §3.10. |
| IPTC Digital Source Type | IPTC controlled vocabulary | **Adopt** the field | §3.10. |
| C2PA / `c2pa-rs` | spec / MIT or Apache-2.0 | **Evaluate** for export | Embedded or `.c2pa` sidecar manifests [V]. |
| in-toto attestation | Apache-2.0 | **Evaluate** later | Signed package provenance statements. |
| minisign / cosign | ISC / Apache-2.0 | **Evaluate** later | Package signing for releases, not M1. |

### 4.3 Models on the host or plausible additions

| Model | Declared license [V] | On host [R] | Note |
|---|---|---|---|
| Qwen-Image-Edit-2511 | Apache-2.0 | yes (fp8 via ComfyUI) | Trace the repackaged fp8 file to upstream. |
| Qwen-Image-Lightning LoRA | Apache-2.0 | yes | |
| Qwen2.5-VL-7B-Instruct (encoder) | Apache-2.0 | yes | |
| Wan2.1-I2V-14B-480P | Apache-2.0 | yes | |
| lightx2v Wan2.1 I2V step-distill | Apache-2.0 | yes | |
| InfiniteTalk | Apache-2.0 | yes | Talking-head generation. Restrict by policy (§3.5). |
| Qwen-Image-Layered | Apache-2.0 | **no** | RGBA layer decomposition. Candidate for M2 cutout parts. |
| Qwen3-TTS 1.7B Base | Apache-2.0 | yes | Clone-only (§3.5). |
| Qwen3-TTS 1.7B VoiceDesign / CustomVoice | Apache-2.0 | **no** | Designed voices without cloning a real person. |
| VoxCPM2 | Apache-2.0 | weights only, no runtime | |
| F5-TTS (weights) | **CC-BY-NC-4.0** | package only | Exclude from production. Code is MIT. |
| MusicGen / AudioGen | **CC-BY-NC-4.0** | no | Exclude. |
| Stable Audio Open 1.0 / small | custom Stability community license, gated | no | Owner/legal review required. |
| AudioSeal | MIT | no | Optional synthetic-speech watermark. |
| faster-whisper (code) | MIT | yes | ASR round-trip check. Verify the exact cached CT2 conversion's card. |
| BiRefNet | MIT | yes (HF cache) | Background removal and matting. |
| SAM 2.1 | Apache-2.0 | yes | Interactive segmentation for masks. |
| SAM 3 | **custom "SAM License"**, gated | yes | Review terms before use. Prefer SAM 2.1. |
| DINOv3 | **custom DINOv3 License**, gated | yes | Review terms before any use, including advisory metrics. |
| TRELLIS.2 | MIT | yes | Image-to-3D. Out of scope until 3D. |
| SpeechBrain ECAPA speaker verification | Apache-2.0 | yes | Biometric. Don't use without an explicit policy. |
| Realistic Vision V4.0 (Windows) | CreativeML OpenRAIL-M | yes (Windows) | Use-based restrictions. Photoreal checkpoint, poor fit for picture-book style. |

### 4.4 Candidates for M2/M3 editors and formats (decide before M2)

| Component | License [V] | Fit |
|---|---|---|
| Godot (editor + engine) | MIT | Scene editor, AnimationPlayer and AnimationTree state machines, timelines and text resource files. Adopting it as an *authoring* tool is a major alternative to custom M2/M3 editors. Compare it against the web runtime decision. |
| GDevelop | MIT for Core, GDJS, IDE and extensions. The name and logo are reserved | No-code **event sheets** (conditions → actions, sub-events) [V] map almost directly onto M3's "visual event-condition-action editor". Its web runtime (GDJS) is also MIT. The strongest existing match for novice authoring. |
| LDtk | MIT | 2D level editor with typed entities and JSON output. Lighter alternative for M3 spatial layout. |
| Tiled | editor GPL, libtiled and viewers BSD-2-Clause | Mature 2D map editor with a JSON format. |
| Blockly | Apache-2.0 | Embeddable block editor for advanced rules if a custom ECA UI is built. |
| XState | MIT | Statechart runtime with JSON-serializable machines for M2 behavior. The Stately visual editor is a separate hosted product. |
| OpenTimelineIO | Apache-2.0 | Rational time, versioned schemas (`Clip.2`, upgrade and downgrade functions), markers [V]. Borrow for cutscene timelines, or use it directly as an interchange format. |
| Ink / Yarn Spinner | MIT / MIT | Dialogue and branching narrative scripts for M3 scenarios. |
| Rive runtime | MIT (runtime) | The editor is proprietary and hosted, so it locks in authoring. **Avoid** for an open commons. |
| Spine runtimes | Spine Runtimes License: every user needs a Spine Editor license | **Avoid** for an open commons. |
| Theatre.js | core Apache-2.0, **studio AGPL-3.0**, last push 2024-08-14 | **Avoid** (inactive, and the authoring UI is AGPL). |
| lottie-web / dotlottie-rs | MIT / MIT | Vector animation playback format. lottie-web's last push was 2025-09. Possible export target, not an authoring core. |
| OpenToonz / Synfig | BSD-3-Clause (with third-party exceptions) / GPL-3.0 | External 2D animation tools whose outputs are imported. Not embedded. |
| Extism | BSD-3-Clause | WebAssembly plugin sandbox, if M2/M3 really needs scripted extensions. |
| PixiJS / Phaser | MIT / MIT | The current runtime candidates [R]. M2 preview must use the chosen runtime (§6, D-2). |

---

## 5. Proposed M1 acceptance tests

These make the milestone's acceptance sentence concrete. **Auto** tests run in CI or locally against the mock worker and fixtures. **Owner** tests are performed by the owner on real media. **Both** need both. Every test produces an evidence artifact (log, JSON report, screenshot or exported package hash) linked from the PR. A test that was not run must be reported as not run.

**Contracts and fixtures**

- **T-01 Schema conformance (Auto).** Every API response and stored document in the fixture set validates against the committed JSON Schemas on both the Ubuntu and the Windows implementation. The invalid fixtures (missing grant on speech, unknown `access_class`, bad SHA-256) are rejected by both with the same error `code`.
- **T-02 Cross-platform hash agreement (Auto).** A shared fixture set of documents and blobs produces identical SHA-256 values on Ubuntu and Windows, after a Git checkout with `core.autocrlf=true` on Windows.

**Human workflow (the milestone's acceptance sentence)**

- **T-03 Brief with references (Owner).** Using only the GUI, the owner creates an asset from a written brief, one image reference and one audio reference, picks a generator, and submits. The job shows queued → running (with phase) → succeeded. The resulting version displays the real media.
- **T-04 Capabilities honesty (Auto + Owner).** For each backend operation, a reference role listed as unsupported cannot be submitted from the GUI (the reason is shown) and is rejected by the API with `code: unsupported_reference_role`. A video reference submitted to an image-only operation is refused, not dropped.
- **T-05 Targeted correction with retention (Owner).** The owner marks a region on version v1 and requests a change. v2 is created as a child of v1. v1 is still viewable, comparable side by side and byte-identical (hash unchanged). Two different corrections from v1 appear as siblings.
- **T-06 Manual edit round-trip (Owner).** The owner opens v2 in GIMP from the Studio, edits it, re-imports it, and gets v3 with parent v2, `digital_source_type` = `compositeWithTrainedAlgorithmicMedia` and an actor of `human:owner`. No AI is invoked.
- **T-07 Region preservation (Auto).** For mask-based raster edits, the pixels outside the dilated mask differ from the parent by no more than a declared threshold (proposed: mean absolute error ≤ 2/255 and 99th-percentile ≤ 8/255 in linear RGB, frozen before the test is run). A failure is reported as a *result property* shown to the reviewer, not as a hidden retry.
- **T-08 Review attaches to exact bytes (Auto).** A review records the revision ID and the hash of the derivative actually displayed. Approving v2 and then importing v3 does not move the approval to v3.

**Agent parity**

- **T-09 Agent replays T-03, T-05 and T-11 through the API only (Auto).** Same outcomes, same record shapes, actor `agent:<pseudonym>`. The agent's attempt to *approve* is refused with `code: approval_requires_human`. The owner then approves through the GUI. A retried `POST /jobs` with the same idempotency key creates exactly one job.
- **T-10 GUI ⇄ API equivalence (Auto).** For each GUI action in T-03 to T-11, a recorded API trace exists and replaying it produces equivalent records, with IDs and timestamps excluded.

**Export, integrity and reproducibility**

- **T-11 Export approved package (Both).** The owner exports a package with ≥1 still image, ≥1 frame animation or clip, ≥1 sound and ≥1 speech line. The package contains only approved revisions, includes a manifest with per-file SHA-256, and excludes every restricted reference and unapproved sibling.
- **T-12 Deterministic packaging (Auto).** Exporting the same approval set twice, on the same machine and on the other OS, produces byte-identical archives (identical SHA-256).
- **T-13 Tamper detection (Auto).** Flipping one byte in a stored blob, in a package file or in its manifest makes verification fail with an explicit error naming the file. Nothing is silently repaired or re-downloaded.

**Voice consent and access control**

- **T-14 Consent required (Auto).** A speech job without a valid grant, or with an expired or revoked grant, is refused before any GPU work. After revocation, export of existing speech derived from that grant is blocked and the affected revisions are listed.
- **T-15 Restricted data never leaks (Auto).** With a sentinel reference clip, no response body, log line, job record, package, preview URL or error message contains the restricted blob's bytes or path. The general media endpoint returns 404 for its hash. An agent-scoped token cannot read it. Derived speaker artifacts (clone prompt, embeddings) are absent from general storage.

**Provenance, licensing, failures and usability**

- **T-16 Owner usability (Owner).** The owner completes T-03, T-05, T-06 and T-11 without a terminal, without developer docs and without agent help. The session is recorded with time per step and every point of confusion noted, as input to M2 design, not as a pass/fail score.
- **T-17 Provenance completeness (Auto).** Every revision in the package has: inputs with hashes, backend and component list with licenses, executed recipe blob (generated) or source and license (imported), actor, timestamps, wall time, peak memory where measurable, and digital source type. A revision with a component whose license is non-commercial, unknown or not yet accepted is blocked from export with a message naming the component.
- **T-18 Failure states (Auto).** Using the mock worker: backend unavailable, out-of-memory, timeout, cancellation mid-run, worker restart during a job, and corrupted output each end in a terminal state with a stable `code` and a plain-language message. None leaves a partial revision. After a restart, the job is either resumed or marked failed, never stuck at `running`.
- **T-19 Mock is visibly a mock (Auto + Owner).** Every media item produced by the deterministic mock is visibly labelled in the GUI and recorded with `backend: mock`. Export refuses mock revisions unless an explicit test-profile flag is set.
- **T-20 Offline and no-Drive operation (Auto).** All of the above pass with networking disabled except the Windows→Ubuntu SSH forward, and with no Drive configuration present.

---

## 6. Decisions to make before M2

Ordered by how much M2 design depends on each. "Before M1 code" marks the ones that also block M1.

| ID | Decision | Options | Reviewer's recommendation [J] |
|---|---|---|---|
| D-0 | **Owner of the revision graph** (before M1 code) | authoring service as store, or worker as store | Authoring service as store, worker as executor (§3.1). |
| D-1 | **Build or adopt the M2/M3 editors** | custom web editors; Godot editor as authoring tool; GDevelop-style event sheets (adopt or embed); LDtk/Tiled for layout | ADR with a one-week spike comparing a custom editor slice against GDevelop and Godot on the same small object (frog: idle/jump/croak + one interaction + 5 s cutscene). This is the largest cost lever. |
| D-2 | **Runtime and renderer**, and whether the M2 preview runs the real runtime | PixiJS, Phaser, Godot web | Preview must execute the shipping runtime, not a re-implementation. Otherwise behavior differs between preview and product. |
| D-3 | **Semantic object schema ownership** | Studio owns it; runtime owns it; shared contract | A shared, versioned contract that both consume, coordinated with #11 and #22. Object = identity + state + behavior; presentation packs bind by logical asset IDs. |
| D-4 | **Behavior formalism** | flat FSM; hierarchical statecharts (SCXML/XState-like); event sheets | Flat FSM plus guarded transitions first. Add hierarchy only if real objects need it. Event names map to the observation `action` vocabulary. |
| D-5 | **Animation representations for v1** | flipbook only; plus cutout or skeletal; which rigging tool | Flipbook plus cutout parts (parts, pivots, keyed transforms) in an open format. Avoid formats whose editor is proprietary. |
| D-6 | **Timeline and time base for cutscenes** | own minimal format; OTIO; engine-native | Rational time in any case. Own minimal JSON with OTIO export, unless D-1 selects an engine with its own. |
| D-7 | **Coordinate spaces and units** | pixels vs world units; Y direction; pivot normalization; DPR | Formalize what #22 agreed (untrimmed-canvas normalized pivots, Y-down) as a schema. |
| D-8 | **Logical asset IDs and lockfile semantics** (before M1 export) | §3.2 | Adopt Asset + Approval log + Package lock. |
| D-9 | **Extension sandbox**: whether M2 needs one at all | none (declarative only); WebAssembly (Extism); embedded JS | None in M2. Revisit in M3 with concrete cases that declarative rules couldn't express. |
| D-10 | **Model allow-list and license gate policy** (before M1 export) | per-component review | Owner-approved allow-list; NC and unknown blocked by default. |
| D-11 | **Voice policy** (before M1 speech) | consenting adult recording; designed synthetic voices (download approval); OS voices | A written grant template, no child voices, synthetic marking, and restricted storage for derived speaker data. |
| D-12 | **Drive access scope and restricted data off-cloud** | `drive.file` app-created root; picker grant; full scope | `drive.file` with an app-created root. No restricted voice data on Drive in M1/M2. |
| D-13 | **Localization model** | per-locale speech and caption assets bound to script line IDs; fallback rules | Script line ID + locale as the binding key, with no text baked into images. |
| D-14 | **Accessibility metadata required on objects** | alt text, captions, non-gesture alternatives, reduced-motion variants | Make them required fields in the object contract, consistent with WORLD_FIRST_DESIGN's "no gesture-only requirement". |
| D-15 | **AI-content marking** | metadata only; plus watermark; plus C2PA on export | Metadata now (IPTC field), C2PA sidecar at first public export, legal review of Art. 50. |
| D-16 | **Project license and the status of generated outputs** | pending [R] | Owner and counsel. Until decided, record facts and leave outgoing license pending. |

---

## 7. Limitations of this review

- The review is based on the milestone document, the two issues and their comments, and committed research. No M1 implementation had been published at review time. I looked at an early, uncommitted local draft of the worker only to understand intended storage behavior, and evaluated no code quality.
- Licenses are as *declared* by each project on 2026-12-05. Per-file and dataset terms (for example individual Piper voices, LoRA training data, the exact cached repackaged weights) were not audited. No legal advice is given.
- Statements about InvokeAI's support for the installed models, GPL interaction with ComfyUI, GDevelop's ability to author behaviors without code, and EU AI Act applicability are explicitly unverified or need professional review.
- No tool or model was installed, downloaded or run for this review.
- Usability claims are reviewer judgment. Only T-16 and a later independent usability review can validate them.
