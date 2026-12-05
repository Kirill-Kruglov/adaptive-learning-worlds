"""Checksummed, deterministic local transfer packages with transactional ingestion."""

import io
import json
import re
import zipfile

from .media import MEDIA
from .storage import canonical, digest, key
from .worker import StudioError

SCHEMA = "alw.asset-studio.portable.v1"
LIMIT = 48 * 1024 * 1024
RECORDS = {"projects": "project_id", "drafts": "project_id", "assets": "asset_id",
           "revisions": "revision_id", "reference-links": "reference_id", "references": "reference_id",
           "profile-links": "profile_version_id", "profiles": "profile_version_id", "reviews": "review_id"}
PATH = re.compile(r"(?:blobs/[0-9a-f]{64}|records/[a-z-]+/[a-z0-9][a-z0-9._-]{0,79}[.]json)")


def zip_bytes(entries):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archive.writestr(info, data)
    return stream.getvalue()


def export_package(studio, kind, ids=(), project=None):
    store = studio.storage
    entries, pins, files, omitted, seen = {}, [], [], [], set()
    size = 0

    def add(path, raw):
        nonlocal size
        if path not in entries:
            size += len(raw)
            if size > LIMIT:
                raise StudioError("package_too_large", "Selected package exceeds 48 MiB")
            entries[path] = raw

    def record(collection, identifier):
        raw = store.raw(collection, identifier)
        add(f"records/{collection}/{identifier}.json", raw)
        return json.loads(raw)

    def blob(hash_value, raw=None):
        path = "blobs/" + hash_value
        if path not in entries:
            add(path, raw if raw is not None else store.read_blob(hash_value))
        return path

    def reference(ref_id):
        ref = store.get("references", ref_id)
        if ref["access"] != "public":
            raise StudioError("restricted_transfer", "Restricted voice data cannot enter a portable package")
        record("references", ref_id)
        try:
            record("reference-links", ref_id)
        except FileNotFoundError:
            pass
        blob(ref["sha256"])

    def visit(rid):
        if rid in seen:
            return
        rev = store.get("revisions", rid)
        if studio.voice_grants(rev) or rev["kind"] == "audio.speech":
            raise StudioError("restricted_transfer", "Speech and speaker references are excluded from portable packages")
        approval, clearance = studio.assert_runtime_rights(rid) if kind == "runtime" else (None, None)
        seen.add(rid)
        sha = digest(store.raw("revisions", rid))
        pins.append({"asset_id": rev["asset_id"], "revision_id": rid, "sha256": sha})
        for pin in rev["dependencies"]:
            if pin["sha256"] != digest(store.raw("revisions", pin["revision_id"])):
                raise StudioError("dependency_mismatch", "The pinned dependency bytes changed")
            visit(pin["revision_id"])
        if kind != "runtime":
            if rev["parent_revision_id"]:
                visit(rev["parent_revision_id"])
            record("revisions", rid)
            asset = record("assets", rev["asset_id"])
            if asset["project_id"]:
                record("projects", asset["project_id"])
            for review in studio.reviews(rid):
                record("reviews", review["review_id"])
        for name, slot in rev["slots"].items():
            provenance = slot["provenance"]
            if kind != "runtime":
                for refs in provenance["references"].values():
                    for ref in refs:
                        reference(ref["reference_id"])
                for profile in provenance["profiles"].values():
                    pid = profile["profile_id"]
                    record("profiles", pid)
                    try:
                        record("profile-links", pid)
                    except FileNotFoundError:
                        pass
                blob(slot["master"]["sha256"])
            output = slot["runtime"]
            runtime_path = blob(output["sha256"], studio.edition(rev, name, "runtime")[0])
            if kind == "runtime":
                representation = dict(provenance.get("model", {}).get("representation") or {})
                if rev["kind"] == "animation.keyframes":
                    representation["sources"] = [
                        {"path": blob(ref["sha256"]), "sha256": ref["sha256"], "media_type": ref["media_type"]}
                        for ref in provenance["references"]["pose"]]
                files.append({"revision_id": rid, "asset_id": rev["asset_id"], "kind": rev["kind"],
                              "slot": name, "path": runtime_path, **output, "rights": slot["rights"],
                              "extension": MEDIA[output["media_type"]][0], "review_id": approval["review_id"],
                              "license_clearance": {field: clearance[field] for field in ("clearance_id", "scope", "evidence")},
                              "representation": representation, "dependencies": rev["dependencies"]})

    if kind not in {"asset", "project", "runtime"}:
        raise ValueError("Unknown package kind")
    with studio.lock, store.transaction():
        if kind == "project":
            record("projects", project)
            for collection in ("reference-links", "profile-links"):
                for link in store.list(collection):
                    if link["project_id"] != project:
                        continue
                    identifier = link[RECORDS[collection]]
                    if collection == "reference-links" and store.get("references", identifier)["access"] == "public":
                        reference(identifier)
                    elif collection == "profile-links" and link["type"] != "voice":
                        record(collection, identifier)
                        record("profiles", identifier)
            assets = {a["asset_id"] for a in store.list("assets") if a["project_id"] == project}
            all_revisions = store.list("revisions")
            # Filter restricted ancestry before visiting, so omitted branches cannot leak partial records.
            blocked = {r["revision_id"] for r in all_revisions if r["kind"] == "audio.speech" or studio.voice_grants(r)}
            while True:
                extra = {r["revision_id"] for r in all_revisions if r["parent_revision_id"] in blocked
                         or any(p["revision_id"] in blocked for p in r["dependencies"])}
                if extra <= blocked:
                    break
                blocked.update(extra)
            for revision in all_revisions:
                if revision["asset_id"] in assets:
                    if revision["revision_id"] in blocked:
                        omitted.append(revision["revision_id"])
                    else:
                        visit(revision["revision_id"])
            # Saved form defaults use only the profiles and references present in this package.
            try:
                draft = store.get("drafts", project)
            except FileNotFoundError:
                pass
            else:
                draft["references"] = [r for r in draft.get("references", [])
                                       if f"records/references/{r}.json" in entries]
                draft["roles"] = {r: value for r, value in draft.get("roles", {}).items() if r in draft["references"]}
                draft["profile_version_ids"] = [pid for pid in draft.get("profile_version_ids", [])
                                                if f"records/profiles/{pid}.json" in entries]
                if "dependencies" in draft:
                    draft["dependencies"] = [rid for rid in draft["dependencies"] if rid in seen]
                if draft.get("option", "").endswith("/speech"):
                    draft = {"project_id": project}
                add(f"records/drafts/{project}.json", canonical(draft))
        else:
            if not isinstance(ids, (list, tuple)) or not 1 <= len(ids) <= 20:
                raise ValueError("Select 1–20 exact revisions")
            for rid in sorted(set(ids)):
                if project:
                    studio.revision(rid, project)
                visit(rid)
        manifest = {"schema": SCHEMA, "kind": kind, "project_id": project, "omitted_revision_ids": sorted(omitted),
                    "pins": sorted(pins, key=lambda pin: pin["revision_id"]),
                    "files": sorted(files, key=lambda file: (file["revision_id"], file["slot"])),
                    "payload": {path: {"sha256": digest(raw), "bytes": len(raw)} for path, raw in sorted(entries.items())}}
        tail = canonical(manifest)
        archive = zip_bytes({**entries, "manifest.json": tail, "manifest.sha256": digest(tail).encode() + b"\n"})
        archive_hash = store.blob(archive)
        output = {"export_id": archive_hash, "sha256": archive_hash, "manifest": manifest, "kind": kind,
                  "revision_count": len(pins), "project_id": project}
        try:
            store.put("exports", archive_hash, output)
        except FileExistsError:
            pass
        return output


