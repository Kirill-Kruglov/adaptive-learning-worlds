import base64
import tempfile
import threading
import time
import unittest
from pathlib import Path

from asset_studio.backup import backup, restore
from asset_studio.backends import flite_clip
from asset_studio.demo import REF_TEXT
from asset_studio.portable import export_package, import_package, read_package, zip_bytes
from asset_studio.registry import Registry
from asset_studio.storage import canonical, digest
from asset_studio.unified import UnifiedStudio
from asset_studio.worker import StudioError


class UnifiedTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.studio = self.registry("studio")
        self.store = self.studio.storage
        self.project = self.studio.create_project({"name": "Production test"})["project_id"]

    def registry(self, name):
        storage = Registry(self.path / name)
        studio = UnifiedStudio(storage)
        self.addCleanup(storage.close)
        self.addCleanup(studio.close)
        return studio

    def produce(self, req):
        job = self.studio.submit(req)
        for _ in range(300):
            result = self.store.get("jobs", job["job_id"])
            if result["status"] in {"succeeded", "failed", "cancelled"}:
                self.assertEqual(result["status"], "succeeded", result["error"])
                return self.store.get("revisions", result["revision_id"])
            time.sleep(.02)
        self.fail("Timed out waiting for generation")

    def test_pins_revisions_review_gates_and_portable_import(self):
        req = {"project_id": self.project, "backend_id": "procedural-foley", "operation": "sound",
               "prompt": "A chime", "title": "Original", "outputs": {"near": {"pitch": 310}, "far": {"pitch": 400}},
               "idempotency_key": "fixture"}
        first = self.produce(req)
        before = self.store.raw("revisions", first["revision_id"])
        self.assertEqual(self.studio.submit(req)["revision_id"], first["revision_id"])
        with self.assertRaisesRegex(StudioError, "retry key"):
            self.studio.submit({**req, "prompt": "Different prompt"})
        corrected = self.produce({"project_id": self.project, "backend_id": "procedural-foley", "operation": "sound",
                                  "prompt": "Tune the near chime", "parent_revision_id": first["revision_id"],
                                  "target_slot": "near", "parameters": {"pitch": 650}})
        rid = corrected["revision_id"]
        self.assertEqual(corrected["asset_id"], first["asset_id"])
        self.assertEqual(corrected["slots"]["far"], first["slots"]["far"])
        self.assertNotEqual(corrected["slots"]["near"], first["slots"]["near"])
        self.assertEqual(before, self.store.raw("revisions", first["revision_id"]))
        pin = {"asset_id": first["asset_id"], "revision_id": rid, "sha256": digest(self.store.raw("revisions", rid))}
        dependent = self.produce({**req, "title": "Composite", "idempotency_key": "composite", "dependencies": [pin]})

        def rights(rev):
            self.studio.review(rev, {"decision": "approved", "reviewer": "test", "note": "fixture"})
            self.studio.clear_license(rev, {"confirm_components": True, "reviewer": "test", "evidence": "fixture"})

        with self.assertRaisesRegex(StudioError, "Approve exact revision"):
            export_package(self.studio, "runtime", [dependent["revision_id"]], self.project)
        rights(dependent["revision_id"])
        with self.assertRaisesRegex(StudioError, "Approve exact revision"):
            export_package(self.studio, "runtime", [dependent["revision_id"]], self.project)
        rights(rid)
        self.assertEqual(export_package(self.studio, "runtime", [dependent["revision_id"]], self.project)["revision_count"], 2)

        descriptor = export_package(self.studio, "project", project=self.project)
        data = self.store.read_blob(descriptor["sha256"])
        self.assertEqual(descriptor["sha256"], export_package(self.studio, "project", project=self.project)["sha256"])
        dest = self.registry("receiving")
        imported = import_package(dest, data, digest(data))
        self.assertGreater(imported["added"], 0)
        self.assertEqual(dest.storage.get("revisions", dependent["revision_id"])["dependencies"], [pin])
        self.assertEqual(import_package(dest, data)["added"], 0)
        with self.assertRaisesRegex(StudioError, "Approve exact revision"):
            dest.assert_runtime_rights(rid)
        with self.assertRaisesRegex(ValueError, "expected hash"):
            import_package(dest, data, "0" * 64)

        manifest, entries = read_package(data)
        path = f"records/assets/{first['asset_id']}.json"
        entries[path] += b" "
        def repack():
            value = canonical(manifest)
            return zip_bytes({**entries, "manifest.json": value, "manifest.sha256": digest(value).encode() + b"\n"})
        with self.assertRaisesRegex(ValueError, "mismatch"):
            import_package(dest, repack())
        manifest["payload"][path] = {"sha256": digest(entries[path]), "bytes": len(entries[path])}
        with self.assertRaisesRegex(StudioError, "Existing record differs"):
            import_package(dest, repack())

    def test_restricted_voice_withdrawal_private_backup_and_restore(self):
        if not self.studio.adapters["flite-pacing"].version:
            self.skipTest("Installed FFmpeg lacks Flite")
        voice = flite_clip(REF_TEXT, self.path, threading.Event()).read_bytes()
        ref = self.studio.add_reference(self.project, {"data_base64": base64.b64encode(voice).decode(),
                                        "media_type": "audio/wav", "access_class": "restricted",
                                        "license": "Stock synthetic Flite test fixture"})
        with self.assertRaisesRegex(StudioError, "access class"):
            self.studio.import_media(voice, "audio/wav", {"license": "fixture", "source": "fixture"})
        profile = {"name": "Synthetic fixture", "type": "voice",
                   "voice": {"reference_id": ref["reference_id"], "authorization_id": "synthetic test grant",
                             "basis": "licensed-synthetic-reference", "transcript": REF_TEXT, "stock_voice": "kal16",
                             "allow_synthesis": True, "expires_at": "2099-01-01T00:00:00+00:00"}}
        link = self.studio.add_profile(self.project, profile)
        second = self.studio.add_profile(self.project, {**profile, "previous_version_id": link["profile_version_id"]})
        generated = self.produce({"project_id": self.project, "backend_id": "flite-pacing", "operation": "speech",
                                  "prompt": "The lantern is ready", "profile_version_ids": [second["profile_version_id"]],
                                  "references": [{"role": "voice", "reference_id": ref["reference_id"]}]})
        self.assertTrue(self.studio.edition(generated, "main", "runtime")[0])
        descriptor = export_package(self.studio, "project", project=self.project)
        manifest, members = read_package(self.store.read_blob(descriptor["sha256"]))
        self.assertEqual(manifest["omitted_revision_ids"], [generated["revision_id"]])
        self.assertNotIn("blobs/" + digest(voice), members)
        self.assertFalse(any(b"synthetic test grant" in raw for raw in members.values()))
        self.studio.withdraw(self.project, link["grant_id"], {"reason": "Automated consent withdrawal check"})
        with self.assertRaisesRegex(StudioError, "authorization was withdrawn"):
            self.studio.edition(generated, "main", "runtime")
        with self.assertRaisesRegex(StudioError, "withdrawn local grant"):
            self.studio.add_profile(self.project, profile)
        archive = self.path / "private.zip"
        with self.assertRaisesRegex(ValueError, "private voice data"):
            backup(self.store.root, archive)
        backup(self.store.root, archive, include_restricted=True)
        with self.assertRaisesRegex(ValueError, "private local backup"):
            restore(archive, self.path / "restored")
        restored_path = restore(archive, self.path / "restored", include_restricted=True)
        with self.assertRaises(FileExistsError):
            restore(archive, restored_path, include_restricted=True)
        restored = self.registry("restored")
        self.assertEqual(restored.registry_id, self.studio.registry_id)
        self.assertEqual(restored.storage.read_blob(digest(voice), restricted=True), voice)
        self.assertEqual(restored.storage.get("revisions", generated["revision_id"]), generated)
        with self.assertRaisesRegex(StudioError, "authorization was withdrawn"):
            restored.edition(generated, "main", "runtime")
