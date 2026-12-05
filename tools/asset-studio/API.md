# Worker contract v1

The API is JSON over HTTP on `127.0.0.1`, under `/v1`. POST requests send `Content-Type: application/json`. The worker emits errors as `{"schema":"alw.asset-studio.api.v1","error":{"code":"…","message":"…"}}`. Client shape and media errors use 400/422, missing resources 404, immutable ID and approval conflicts 409. Job errors use the same inner shape. Browser clients may be allowlisted with `serve --origin http://127.0.0.1:PORT`. A Windows bridge can use the versioned protocol with its local mock on Windows and the explicitly selected loopback-connected worker.

| Method and path | Request / response |
| --- | --- |
| GET `/capabilities` | `{schema,backends:[{id,label,version,available,operations,unavailable_reason}]}`. Each operation has `id,label,media_type,supports_revision,reference_roles`; a role has the accepted `media` list, `min,max,conditioning,access_class`. |
| POST `/imports` | `{filename,media_type,data_base64,access_class,license,source}` → 201 with `reference_id,sha256,media_type,access_class,bytes,rights,media`. `filename` is optional display input, never a path. Access classes are `public` within the local workspace and `restricted-voice`. |
| POST `/profiles` | `{type,name,description?,previous_version_id?,version?,settings?}` → 201 with `profile_version_id,kind,version,sha256`. Use `style`, `character`, or `voice`. A successor references `previous_version_id` and advances its number. GET `/profiles` or `/profiles/{id}` reads version records. |
| POST `/jobs` | See request example. 202 returns a durable `job_id`. |
| GET `/jobs`, GET `/jobs/{id}` | List or single job. `status` is queued, running, succeeded, failed or cancelled. `progress` is monotonic in [0,1], `phase` describes the current step, and `output_revision_ids` has one ID on success. |
| POST `/jobs/{id}/cancel` | Send `{}`. 202 indicates cancellation was requested or the job is already terminal. Poll to see the final state. |
| GET `/revisions`, GET `/revisions/{id}` | List or read immutable `alw.asset-studio.revision.v1` records. Includes `revision_id,asset_id,parent_revision_id,changed_slots,files,slots,license,provenance,metrics`. |
| GET `/media/{sha256}` | Raw bytes for a revision output hash. Restricted voice reference hashes receive 404. |
| GET `/revisions/{id}/media/{slot}/{master\|runtime}` | One exact file edition from the revision. |
| POST `/revisions/{id}/review`, GET `/revisions/{id}/reviews` | Append/read reviews. Send `{decision,reviewer,note}`; decisions are approved, rejected and withdrawn. The latest review controls future exports. |
| POST `/exports` | `{revision_ids:[...]}` → 201 with `{export_id,sha256,manifest}`. GET `/exports/{id}` reads the record, GET `/exports/{id}/download` downloads the ZIP. |

## Job example

```json
{
  "asset_id": "lantern",
  "backend_id": "comfy-qwen-edit",
  "operation": "image-edit",
  "prompt": "Use a matte terracotta glaze and keep the handle and lamp shape.",
  "references": [{"role": "image", "reference_id": "ref-example"}],
  "profile_version_ids": ["style.workshop.1"],
  "parameters": {"seed": 29, "size": 512},
  "target_slot": "front",
  "parent_revision_id": "rev-example",
  "rights": {"license": "local review only", "source": "original owner-cleared design"}
}
```

Omit `parent_revision_id` for a new asset and `asset_id` when the worker should assign it. A correction uses the same asset identity and supplies any target references explicitly. An `outputs` map of slot names to parameters replaces the single `target_slot` and `parameters` form for 1–8 outputs. All slots submitted in one job share the backend, operation and input references. The worker commits the revision only when every requested slot succeeds. Manual replacement uses `backend_id: "manual"`, `operation: "replace"` and one imported `asset` role.

