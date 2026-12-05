# Asset Studio on Ubuntu

Ubuntu Strix Halo is the primary workstation and generation host. Windows is reserved for workloads requiring CUDA or Windows. The two localhost processes use one Python registry. The Node process serves the existing authoring UI and forwards its project API. The original worker CLI on port 8250 and the original mock or bridge UI can still be run separately with their own data roots for regression comparisons.

## Start the owner workspace

From the repository root, run this one command on the generation host. It uses the installed local ComfyUI service and cached Qwen models. The launcher finds Node 24 on PATH or in the installed Codex runtime.

```sh
(cd tools/asset-studio && STUDIO_COMFY_URL=http://127.0.0.1:18225 STUDIO_QWEN_HF="$HOME/llm_projects/phishman/video/hf" STUDIO_COMFY_MODEL_DIR=/data/comfyui-models python3 -B -m asset_studio.launch --root /data/asset-studio --gui-port 4227 --worker-port 8252)
```

Open [Asset Studio](http://127.0.0.1:4227/). In the launching terminal, Ctrl+C stops both Studio processes. Run the same command to restart with the same registry. The existing ComfyUI service runs independently. The GUI shows installed capabilities. With the model variables omitted, the built-in Pillow, FFmpeg/Flite and procedural adapters are available when their tools are installed. Unsupported conditioning and unavailable models remain visible in the capability descriptions.

Change `--root` or set `STUDIO_DATA_ROOT` for a fresh workspace. The default prefers an existing writable `/data/asset-studio`, otherwise it uses `~/.local/share/asset-studio-m1`. Do not use the former worker's data directory as the new registry. Storage & transfer, or the CLI path `storage`, reports usage and filesystem space. The storage layout is:

| Location | Contents |
| --- | --- |
| `registry.sqlite3` | Projects, briefs, job states, identity, immutable revisions, reviews and permission state |
| `blobs/` | Ordinary references, master and runtime outputs, and saved packages, by SHA-256 |
| `private-blobs/` | Restricted recordings and synthesized speech, by SHA-256 |
| `restricted-profiles/` | Local voice profile versions, transcripts and permission evidence pointers |
| `temporary/` | Worker scratch files for active jobs |

The root requires owner-only directory permissions. A private root relies on host access controls. Model caches remain outside it. Both services bind only to 127.0.0.1. Backups containing consent information or voice material should stay in owner-controlled storage.

## Review and transfer

1. Create a project and import material with recorded rights. Save a brief and choose the backend and reference roles. You can pin exact revisions needed by the resulting asset. The runtime package includes the dependency closure.
2. Open the finished job in Review. Inspect the media and provenance. Request a correction or replace a selected slot with a local file. These create a child revision of the same asset. Unchanged file records retain their exact hashes.
3. Record a review decision and, for runtime export, separately record license clearance for the selected revision and each dependency. The clearance is for local runtime use. It is not publication permission. The registry rechecks approvals when an already-created runtime package is downloaded.
4. Download a portable project or selected assets to transfer editable work. Portable packages carry hashes, exact revisions and their ancestry, references and profiles eligible for transfer, and provenance. A destination requests its own approval and clearance before runtime export.
5. Import the ZIP through **Storage & transfer**. If supplied, the sender's external SHA-256 is checked as well. Exact duplicate records are preserved, a different record under an existing immutable ID fails the import, and invalid archives are rejected. Runtime ZIPs are consumable output, while project and asset ZIPs are the editable transfer formats.

Interactive flipbooks carry a transparent WebP and explicit timing and registration. Keyframe sequences carry ordered source pins and a poster, with source image bytes included in runtime packages. Clips are MP4 playback media. The pose assembler uses supplied stills, with no claim of video-to-video conditioning or newly synthesized poses. WAN remains unavailable in this slice.

Speech requires an exact restricted WAV, voice profile version, documented permission basis and a current grant. Withdrawal withholds existing previews and cancels or prevents further synthesis for the same local recording. Consent withdrawal does not erase the audit history or recall copies already made outside Studio. Default portable and runtime exports exclude restricted voice references, voice profiles and synthesized speech. Full private backup is a separate opt-in path.

## CLI and backup

From `tools/asset-studio`, use the same project routes as the GUI:

```sh
python3 -B -m asset_studio --url http://127.0.0.1:8252 author projects
python3 -B -m asset_studio --url http://127.0.0.1:8252 author storage
python3 -B -m asset_studio --url http://127.0.0.1:8252 author packages/import --package /path/to/project.zip
python3 -B -m asset_studio.acceptance /path/to/private-evidence --url http://127.0.0.1:8252
```

`author PATH --json REQUEST.json` makes a POST. Add `--out FILE` for a binary response. API routes and payloads are described in [API](API.md#unified-project-api). The acceptance script can take `--receiver http://127.0.0.1:PORT` for a second independently launched registry.

Take a consistent backup with this workspace stopped. Restore into a path that does not exist. Both commands verify file checksums and preserve the original registry identity. Use `--include-restricted` on both commands when the backup contains restricted data.

```sh
python3 -B -m asset_studio.backup backup /data/asset-studio /owner-controlled/studio-backup.zip --include-restricted
python3 -B -m asset_studio.backup restore /owner-controlled/studio-backup.zip /data/asset-studio-restored --include-restricted
```

Use the portable format for transfers between independent workstations. Backups are an offline recovery operation. There is no synchronization or in-place migration in this slice.
