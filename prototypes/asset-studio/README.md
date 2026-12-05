# Asset Studio

Asset Studio is a local graphical workbench for preparing media, running generation jobs, reviewing revisions and exporting approved packages. It starts with a deterministic mock worker and runs entirely on this computer by default. An author can use the application without an AI agent or a terminal after startup.

## Start on Windows

Double-click `start-studio.cmd`. It uses an existing Node.js 24 or later and opens your browser at `http://127.0.0.1:4225/`. Keep the launcher window open. Press **Ctrl+C** in that window to stop Studio. Open it again to reopen your projects. Studio runs in a browser and requires no production npm dependencies.

The equivalent from this folder is `node server.mjs --open`. Use `--workspace <folder>` for a different private workspace or `--port <number>` if the default port is in use. Studio binds to `127.0.0.1`. It opens only on this machine. See the [owner walkthrough](OWNER_WALKTHROUGH.md) for a complete first session.

## Work with media

| Workflow | Where to find it |
| --- | --- |
| Create and open projects | Project list and **New project** |
| Import and preview references | **References** accepts PNG, JPEG, WebP, GIF, WAV, MP3, Ogg, WebM and MP4 up to 12 MiB each. Browser codec support governs playback. Backend reference support is checked separately. |
| Make reusable directions | **Style profiles** stores immutable style, character and authorized voice versions. Existing jobs keep their pinned versions. |
| Generate candidates | **Create** displays available outputs and supported reference modes. **Jobs** shows progress, errors, cancellations and completed candidates. |
| Inspect and revise | **Review** compares two revisions by file slot. It shows source, rights, hashes, backend details and available parameters. Request a correction or import a replacement to create another revision. |
| Approve, reject and export | **Review** records the decision on the exact revision. Only revisions with a current approval can be selected for a new ZIP. A prior download remains on disk. |

## Connect the Ubuntu worker

The bridge uses the [confirmed worker API and package schema](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/25#issuecomment-7433439225). Start Studio with an existing owner-approved loopback connection to that service.

```powershell
node server.mjs --open --worker-url http://127.0.0.1:8250
```

The **Ubuntu worker** button reads current capabilities and explains unavailable options. A failed connection leaves project files and review browsing available. The job list reports backend failures and Studio keeps the earlier revision. The mock remains the default when the worker URL is omitted. A cancelled Studio job discards late results and requests cancellation from the worker. Some external adapters can finish computation after Studio has cancelled the job.

The local reference library stays on disk. Submitting a real job sends the selected references and pinned profile information through the configured worker connection. Voice jobs also require an explicitly authorized, matching restricted WAV and its reference transcript. Restricted audio has no general preview route and never goes into the export. The owner checks rights and permission before use and publication.

## Save and export

The `workspace/` folder keeps the versioned project catalog, general media, restricted media and ZIP exports. Back it up as a private folder while Studio is closed. Studio takes a single-writer lease through `.studio.lock`. If an abrupt exit leaves that file behind, verify that the recorded process is no longer using the workspace before removing the stale lease. The prototype relies on the workspace owner's OS permissions for local access. Use a private workspace location.

- Approvals on revisions produced by the connected worker can be exported together in the shared runtime package format. The bridge verifies the worker archive, manifest and media hashes against the reviewed files. The output uses the worker's runtime derivatives.
- A selection containing a mock or local manual revision produces an authoring ZIP. It preserves original formats, includes a local provenance record, and uses a different manifest identifier. Review this package in Studio before further processing.

The local bridge does not provide remote discovery, automatic job reattachment after a restart, Drive sync or in-place image editing. Real worker capabilities and supported models depend on the Ubuntu configuration. A manual replacement stays in local authoring history. Its descendants cannot use targeted worker correction against that local parent. See the [architecture decision](ADR.md) and [shared operations](OPERATIONS.md).

## Verify

```powershell
node --test tests/studio.test.mjs
pnpm install --frozen-lockfile
pnpm test:browser
```

The browser suite uses an existing Google Chrome and a disposable workspace. Use `--offline` with the frozen install when the pinned Playwright dependencies are cached. The tests use loopback servers and original synthetic fixtures. With a disposable instance of the v1 worker and the Pillow and FFmpeg adapters available, run `node tests/worker-smoke.mjs http://127.0.0.1:8250` to verify real derivatives and a runtime package. The smoke script writes synthetic records to that worker workspace.
