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
