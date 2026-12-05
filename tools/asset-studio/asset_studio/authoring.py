"""Project API shared by the GUI proxy and CLI."""
import base64
import shutil
from .portable import export_package, import_package
from .storage import digest
from .unified import media_kind
from .worker import StudioError

JSON = "application/json"


def capabilities(studio):
    result = studio.capabilities()
    result.update(mode="ubuntu", authority="unified", note="One local Ubuntu registry for projects, generation and reviews.")
    for backend in result["backends"]:
        backend["operations"] = [o for o in backend["operations"] if o["media_type"]]
        for operation in backend["operations"]:
            operation["reference_roles"] = [
                {"id": name, "label": name, "media_kinds": sorted({media_kind(m) for m in role["media"]}),
                 "access_classes": ["restricted" if role["access_class"] == "restricted-voice" else "general"],
                 "media_types": role["media"], **{k: role[k] for k in ("min", "max", "conditioning")}}
                for name, role in operation["reference_roles"].items()
            ]
    return result


def project_view(studio, identifier):
    store = studio.storage
    with studio.lock:
        project = store.get("projects", identifier)
        assets = {a["asset_id"]: a for a in store.list("assets") if a["project_id"] == identifier}
        revisions, counts, reviews = [], {}, {}
        rows = {r["revision_id"]: r for r in store.list("revisions") if r["asset_id"] in assets}
        depth = {}
        for rid in rows:
            chain, current = [], rid
            while current in rows and current not in depth:
                chain.append(current)
                current = rows[current]["parent_revision_id"]
            for identifier in reversed(chain):
                depth[identifier] = depth.get(current, 0) + 1
                current = identifier
        for row in sorted(rows.values(), key=lambda r: (r["created_at"], depth[r["revision_id"]], r["revision_id"])):
            asset = assets[row["asset_id"]]
            rid = row["revision_id"]
            counts[row["asset_id"]] = number = counts.get(row["asset_id"], 0) + 1
            view = studio.describe_revision(row)
            try:
                studio.authorize_output(row)
                withheld = False
            except StudioError:
                withheld = True
            for file in view["files"]:
                file["kind"] = "animation" if row["kind"] == "animation.frames" else media_kind(file["media_type"])
                if withheld:
                    file["access_class"] = "restricted"
            view.update(title=asset["title"], number=number, voice_restricted=row["kind"] == "audio.speech",
                        revision_sha256=digest(store.raw("revisions", rid)),
                        withheld=withheld)
            revisions.append(view)
            reviews[rid] = [{**entry, "notes": entry["note"]} for entry in studio.reviews(rid)
                            if entry.get("registry_id") == studio.registry_id]
        jobs = []
        for job in store.list("jobs"):
            req = job["request"]
            if req.get("project_id") == identifier:
                jobs.append({**job, "title": assets[req["asset_id"]]["title"], "request": {
                    **req, "backend_id": req["backend"], "parameters": req["parameters"],
                    "references": req.get("references", []), "profile_version_ids": list(req["profiles"].values()),
                }})
        try:
            draft = store.get("drafts", identifier)
        except FileNotFoundError:
            draft = None
        refs = [studio.reference_view(link["reference_id"]) for link in store.list("reference-links") if link["project_id"] == identifier]
        profiles = [p for p in store.list("profile-links") if p["project_id"] == identifier]
        withdrawals = {r["grant_id"] for r in store.list("withdrawals")}
        for profile in profiles:
            profile["withdrawn"] = profile.get("grant_id") in withdrawals
        exports = [{k: v for k, v in ex.items() if k != "manifest"}
                   for ex in store.list("exports") if ex.get("project_id") == identifier]
        return {**project, "draft": draft, "assets": list(assets.values()), "references": refs, "profiles": profiles,
                "jobs": jobs, "revisions": revisions, "reviews": reviews, "exports": exports}