def read_package(data):
    if len(data) > LIMIT + 1024 * 1024:
        raise ValueError("Archive exceeds the local transfer limit")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        items = archive.infolist()
        if (len(items) > 4096 or len({i.filename for i in items}) != len(items)
                or sum(i.file_size for i in items) > LIMIT + 1024 * 1024
                or any(i.compress_type != zipfile.ZIP_STORED or i.flag_bits & 1
                       or not (i.filename in {"manifest.json", "manifest.sha256"} or PATH.fullmatch(i.filename)) for i in items)):
            raise ValueError("Invalid, duplicate or oversized archive contents")
        if not {"manifest.json", "manifest.sha256"} <= set(archive.namelist()):
            raise ValueError("Missing package manifest or its checksum")
        manifest_bytes = archive.read("manifest.json")
        if archive.read("manifest.sha256") != digest(manifest_bytes).encode() + b"\n":
            raise ValueError("Manifest checksum mismatch")
        manifest = json.loads(manifest_bytes)
        if manifest["schema"] != SCHEMA or manifest["kind"] not in {"asset", "project", "runtime"}:
            raise ValueError("Unsupported package version or kind")
        paths = set(archive.namelist()) - {"manifest.json", "manifest.sha256"}
        if paths != manifest["payload"].keys():
            raise ValueError("Archive contents do not match manifest")
        entries = {}
        for path in paths:
            raw = archive.read(path)
            if manifest["payload"][path] != {"sha256": digest(raw), "bytes": len(raw)}:
                raise ValueError("SHA-256 or length mismatch: " + path)
            if path.startswith("blobs/") and path != "blobs/" + digest(raw):
                raise ValueError("Blob path does not match SHA-256: " + path)
            entries[path] = raw
    if manifest["kind"] == "runtime":
        pins = {pin["revision_id"]: pin for pin in manifest["pins"]}
        if not pins or len(pins) != len(manifest["pins"]) or not manifest["files"]:
            raise ValueError("Runtime package is missing file or revision pins")
        slots = set()
        for file in manifest["files"]:
            slot = (file["revision_id"], file["slot"])
            if (slot in slots or pins[slot[0]]["asset_id"] != file["asset_id"]
                    or file["media_type"] not in MEDIA or file["path"] != "blobs/" + file["sha256"]
                    or len(entries[file["path"]]) != file["bytes"]
                    or any(pins[pin["revision_id"]] != pin for pin in file.get("dependencies", []))):
                raise ValueError("Runtime file or dependency conflicts with its pin")
            slots.add(slot)
            for ref in file["representation"].get("sources", []):
                if ref["path"] != "blobs/" + ref["sha256"] or ref["path"] not in entries:
                    raise ValueError("Runtime keyframe source conflicts with its pin")
        if {rid for rid, _ in slots} != set(pins):
            raise ValueError("Runtime files do not cover every pinned revision")
    return manifest, entries


