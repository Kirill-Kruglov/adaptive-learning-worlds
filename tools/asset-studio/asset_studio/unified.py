"""Local authoring facade over the same registry that commits generation jobs."""

import base64
import re
from datetime import datetime, timezone

from .media import MEDIA
from .storage import canonical, digest, key
from .worker import Studio, StudioError, now, text, uid


def media_kind(media):
    return media.split("/")[0]


class UnifiedStudio(Studio):
    def __init__(self, storage, adapters=None):
        super().__init__(storage, adapters)
        try:
            self.registry_id = storage.get("settings", "identity")["id"]
        except FileNotFoundError:
            self.registry_id = uid("registry")
            storage.put("settings", "identity", {"id": self.registry_id})

    def create_project(self, body):
        identifier = uid("project")
        project = {"project_id": identifier, "name": text(body["name"], "project name", 90),
                   "description": str(body.get("description", ""))[:1000], "created_at": now()}
        self.storage.put("projects", identifier, project)
        return project

    def member(self, collection, identifier, project):
        record = self.storage.get(collection, identifier)
        if record.get("project_id") != project:
            raise FileNotFoundError(identifier)
        return record

    def revision(self, identifier, project):
        revision = self.storage.get("revisions", identifier)
        self.member("assets", revision["asset_id"], project)
        return revision

    def _grant(self, profile):
        settings = profile["settings"]
        identifier = settings["authorization_id"]
        try:
            grant = self.storage.get("grants", identifier)
        except FileNotFoundError:
            raise StudioError("authorization_required", "Voice profile requires an exact local voice grant") from None
        try:
            self.storage.get("withdrawals", identifier)
        except FileNotFoundError:
            pass
        else:
            raise StudioError("consent_withdrawn", "The voice authorization was withdrawn")
        if grant["reference_id"] != settings["reference_id"]:
            raise StudioError("authorization_required", "Voice profile requires an exact local voice grant")
        if datetime.fromisoformat(grant["expires_at"]) <= datetime.now(timezone.utc):
            raise StudioError("consent_expired", "The voice authorization has expired")
        if not grant["allow_synthesis"]:
            raise StudioError("authorization_required", "The voice authorization does not allow synthesis")
        return grant

    def _plan(self, data):
        backend, profiles, refs = super()._plan(data)
        if data["operation"] != "replace" and any(r["media"].get("frames", 1) > 1 for group in refs.values() for r in group):
            raise StudioError("unsupported_reference", "Supply individual still frames for this operation")
        if "voice" in profiles:
            self._grant(profiles["voice"])
        return backend, profiles, refs

    def restrict_output(self, data, profiles):
        return "voice" in profiles

    def commit_revision(self, jid, data, profiles, revision):
        asset = self.storage.get("assets", data["asset_id"])
        if "voice" in profiles:
            grant = self._grant(profiles["voice"])
            for name in revision["changed_slots"]:
                provenance = revision["slots"][name]["provenance"]
                provenance["voice_grant_id"] = grant["grant_id"]
                provenance["references"]["voice"] = [{"sha256": i["sha256"]} for i in provenance["references"]["voice"]]
        if revision["parent_revision_id"]:
            parent = self.storage.get("revisions", revision["parent_revision_id"])
            for name in revision["changed_slots"]:
                if name in parent["slots"] and media_kind(parent["slots"][name]["runtime"]["media_type"]) != media_kind(revision["slots"][name]["runtime"]["media_type"]):
                    raise StudioError("slot_kind_mismatch", "A replacement must preserve the slot's media family")
        revision["kind"] = asset["kind"]
        revision["kind_version"] = 1
        revision["dependencies"] = data["dependencies"]
        if "voice" in profiles:
            revision["synthetic_speech"] = True
        revision["brief"] = {field: data[field] for field in ("prompt", "backend", "operation", "references", "parameters") if field in data}
        revision["brief"]["backend_id"] = data["backend"]
        revision["brief"]["profile_version_ids"] = list(data["profiles"].values())
        with self.storage.transaction():
            super().commit_revision(jid, data, profiles, revision)

    def submit(self, body):
        with self.lock:
            return self._submit(body)

    def _submit(self, body):
        data = dict(body)
        data.setdefault("profiles", {})
        retry = data.pop("idempotency_key", None)
        if retry:
            request_sig = digest(canonical(body))
            token = digest((str(data.get("project_id")) + ":" + text(retry, "idempotency key", 120)).encode())
            try:
                earlier = self.storage.get("idempotency", token)
            except FileNotFoundError:
                pass
            else:
                if earlier["request_sha256"] != request_sig:
                    raise StudioError("idempotency_conflict", "That retry key already belongs to a different request")
                return self.storage.get("jobs", earlier["job_id"])
        parent = self.storage.get("revisions", data["parent_revision_id"]) if data.get("parent_revision_id") else None
        if parent:
            asset = self.storage.get("assets", parent["asset_id"])
            data["asset_id"] = parent["asset_id"]
            data.setdefault("dependencies", parent["dependencies"])
        else:
            chosen = data.get("asset_id") or uid("asset")
            try:
                asset = self.storage.get("assets", chosen)
            except FileNotFoundError:
                asset = None
            if asset:
                raise StudioError("parent_required", "Existing assets require an explicitly pinned parent revision")
            operation = data["operation"]
            kind = {"image-edit": "image.still", "character": "image.sprite", "animation": "media.clip",
                    "flipbook": "animation.frames", "keyframes": "animation.keyframes",
                    "sound": "audio.sfx", "speech": "audio.speech"}.get(operation)
            if operation == "replace":
                ref = self.storage.get("references", data["references"][0]["reference_id"])
                kind = {"image": "image.still", "audio": "audio.sfx", "video": "media.clip"}[media_kind(ref["media_type"])]
                if ref["media"].get("frames", 1) > 1:
                    kind = "animation.frames"
            asset = {"asset_id": key(chosen), "kind": kind, "project_id": data.get("project_id"),
                     "title": text(data.get("title") or "Untitled asset", "title", 100), "created_at": now()}
            data["asset_id"] = chosen
        if asset["project_id"] != data.get("project_id"):
            raise StudioError("project_mismatch", "The parent is in a different project")
        if parent:
            formats = {"image-edit": {"image.still", "image.sprite"}, "character": {"image.sprite"},
                       "animation": {"media.clip"}, "flipbook": {"animation.frames"},
                       "keyframes": {"animation.keyframes"}, "sound": {"audio.sfx"}, "speech": {"audio.speech"}}
            if data["operation"] == "replace" and asset["kind"] not in {"image.still", "image.sprite", "media.clip", "audio.sfx"}:
                raise StudioError("asset_kind_mismatch", "This kind needs a kind-aware correction")
            if data["operation"] == "replace":
                ref = self.storage.get("references", data["references"][0]["reference_id"])
                if ref["media"].get("frames", 1) > 1 and asset["kind"] != "animation.frames":
                    raise StudioError("asset_kind_mismatch", "An animated file cannot replace a still slot")
            if data["operation"] != "replace" and asset["kind"] not in formats.get(data["operation"], set()):
                raise StudioError("asset_kind_mismatch", "Choose a correction that retains the logical asset kind")
        with self.lock, self.storage.transaction():
            if not parent:
                self.storage.put("assets", asset["asset_id"], asset)
            if asset["project_id"]:
                project = asset["project_id"]
                self.storage.get("projects", project)
                for ref in data.get("references", []):
                    self.member("reference-links", ref["reference_id"], project)
                profile_ids = data.get("profile_version_ids", data.get("profiles", []))
                for pid in (profile_ids.values() if isinstance(profile_ids, dict) else profile_ids):
                    self.member("profile-links", pid, project)
            pins = data.get("dependencies", [])
            if not isinstance(pins, list) or len(pins) > 20:
                raise ValueError("Provide up to 20 exact revision pins")
            for pin in pins:
                revision = self.storage.get("revisions", pin["revision_id"])
                if (pin["asset_id"] != revision["asset_id"]
                        or pin["sha256"] != digest(self.storage.raw("revisions", pin["revision_id"]))):
                    raise StudioError("dependency_mismatch", "Dependency revision and hash must match")
            data["dependencies"] = pins
            data["parameters"] = data.get("parameters", {})
            job = super().submit(data)
            if retry:
                self.storage.put("idempotency", token, {"job_id": job["job_id"], "request_sha256": request_sig})
            return job

    def add_reference(self, project, body):
        access = {"general": "public", "restricted": "restricted-voice", "public": "public",
                  "restricted-voice": "restricted-voice"}[body.get("access_class", "general")]
        source = "Restricted local reference" if access != "public" else body.get("source") or "Local import"
        data = base64.b64decode(body["data_base64"], validate=True)
        filename = "Restricted voice reference.wav" if access != "public" else text(body["filename"], "filename", 180)
        with self.storage.transaction():
            record = self.import_media(data, body["media_type"], {"license": body.get("license") or "Pending", "source": source}, access)
            self.storage.put("reference-links", record["reference_id"],
                             {"reference_id": record["reference_id"], "project_id": project, "filename": filename})
        return self.reference_view(record["reference_id"])

    def import_media(self, data, media_type, rights, access="public"):
        hash_value = digest(data)
        with self.storage.transaction():
            if any(ref["sha256"] == hash_value and ref["access"] != access for ref in self.storage.list("references")):
                raise StudioError("restricted_reference", "This content already has a different reference access class")
            return super().import_media(data, media_type, rights, access)

    def reference_view(self, identifier):
        ref = self.storage.get("references", identifier)
        link = self.storage.get("reference-links", identifier)
        restricted = ref["access"] != "public"
        return {**link, "media_type": ref["media_type"], "kind": media_kind(ref["media_type"]),
                "access_class": "restricted" if restricted else "general", "byte_length": ref["bytes"],
                "sha256": None if restricted else ref["sha256"], **ref["rights"]}

    def add_profile(self, project, body):
        previous = body.get("previous_version_id")
        current = self.member("profile-links", previous, project) if previous else None
        name = current["id"] if current else uid("profile")
        display = text(body["name"], "profile name", 100)
        kind = body["type"]
        settings = dict(body.get("settings", {"prompt": body.get("description", "")}))
        with self.lock, self.storage.transaction():
            if kind == "voice":
                settings = dict(body.get("voice") or {})
                rid = settings["reference_id"]
                self.member("reference-links", rid, project)
                reference = self.storage.get("references", rid)
                if reference["access"] != "restricted-voice":
                    raise StudioError("authorization_required", "Voice grants need a restricted WAV")
                for withdrawal in self.storage.list("withdrawals"):
                    saved = self.storage.get("grants", withdrawal["grant_id"])
                    if self.storage.get("references", saved["reference_id"])["sha256"] == reference["sha256"]:
                        raise StudioError("consent_withdrawn", "This voice reference has a withdrawn local grant")
                grant_id = uid("grant")
                expiry = datetime.fromisoformat(settings["expires_at"])
                if expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
                    raise ValueError("Use a future voice expiration with a timezone")
                grant = {"grant_id": grant_id, "reference_id": rid, "project_id": project, "expires_at": expiry.isoformat(),
                         "allow_synthesis": settings.get("allow_synthesis") is True, "created_at": now(),
                         "scope": "local owner review"}
                # The private profile holds the transcript and the owner-held evidence pointer.
                settings["evidence"] = text(settings["authorization_id"], "permission record", 160)
                settings["authorization_id"] = grant_id
                self.storage.put("grants", grant_id, grant)
            profile = self.create_profile({"type": kind, "name": name, "previous_version_id": previous,
                                           "description": "" if kind == "voice" else body.get("description", ""),
                                           "settings": settings})
            link = {"profile_version_id": profile["profile_id"], "profile_id": name, "id": name,
                    "number": profile["version"], "name": display, "type": kind, "project_id": project,
                    "description": "Restricted voice" if kind == "voice" else body.get("description", "")}
            if kind == "voice":
                link["grant_id"] = grant_id
            self.storage.put("profile-links", profile["profile_id"], link)
            return link

    def withdraw(self, project, identifier, body):
        grant = self.member("grants", identifier, project)
        with self.lock, self.storage.transaction():
            hash_value = self.storage.get("references", grant["reference_id"])["sha256"]
            grants = {entry["grant_id"] for entry in self.storage.list("grants")
                      if self.storage.get("references", entry["reference_id"])["sha256"] == hash_value}
            affected = [row["revision_id"] for row in self.storage.list("revisions") if self.voice_grants(row) & grants]
            reason = text(body["reason"], "withdrawal reason", 500)
            withdrawn = {row["grant_id"] for row in self.storage.list("withdrawals")}
            for gid in grants - withdrawn:
                self.storage.put("withdrawals", gid, {"grant_id": gid, "withdrawn_at": now(),
                                 "affected_revisions": affected, "reason": reason})
            for jid, cancel in self.active.items():
                request = self.storage.get("jobs", jid)["request"]
                pid = request["profiles"].get("voice")
                if pid and self.storage.get("profiles", pid)["settings"]["authorization_id"] in grants:
                    cancel.set()
            return self.storage.get("withdrawals", identifier)

    @staticmethod
    def voice_grants(revision):
        return {p["voice_grant_id"] for slot in revision["slots"].values()
                if "voice_grant_id" in (p := slot["provenance"])}

    def authorize_output(self, revision):
        for slot in revision["slots"].values():
            provenance = slot["provenance"]
            if provenance.get("voice_grant_id"):
                self._grant(self.storage.get("profiles", provenance["profiles"]["voice"]["profile_id"]))

    def edition(self, revision, slot, edition):
        self.authorize_output(revision)
        entry = revision["slots"][slot]
        file = entry[edition]
        restricted = bool(entry["provenance"].get("voice_grant_id"))
        if not restricted and any(
            ref["access"] != "public" and ref["sha256"] == file["sha256"]
            for ref in self.storage.list("references")
        ):
            raise StudioError("restricted_reference", "This content is a restricted reference")
        return self.storage.read_blob(file["sha256"], restricted=restricted), file["media_type"]

    def output_bytes(self, hash_value):
        if any(r["sha256"] == hash_value and r["access"] != "public" for r in self.storage.list("references")):
            raise FileNotFoundError(hash_value)
        for revision in self.storage.list("revisions"):
            for name, slot in revision["slots"].items():
                for version in ("master", "runtime"):
                    if slot[version]["sha256"] == hash_value:
                        return self.edition(revision, name, version)[0]
        raise FileNotFoundError(hash_value)

    def review(self, rid, body):
        with self.lock, self.storage.transaction():
            revision = self.storage.get("revisions", rid)
            self.authorize_output(revision)
            decision = body.get("decision")
            if decision not in {"approved", "rejected", "withdrawn"}:
                raise ValueError("Invalid review decision")
            identifier = uid("review")
            entry = {"review_id": identifier, "revision_id": rid, "registry_id": self.registry_id,
                     "revision_sha256": digest(self.storage.raw("revisions", rid)), "decision": decision,
                     "reviewer": text(body.get("reviewer"), "reviewer", 120), "note": text(body.get("note"), "review note", 500),
                     "reviewed_files": {n: s["runtime"]["sha256"] for n, s in revision["slots"].items()}, "created_at": now()}
            self.storage.put("reviews", identifier, entry)
            return entry

    def clear_license(self, rid, body):
        revision = self.storage.get("revisions", rid)
        self.authorize_output(revision)
        if body.get("confirm_components") is not True:
            raise StudioError("license_required", "Confirm review of inputs, model components and output terms")
        record = {"clearance_id": uid("rights"), "revision_id": rid, "registry_id": self.registry_id,
                  "revision_sha256": digest(self.storage.raw("revisions", rid)), "scope": "local-runtime",
                  "reviewer": text(body["reviewer"], "reviewer", 100), "evidence": text(body["evidence"], "license evidence"),
                  "created_at": now()}
        self.storage.put("clearances", record["clearance_id"], record)
        return record

    def assert_runtime_rights(self, rid):
        revision = self.storage.get("revisions", rid)
        self.authorize_output(revision)
        reviews = [r for r in self.reviews(rid) if r.get("registry_id") == self.registry_id]
        hash_value = digest(self.storage.raw("revisions", rid))
        if not reviews or reviews[-1]["decision"] != "approved" or reviews[-1]["revision_sha256"] != hash_value:
            raise StudioError("approval_required", f"Approve exact revision {rid} before runtime export")
        clearances = [r for r in self.storage.list("clearances")
                      if r["revision_sha256"] == hash_value and r["registry_id"] == self.registry_id]
        if not clearances:
            raise StudioError("license_required", f"Record local runtime license clearance for {rid}")
        return reviews[-1], clearances[-1]

    def export(self, revisions):
        from .portable import export_package
        return export_package(self, "runtime", revisions)
