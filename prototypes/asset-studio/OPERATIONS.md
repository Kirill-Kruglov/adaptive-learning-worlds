# Shared local operations

The graphical editor and local agent scripts use these same routes. The application listens on loopback and expects JSON for writes with `Content-Type: application/json`. Responses include `error.code` and `error.message` when a request fails. Status codes separate malformed inputs, missing local records, blocked reviews or exports, and worker failures.

## Paths

`P` represents `/api/projects/{project_id}`. List projects to obtain a project ID and read `P` to find its references, profile versions, jobs, revisions, reviews and exports.

| Method and path | Inputs or result |
| --- | --- |
| GET `/api/capabilities` | Worker mode, availability, outputs and role constraints. |
| GET, POST `/api/projects` | List projects or create one with `name` and optional `description`. |
| GET `P` | Open a project and its local history. |
| POST `P/references` | `filename`, `media_type`, `data_base64`, `source`, `license`. Optional `kind: "animation"` for an animated WebP. A restricted WAV uses `access_class: "restricted"` and `consent_basis`. |
| POST `P/profiles` | `type`, `name`, `description` and optional `previous_version_id`. For voice, `voice` contains `reference_id`, `basis`, `authorization_id`, `transcript` and `allow_synthesis: true`. |
| POST `P/draft` | Save the Create form's `title`, `option` (`backend/operation`), `prompt`, `references` (IDs), `roles` (reference ID to role), `profile_version_ids`, and optional `seed` and `color`. |
| POST `P/jobs` | `title`, `prompt`, `backend_id`, `operation`, `references` (ordered `{reference_id,role}`), `profile_version_ids`, `parameters`. Include `parent_revision_id` and `target_slot` to correct an existing file. |
| GET `P/jobs/{job_id}` | Status, progress, failure details and output revision IDs. |
| POST `P/jobs/{job_id}/cancel` | Send `{}` to request cancellation. |
| GET `P/media/{sha256}` | Read ordinary reference or revision media. Supports HTTP byte ranges. |
| POST `P/manual` | `reference_id` from an ordinary import and optional `title`. Include `parent_revision_id` and `target_slot` to replace one file in a new revision. |
| POST `P/revisions/{revision_id}/review` | `decision` (`approved` or `rejected`) and optional `notes`. |
| POST `P/exports` | `revision_ids` currently approved, up to 25 local authoring or 20 runtime revisions within a 48 MiB media budget. Response includes the manifest and its checksum. |
| GET `P/exports/{export_id}` | Download the saved archive. |

## Example local agent flow

```powershell
$studio = 'http://127.0.0.1:4225/api'
function Invoke-StudioPost ($Path, $Data) {
    Invoke-RestMethod -Method Post -Uri ($studio + $Path) -ContentType 'application/json' -Body ($Data | ConvertTo-Json -Depth 8)
}
$project = Invoke-StudioPost '/projects' @{ name = 'My asset study' }
$path = '/projects/' + $project.project_id
$job = Invoke-StudioPost ($path + '/jobs') @{
    title = 'Evening lantern'
    backend_id = 'mock'
    operation = 'image'
    prompt = 'A lantern with broad, readable shapes.'
    parameters = @{ seed = 12 }
}
Invoke-RestMethod ($studio + $path + '/jobs/' + $job.job_id)
```

Once the job reports `succeeded`, open its first `output_revision_ids` entry from `GET P` and inspect the files. Submit a correction with the parent ID and `target_slot`, or use the GUI to compare. Record the decision through the same review route before downloading an export. [API tests](tests/studio.test.mjs) demonstrate the complete workflow with synthetic reference files and approved export checks.

## Ubuntu interoperability

The app's `/api` is the project interface. The bridge uses the separately coordinated worker `/v1` for capabilities, media import, pinned profiles, generation, job status and cancellation, review and runtime export. See [Issue #25](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/25#issuecomment-7433439225). The shared `alw.asset-studio.package.v1` ZIP carries a runtime manifest with content-addressed derivatives. An `alw.asset-studio.authoring-package.v1` ZIP carries approved local original or mixed media and review provenance. Both preserve SHA-256 hashes. Application source, private voice audio, permission records and transcripts are outside these packages.