def route(studio, method, path, read):
    store = studio.storage
    if path == ["capabilities"] and method == "GET":
        return 200, capabilities(studio), JSON
    if path == ["storage"] and method == "GET":
        disk = shutil.disk_usage(store.root)
        usage = {name: sum(p.stat().st_size for p in (store.root / name).rglob("*") if p.is_file())
                 for name in ("blobs", "private-blobs", "restricted-profiles", "temporary")}
        return 200, {"root": str(store.root), "available_bytes": disk.free, "capacity_bytes": disk.total,
                     "used_bytes": sum(usage.values()) + (store.root / "registry.sqlite3").stat().st_size,
                     "partitions": usage}, JSON
    if path == ["packages", "import"] and method == "POST":
        body = read()
        return 201, import_package(studio, base64.b64decode(body["data_base64"], validate=True), body.get("expected_sha256")), JSON
    if path == ["projects"]:
        if method == "POST":
            return 201, studio.create_project(read()), JSON
        return 200, store.list("projects"), JSON
    if len(path) < 2 or path[0] != "projects":
        raise FileNotFoundError
    project, rest = path[1], path[2:]
    store.get("projects", project)
    if method == "GET":
        match rest:
            case []:
                return 200, project_view(studio, project), JSON
            case ["jobs", identifier]:
                job = store.get("jobs", identifier)
                studio.member("assets", job["request"]["asset_id"], project)
                return 200, job, JSON
            case ["media", sha]:
                view = project_view(studio, project)
                for revision in view["revisions"]:
                    for name, slot in revision["slots"].items():
                        for edition in ("runtime", "master"):
                            if sha == slot[edition]["sha256"]:
                                data, media = studio.edition(revision, name, edition)
                                return 200, data, media
                for ref in view["references"]:
                    if ref["access_class"] == "general" and sha == ref["sha256"]:
                        return 200, store.read_blob(sha), ref["media_type"]
                raise FileNotFoundError
            case ["exports", identifier]:
                entry = studio.member("exports", identifier, project)
                if entry["kind"] == "runtime":
                    for pin in entry["manifest"]["pins"]:
                        studio.assert_runtime_rights(pin["revision_id"])
                return 200, store.read_blob(entry["sha256"]), "application/zip"
    if method == "POST":
        body = read()
        match rest:
            case ["references"]:
                return 201, studio.add_reference(project, body), JSON
            case ["profiles"]:
                return 201, studio.add_profile(project, body), JSON
            case ["draft"]:
                draft = {k: body[k] for k in ("title", "option", "prompt", "references", "roles", "profile_version_ids", "dependencies",
                                             "seed", "color") if k in body}
                draft["project_id"] = project
                store.put("drafts", project, draft, replace=True)
                return 200, draft, JSON
            case ["jobs"]:
                return 202, studio.submit({**body, "project_id": project}), JSON
            case ["jobs", identifier, "cancel"]:
                job = store.get("jobs", identifier)
                studio.member("assets", job["request"]["asset_id"], project)
                return 202, studio.cancel(identifier), JSON
            case ["manual"]:
                reference = studio.member("reference-links", body["reference_id"], project)
                ref = store.get("references", reference["reference_id"])
                job = studio.submit({"backend_id": "manual", "operation": "replace", "title": body.get("title") or reference["filename"],
                                     "project_id": project, "target_slot": body.get("target_slot") or "main",
                                     "parent_revision_id": body.get("parent_revision_id"), "prompt": "Manual media import",
                                     "rights": ref["rights"], "references": [{"role": "asset", "reference_id": ref["reference_id"]}]})
                return 202, job, JSON
            case ["revisions", identifier, "review"]:
                studio.revision(identifier, project)
                return 201, studio.review(identifier, {**body, "reviewer": body.get("reviewer", "local owner"),
                                                       "note": body.get("notes") or "Local review decision"}), JSON
            case ["revisions", identifier, "license"]:
                studio.revision(identifier, project)
                return 201, studio.clear_license(identifier, body), JSON
            case ["grants", identifier, "withdraw"]:
                return 201, studio.withdraw(project, identifier, body), JSON
            case ["exports"]:
                return 201, export_package(studio, body.get("kind", "runtime"), body.get("revision_ids", []), project), JSON
    raise FileNotFoundError
