"""Persistent jobs and immutable asset records, independent of transport."""

import copy
import io
import math
import threading
import time
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .backends import Adapter, Request, discover, role
from .media import MEDIA, MAX_MEDIA, Cancelled, derivative, inspect
from .storage import canonical, digest, key

API = "alw.asset-studio.api.v1"
REVISION = "alw.asset-studio.revision.v1"
PACKAGE = "alw.asset-studio.package.v1"
TERMINAL = {"failed", "succeeded", "cancelled"}


class StudioError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def uid(prefix):
    return prefix + "-" + uuid4().hex


def text(value, field, maximum=1500):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{field} requires 1–{maximum} characters")
    return value


def object_value(value, field):
    if not isinstance(value, dict):
        raise ValueError(f"{field} requires an object")
    canonical(value)
    return value


class Studio:
    def __init__(self, storage, adapters=None):
        self.storage = storage
        self.adapters = adapters if adapters is not None else discover()
        self.adapters = {**self.adapters, "manual": Adapter(
            "manual", "1", {"replace": {"asset": role(list(MEDIA))}},
            lambda _operation, req: (req.refs["asset"][0], req.params["manual_media"], {"method": "manual import"}),
        )}
        self.lock = threading.RLock()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="asset-worker")
        self.active = {}
        for job in self.storage.list("jobs"):
            if job["status"] not in TERMINAL:
                self._change(job["job_id"], status="failed", phase="interrupted",
                             error={"code": "worker_restarted", "message": "Previous worker stopped before completion"})

    def close(self):
        with self.lock:
            for flag in self.active.values():
                flag.set()
        self.pool.shutdown(wait=True)

    def capabilities(self):
        return {"schema": API, "backends": [adapter.describe() for adapter in self.adapters.values()]}

    def import_media(self, data, media, rights, access="public"):
        if media not in MEDIA or not 0 < len(data) <= MAX_MEDIA:
            raise ValueError("Unsupported media type or size")
        if access not in {"public", "restricted-voice"}:
            raise ValueError("Unknown reference access class")
        if access == "restricted-voice" and media != "audio/wav":
            raise ValueError("Voice conditioning references require WAV")
        self._rights(rights)
        with tempfile.TemporaryDirectory(dir=getattr(self.storage, "jobs_dir", None)) as directory:
            path = Path(directory) / ("input." + MEDIA[media][0])
            path.write_bytes(data)
            info = inspect(path, media, threading.Event())
        rid = uid("ref")
        record = {"reference_id": rid, "sha256": self.storage.blob(data, restricted=access != "public"),
                  "media_type": media, "access": access, "access_class": access, "bytes": len(data),
                  "rights": rights, "media": info}
        self.storage.put("references", rid, record)
        return record

    @staticmethod
    def _rights(rights):
        object_value(rights, "rights")
        text(rights.get("license"), "license", 240)
        text(rights.get("source"), "source", 500)

    def create_profile(self, body):
        kind = body.get("type", body.get("kind"))
        if kind not in {"style", "character", "voice"}:
            raise ValueError("Unknown profile kind")
        name = key(body.get("name"))
        with self.lock:
            return self._write_profile(body, kind, name)

    def _write_profile(self, body, kind, name):
        number = body.get("version", 1)
        previous_id = body.get("previous_version_id")
        if previous_id:
            previous = self.storage.get("profiles", previous_id)
            if previous["name"] != name or previous["kind"] != kind:
                raise ValueError("Previous profile belongs to a different profile")
            number = previous["version"] + 1
        if type(number) is not int or not 1 <= number <= 9999:
            raise ValueError("Profile version must be a positive integer")
        settings = object_value(body.get("settings", {}), "profile settings")
        if kind == "voice":
            ref = self.storage.get("references", settings.get("reference_id"))
            basis = settings.get("basis")
            if ref["access"] != "restricted-voice" or basis not in {
                "written-speaker-permission", "licensed-synthetic-reference",
            } or settings.get("allow_synthesis") is not True:
                raise StudioError("authorization_required", "Voice profile needs authorized restricted reference audio")
            text(settings.get("authorization_id"), "authorization reference", 240)
            text(settings.get("transcript"), "reference transcript")
        profile_id = f"{kind}.{name}.{number}"
        record = {"profile_id": profile_id, "profile_version_id": profile_id, "kind": kind, "name": name,
                  "version": number, "previous_version_id": previous_id, "description": body.get("description", ""),
                  "settings": settings, "sha256": digest(canonical(settings))}
        self.storage.put("profiles", profile_id, record)
        return self.public_profile(record)

    @staticmethod
    def public_profile(record):
        if record["kind"] != "voice":
            return record
        return {k: v for k, v in record.items() if k != "settings"}

    def _plan(self, data):
        backend = self.adapters.get(data.get("backend"))
        if not backend or not backend.version:
            raise StudioError("backend_unavailable", "Requested backend is not available")
        operation = data.get("operation")
        if operation not in backend.operations:
            raise StudioError("unsupported_operation", "Requested backend does not implement that operation")
        definitions = backend.operations[operation]
        profiles = {}
        for kind, profile_id in object_value(data.get("profiles", {}), "profiles").items():
            record = self.storage.get("profiles", profile_id)
            if record["kind"] != kind:
                raise ValueError("Profile kind does not match the request")
            profiles[kind] = record
        refs = {name: [] for name in definitions}
        input_refs = data.get("references", [])
        if not isinstance(input_refs, list) or len(input_refs) > 16:
            raise ValueError("references requires a list of at most 16 typed inputs")
        for item in input_refs:
            object_value(item, "reference")
            name = item.get("role")
            if name not in definitions:
                raise StudioError("unsupported_reference", "Reference role is unsupported: " + str(name))
            record = self.storage.get("references", item.get("reference_id"))
            if record["media_type"] not in definitions[name]["media"]:
                raise StudioError("unsupported_reference", "Reference media is unsupported for role " + name)
            if name == "voice":
                profile = profiles.get("voice", {}).get("settings", {})
                if record["access"] != "restricted-voice" or profile.get("reference_id") != record["reference_id"]:
                    raise StudioError("authorization_required", "Speech requires the exact reference authorized by its pinned voice profile")
            elif record["access"] != "public":
                raise StudioError("authorization_required", "Voice material cannot enter general generation or packaging")
            refs[name].append(record)
        for name, policy in definitions.items():
            if not policy["min"] <= len(refs[name]) <= policy["max"]:
                raise StudioError("unsupported_reference", "Missing or excess references for role " + name)
        if "voice" in profiles and "voice" not in definitions:
            raise StudioError("unsupported_reference", "This operation does not accept a voice profile")
        return backend, profiles, refs

    def submit(self, data):
        data = copy.deepcopy(object_value(data, "job"))
        data["backend"] = data.get("backend_id", data.get("backend"))
        if "profile_version_ids" in data:
            profile_ids = data["profile_version_ids"]
            if isinstance(profile_ids, list):
                records = [self.storage.get("profiles", pid) for pid in profile_ids]
                data["profiles"] = {record["kind"]: record["profile_id"] for record in records}
                if len(data["profiles"]) != len(records):
                    raise ValueError("Only one profile version of each kind is allowed per job")
            else:
                data["profiles"] = profile_ids
        text(data.get("prompt"), "prompt")
        parent = data.get("parent_revision_id")
        parent_revision = self.storage.get("revisions", parent) if parent else None
        asset = key(data.get("asset_id") or (parent_revision["asset_id"] if parent_revision else uid("asset")))
        data["asset_id"] = asset
        data.setdefault("rights", {"license": "pending owner rights review", "source": "local generation job"})
        self._rights(data["rights"])
        if parent:
            if parent_revision["asset_id"] != asset:
                raise ValueError("Parent belongs to a different asset")
        slots = data.get("outputs", {data.get("target_slot", "main"): data.get("parameters", {})})
        data["outputs"] = slots
        if not isinstance(slots, dict) or not 1 <= len(slots) <= 8:
            raise ValueError("Expected 1–8 named output slots")
        for slot, params in slots.items():
            key(slot)
            object_value(params, "output parameters")
        self._plan(data)  # Early feedback before queueing a known unsupported operation.
        with self.lock:
            if len(self.active) >= 64:
                raise StudioError("queue_full", "The local worker queue is full")
            jid = uid("job")
            job = {"schema": API, "job_id": jid, "status": "queued", "progress": 0, "phase": "queued",
                   "created_at": now(), "request": data, "error": None, "revision_id": None,
                   "output_revision_ids": []}
            self.storage.put("jobs", jid, job)
            flag = self.active[jid] = threading.Event()
            self.pool.submit(self._execute, jid, data, flag)
            return job

    def _change(self, jid, **updates):
        with self.lock:
            job = self.storage.get("jobs", jid)
            self.storage.put("jobs", jid, {**job, **updates, "updated_at": now()}, replace=True)

    def cancel(self, jid):
        with self.lock:
            job = self.storage.get("jobs", jid)
            if job["status"] not in TERMINAL:
                self.active[jid].set()
                status = "cancelled" if job["status"] == "queued" else "running"
                self._change(jid, status=status, phase="cancelled" if status == "cancelled" else "cancelling")
            return self.storage.get("jobs", jid)

    def _execute(self, jid, data, cancel):
        began = time.monotonic()
        try:
            with self.lock:
                if cancel.is_set():
                    raise Cancelled
                self._change(jid, status="running", phase="preparing")
            backend, profiles, refs = self._plan(data)
            parent = data.get("parent_revision_id")
            slots = self.storage.get("revisions", parent)["slots"] if parent else {}
            inputs = {role_name: [
                self.storage.read_blob(ref["sha256"], restricted=ref["access"] != "public") for ref in records
            ] for role_name, records in refs.items()}
            items = list(data["outputs"].items())
            with tempfile.TemporaryDirectory(prefix="asset-studio-", dir=getattr(self.storage, "jobs_dir", None)) as directory:
                for index, (slot, params) in enumerate(items):
                    if cancel.is_set():
                        raise Cancelled
                    def progress(value, phase):
                        if math.isfinite(value):
                            with self.lock:
                                if not cancel.is_set():
                                    job = self.storage.get("jobs", jid)
                                    value = (index + min(1, max(0, value))) / len(items)
                                    self._change(jid, progress=max(job["progress"], min(.99, value)), phase=phase)

                    progress(.02, "generating " + slot)
                    work = Path(directory) / slot
                    work.mkdir()
                    effective = dict(params)
                    if backend.id == "manual":
                        effective["manual_media"] = refs["asset"][0]["media_type"]
                    request = Request(data["prompt"], effective, profiles, inputs, work, cancel, progress)
                    raw, media, model = backend.generate(data["operation"], request)
                    progress(.82, "packaging " + slot)
                    cooked, delivery_media, recipe, info, out_info = derivative(raw, media, cancel, work)
                    restricted = self.restrict_output(data, profiles)
                    slots[slot] = {
                        "master": self._file(raw, media, info, restricted), "runtime": self._file(cooked, delivery_media, out_info, restricted),
                        "post_processing": recipe, "rights": data["rights"], "provenance": {
                            "backend": backend.id, "version": backend.version, "operation": data["operation"],
                            "prompt": data["prompt"], "parameters": params, "model": model,
                            "profiles": {kind: {"profile_id": profile["profile_id"], "sha256": profile["sha256"]}
                                         for kind, profile in profiles.items()},
                            "references": {kind: [{k: ref[k] for k in ("reference_id", "sha256", "media_type", "rights")}
                                                   for ref in records] for kind, records in refs.items()},
                        },
                    }
            with self.lock:
                if cancel.is_set():
                    raise Cancelled
                rid = uid("rev")
                revision = {"schema": REVISION, "revision_id": rid, "asset_id": data["asset_id"],
                            "parent_revision_id": parent, "created_at": now(), "job_id": jid,
                            "changed_slots": list(data["outputs"]), "slots": slots,
                            "metrics": {"wall_seconds": round(time.monotonic() - began, 3)}}
                self.commit_revision(jid, data, profiles, revision)
        except Cancelled:
            self._change(jid, status="cancelled", phase="cancelled")
        except Exception as error:
            if cancel.is_set():
                self._change(jid, status="cancelled", phase="cancelled")
            else:
                self._change(jid, status="failed", phase="failed", error={
                    "code": getattr(error, "code", "generation_failed"),
                    "message": str(error)[:600] or type(error).__name__,
                })
        finally:
            with self.lock:
                self.active.pop(jid, None)

    def restrict_output(self, data, profiles):
        return False

    def commit_revision(self, jid, data, profiles, revision):
        rid = revision["revision_id"]
        self.storage.put("revisions", rid, revision)
        self._change(jid, status="succeeded", progress=1, phase="complete", revision_id=rid,
                     output_revision_ids=[rid])

    def _file(self, data, media, info, restricted=False):
        return {"sha256": self.storage.blob(data, restricted=restricted), "media_type": media, "bytes": len(data), "media": info}

    def output_bytes(self, hash_value):
        if any(r["sha256"] == hash_value and r["access"] != "public" for r in self.storage.list("references")):
            raise FileNotFoundError
        return self.storage.read_blob(hash_value)

    @staticmethod
    def describe_revision(revision):
        slots = revision["slots"]
        files = []
        for name, slot in sorted(slots.items()):
            file = slot["runtime"]
            extension = MEDIA[file["media_type"]][0]
            files.append({"slot": name, "filename": name + "." + extension, "media_type": file["media_type"],
                          "sha256": file["sha256"], "byte_length": file["bytes"]})
        licenses = {slot["rights"]["license"] for slot in slots.values()}
        return {**revision, "files": files, "license": next(iter(licenses)) if len(licenses) == 1 else None,
                "provenance": {name: slot["provenance"] for name, slot in slots.items()}}

    def review(self, rid, body):
        record = self.storage.get("revisions", rid)
        decision = body.get("decision")
        if decision not in {"approved", "rejected", "withdrawn"}:
            raise ValueError("Invalid review decision")
        actor = text(body.get("reviewer"), "reviewer", 120)
        with self.lock:
            reviews = self.reviews(rid)
            review = {"review_id": f"{rid}.{len(reviews) + 1:06d}", "revision_id": rid,
                      "revision_sha256": digest(canonical(record)), "decision": decision, "reviewer": actor,
                      "note": text(body.get("note"), "review note", 500), "created_at": now()}
            self.storage.put("reviews", review["review_id"], review)
        return review

    def reviews(self, rid):
        return [review for review in self.storage.list("reviews") if review["revision_id"] == rid]

    def export(self, revisions):
        if not isinstance(revisions, list) or not 1 <= len(revisions) <= 20:
            raise ValueError("Export requires 1–20 revisions")
        bundle = {}
        total_size = 0
        entries = []
        with self.lock:
            for rid in sorted(set(revisions)):
                record = self.storage.get("revisions", rid)
                reviews = self.reviews(rid)
                if (not reviews or reviews[-1]["decision"] != "approved"
                        or reviews[-1]["revision_sha256"] != digest(canonical(record))):
                    raise StudioError("approval_required", "Exact revision needs a current approval: " + rid)
                for name, slot in sorted(record["slots"].items()):
                    runtime = slot["runtime"]
                    hash_value = runtime["sha256"]
                    path = "media/" + hash_value + "." + MEDIA[runtime["media_type"]][0]
                    if path not in bundle:
                        total_size += runtime["bytes"]
                        if total_size > 128 * 1024 * 1024:
                            raise ValueError("One export is limited to 128 MiB of runtime media")
                        bundle[path] = self.output_bytes(hash_value)
                    entries.append({"revision_id": rid, "asset_id": record["asset_id"], "slot": name,
                                    "path": path, **runtime, "rights": slot["rights"],
                                    "review_id": reviews[-1]["review_id"]})
        manifest = {"schema": PACKAGE, "entries": entries}
        bundle["manifest.json"] = canonical(manifest)
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
            for name, value in sorted(bundle.items()):
                archive.writestr(zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0)), value)
        data = stream.getvalue()
        eid = self.storage.blob(data)
        record = {"export_id": eid, "sha256": eid, "manifest": manifest}
        try:
            self.storage.put("exports", eid, record)
        except FileExistsError:
            pass
        return record