Voice profile `settings` must include the exact restricted WAV `reference_id`, `transcript`, `allow_synthesis: true`, `authorization_id` pointing to a locally held permission/rights record, and the `basis` `written-speaker-permission` or `licensed-synthetic-reference`. The owner verifies these declarations. The profile response omits voice settings, and the final runtime package excludes references and project authorization records.

## Package manifest

The [JSON Schema](package-v1.schema.json) defines the portable package shape.

```json
{
  "schema": "alw.asset-studio.package.v1",
  "entries": [{
    "revision_id": "rev-example",
    "asset_id": "lantern",
    "slot": "front",
    "path": "media/<sha256>.webp",
    "sha256": "<sha256>",
    "media_type": "image/webp",
    "bytes": 35521,
    "media": {"codec_name": "webp", "width": 512, "height": 512},
    "rights": {"license": "local review only", "source": "original owner-cleared design"},
    "review_id": "rev-example.000001"
  }]
}
```

The revision's `files` list exposes one runtime file per slot with `slot,filename,media_type,sha256,byte_length`. Its `slots` retain the master/runtime metadata, exact inputs, profile hashes, licensing fields and post-processing recipe. Review records refer to the revision hash independently. Package paths derive from output hashes, so unchanged slots deduplicate. A prior downloaded package remains on disk after approval withdrawal; consumers should check rights and review status before further distribution.
## Unified project API

Start `python3 -B -m asset_studio.launch` to enable the authoritative project API. In this mode `/v1/authoring` on the worker maps to `/api` on the GUI. All requests are local. Paths below are relative to `/v1/authoring`.

| Method and path | Payload or response |
| --- | --- |
| `GET capabilities` | Adapter versions, output operations and permitted media and conditioning by reference role |
| `GET storage` | Configured data root, used bytes and volume capacity/free bytes |
| `GET/POST projects` | List projects or create with `name` and optional `description` |
| `GET projects/P` | Project, draft, exact revision and SHA-256 pairs, jobs, profile versions and reviews |
| `POST projects/P/references` | `filename`, `media_type`, `data_base64`, `license`, `source` and optional `access_class` |
| `POST projects/P/profiles` | `name`, `type`, `description`, optional `previous_version_id`, and optional `voice` settings |
| `POST projects/P/draft` | Saved generation form fields |
| `POST projects/P/jobs` | `title`, `prompt`, `backend_id`, `operation`, `parameters`, `references` with named roles, and `profile_version_ids`. Optional `parent_revision_id`, `target_slot`, `dependencies` and `idempotency_key` |
| `GET projects/P/jobs/J` | Current job phase, progress, outputs and explicit error if failed |
| `POST projects/P/jobs/J/cancel` | Cancel a queued or running job |
| `POST projects/P/manual` | `reference_id`, optional `title`, `parent_revision_id` and `target_slot` |
| `POST projects/P/revisions/R/review` | `decision`, `reviewer`, `notes` |
| `POST projects/P/revisions/R/license` | `reviewer`, `evidence`, `confirm_components: true` |
| `POST projects/P/grants/G/withdraw` | `reason` |
| `POST projects/P/exports` | `kind` of `asset`, `project` or `runtime`, with optional exact `revision_ids` required for asset/runtime |
| `GET projects/P/exports/E` | ZIP download |
| `POST packages/import` | `data_base64`, optional `expected_sha256`, and an import result with added and duplicate counts |

Dependency entries have exactly `asset_id`, `revision_id` and `sha256`. The hash is over the original immutable revision record, not the derived project view. Corrections inherit the parent's pins unless new ones are specified. The worker validates pinned identities and hashes both at submission and during packaging. Project transfers preserve source records but do not confer local runtime clearance. License and review gating apply to every revision in the runtime dependency closure.

The portable format is a ZIP with a versioned `manifest.json`, its `manifest.sha256`, content-addressed `blobs/` and, for editable transfers, versioned registry records under `records/`. Its payload index enumerates SHA-256 and byte length for every file. The archive is bounded to 48 MiB plus ZIP overhead, with at most 4096 entries. A SHA-256 checksum proves correspondence to expected bytes when received independently of the archive. It is not a digital signature.