def import_package(studio, data, expected=None):
    if expected and digest(data) != expected:
        raise ValueError("Transfer archive SHA-256 does not match the expected hash")
    try:
        manifest, entries = read_package(data)
    except zipfile.BadZipFile as error:
        raise ValueError("Invalid ZIP or incorrect file checksum") from error
    if manifest["kind"] == "runtime":
        raise StudioError("runtime_read_only", "Import an asset or project package for authoring")
    records = {}
    for path, raw in entries.items():
        if path.startswith("records/"):
            _, collection, filename = path.split("/")
            identifier = key(filename[:-5])
            value = json.loads(raw)
            if collection not in RECORDS or value[RECORDS[collection]] != identifier:
                raise ValueError("Unexpected record identity: " + path)
            if (collection == "references" and value["access"] != "public"
                    or collection in {"profile-links", "profiles"}
                    and (identifier.startswith("voice.") or "voice" in (value.get("type"), value.get("kind")))
                    or collection == "revisions" and (value["kind"] == "audio.speech" or studio.voice_grants(value))):
                raise StudioError("restricted_transfer", "This transfer contains a restricted record")
            records[collection, identifier] = value, raw

    def resolve(collection, identifier):
        return records[collection, identifier][0]

    pins = {pin["revision_id"]: pin for pin in manifest["pins"]}
    revisions = {identifier: value for (collection, identifier), (value, _) in records.items() if collection == "revisions"}
    if set(pins) != set(revisions) or len(pins) != len(manifest["pins"]):
        raise ValueError("Revision pins do not cover the transferred revisions exactly")
    edges = {}
    for identifier, revision in revisions.items():
        asset = resolve("assets", revision["asset_id"])
        if asset["project_id"]:
            resolve("projects", asset["project_id"])
        if asset["kind"] != revision["kind"] or pins[identifier] != {
                "revision_id": identifier, "asset_id": revision["asset_id"],
                "sha256": digest(records["revisions", identifier][1])}:
            raise ValueError("Revision identity, kind or hash conflicts with its pin")
        edges[identifier] = []
        if revision["parent_revision_id"]:
            parent = resolve("revisions", revision["parent_revision_id"])
            if parent["asset_id"] != asset["asset_id"]:
                raise ValueError("Parent is attached to a different logical asset")
            edges[identifier].append(parent["revision_id"])
        for pin in revision["dependencies"]:
            if pin != pins[pin["revision_id"]]:
                raise ValueError("Dependency does not match pinned revision")
            edges[identifier].append(pin["revision_id"])
        for slot in revision["slots"].values():
            for edition in ("master", "runtime"):
                file = slot[edition]
                if file["media_type"] not in MEDIA or len(entries["blobs/" + file["sha256"]]) != file["bytes"]:
                    raise ValueError("Missing or invalid revision media")
            for refs in slot["provenance"]["references"].values():
                for ref in refs:
                    if ref["sha256"] != resolve("references", ref["reference_id"])["sha256"]:
                        raise ValueError("Reference pin does not match")
            for pin in slot["provenance"]["profiles"].values():
                if pin["sha256"] != resolve("profiles", pin["profile_id"])["sha256"]:
                    raise ValueError("Profile pin does not match")
    for (collection, identifier), (value, _) in records.items():
        if collection == "references" and len(entries["blobs/" + value["sha256"]]) != value["bytes"]:
            raise ValueError("Missing referenced media: " + identifier)
        if collection in {"reference-links", "profile-links", "drafts"}:
            resolve("projects", value["project_id"])
        if collection == "reference-links":
            resolve("references", identifier)
        if collection == "profile-links":
            resolve("profiles", identifier)
        if collection == "reviews" and value["revision_sha256"] != pins[value["revision_id"]]["sha256"]:
            raise ValueError("Review does not match the inspected revision")
    # Topological validation with a bounded number of records.
    ready = [identifier for identifier in edges if not edges[identifier]]
    while ready:
        done = ready.pop()
        del edges[done]
        for other, deps in edges.items():
            if done in deps:
                edges[other] = [dep for dep in deps if dep != done]
                if not edges[other]:
                    ready.append(other)
    if edges:
        raise ValueError("Cyclic package ancestry or dependencies")
    added, duplicates = 0, 0
    store = studio.storage
    with studio.lock, store.transaction():
        for reference in store.list("references"):
            if reference["access"] != "public" and "blobs/" + reference["sha256"] in entries:
                raise StudioError("restricted_transfer", "Transfer includes content restricted by this registry")
        for (collection, identifier), (value, raw) in records.items():
            try:
                kept = store.raw(collection, identifier)
            except FileNotFoundError:
                if collection == "reviews" and value.get("registry_id") == studio.registry_id:
                    raise StudioError("package_conflict", "A transfer cannot create a local approval")
                continue
            if kept != raw:
                if collection == "drafts":
                    continue  # Local unsaved work is preserved; drafts are not immutable IDs.
                raise StudioError("package_conflict", f"Existing record differs: {collection}/{identifier}")
        for path, raw in entries.items():
            if path.startswith("blobs/"):
                store.blob(raw)
        for (collection, identifier), (_value, raw) in records.items():
            try:
                store.put_bytes(collection, identifier, raw)
                added += 1
            except FileExistsError:
                duplicates += 1
    return {"added": added, "duplicates": duplicates, "archive_sha256": digest(data),
            "project_ids": sorted(identifier for collection, identifier in records if collection == "projects")}
