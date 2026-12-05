import base64
import io
import json
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request as HttpRequest, urlopen

from asset_studio.__main__ import call, wait_for
from asset_studio.api import Server
from asset_studio.backends import Adapter, discover, foley
from asset_studio.demo import reference_image
from asset_studio.media import Cancelled, derivative
from asset_studio.storage import LocalStorage, canonical, digest
from asset_studio.worker import Studio, StudioError

RIGHTS = {"license": "local synthetic test", "source": "original test data"}


class StudioTest(unittest.TestCase):
    def setUp(self):
        work = self.enterContext(tempfile.TemporaryDirectory())
        self.store = LocalStorage(Path(work) / "data")
        self.studio = Studio(self.store)
        self.addCleanup(self.studio.close)

    def wait(self, job):
        flag = threading.Event()
        for _ in range(500):
            current = self.store.get("jobs", job["job_id"])
            if current["status"] in {"succeeded", "failed", "cancelled"}:
                return current
            flag.wait(.02)
        self.fail("Job did not finish")

    def sound(self, backend="procedural-foley", **changes):
        return {"asset_id": "demo", "backend_id": backend, "operation": "sound",
                "prompt": "A chime", "rights": RIGHTS, **changes}

    def test_targeted_revision_manual_replacement_and_package(self):
        original_job = self.studio.submit(self.sound(outputs={"near": {"seed": 3}, "far": {"pitch": 230}}))
        result = self.wait(original_job)
        self.assertEqual(result["status"], "succeeded", result)
        parent_id = result["output_revision_ids"][0]
        parent = self.store.get("revisions", parent_id)
        old = canonical(parent)
        updated = self.wait(self.studio.submit(self.sound(parent_revision_id=parent_id, target_slot="near",
                                                         parameters={"pitch": 300})))
        self.assertEqual(updated["status"], "succeeded", updated)
        child_id = updated["revision_id"]
        child = self.store.get("revisions", child_id)
        self.assertEqual(child["parent_revision_id"], parent_id)
        self.assertEqual(child["slots"]["far"], parent["slots"]["far"])
        self.assertNotEqual(child["slots"]["near"]["master"]["sha256"], parent["slots"]["near"]["master"]["sha256"])
        self.assertEqual(canonical(self.store.get("revisions", parent_id)), old)
        with self.assertRaisesRegex(StudioError, "approval"):
            self.studio.export([child_id])
        review = {"decision": "approved", "reviewer": "technical test", "note": "temporary fixture"}
        for rid in (child_id, parent_id):
            self.studio.review(rid, review)
        exported = self.studio.export([child_id, parent_id])
        self.assertEqual(exported, self.studio.export([parent_id, child_id]))
        archive = self.store.read_blob(exported["sha256"])
        with zipfile.ZipFile(io.BytesIO(archive)) as zf:
            manifest = json.loads(zf.read("manifest.json"))
            self.assertEqual(len(manifest["entries"]), 4)
            for entry in manifest["entries"]:
                self.assertEqual(digest(zf.read(entry["path"])), entry["sha256"])
            self.assertEqual(len(zf.namelist()), 4)  # One unchanged derivative deduplicated.
        self.studio.review(child_id, {**review, "decision": "withdrawn"})
        with self.assertRaisesRegex(StudioError, "approval"):
            self.studio.export([child_id])
        imported = self.studio.import_media(reference_image(), "image/png", RIGHTS)
        manual = self.wait(self.studio.submit({
            "backend_id": "manual", "operation": "replace", "prompt": "Manual approved drawing",
            "parent_revision_id": child_id, "target_slot": "near", "rights": RIGHTS,
            "references": [{"role": "asset", "reference_id": imported["reference_id"]}],
        }))
        self.assertEqual(manual["status"], "succeeded", manual)
        final = self.store.get("revisions", manual["revision_id"])
        self.assertEqual(final["slots"]["near"]["master"]["sha256"], imported["sha256"])
        self.assertEqual(final["slots"]["far"], child["slots"]["far"])

    def test_bad_operation_and_full_reference_matrix(self):
        self.assertIn("flite-pacing", discover())
        with self.assertRaisesRegex(StudioError, "operation"):
            self.studio.submit(self.sound(operation="video"))
        with self.assertRaisesRegex(StudioError, "Reference role"):
            self.studio.submit(self.sound(references=[{"role": "audio", "reference_id": "fake"}]))
        with self.assertRaisesRegex(StudioError, "Missing"):
            self.studio.submit(self.sound(backend_id="pose-animation", operation="animation"))
        ref = self.studio.import_media(reference_image(), "image/png", RIGHTS)
        with self.assertRaisesRegex(StudioError, "Reference media"):
            self.studio.submit(self.sound(backend_id="flite-pacing", operation="speech",
                                          references=[{"role": "voice", "reference_id": ref["reference_id"]}]))

    def test_voice_access_grant_and_http_exposure(self):
        result = self.wait(self.studio.submit(self.sound()))
        revision = self.store.get("revisions", result["revision_id"])
        wav = self.store.read_blob(revision["slots"]["main"]["master"]["sha256"])
        ref = self.studio.import_media(wav, "audio/wav", RIGHTS, "restricted-voice")
        settings = {"reference_id": ref["reference_id"], "transcript": "Test speech",
                    "basis": "written-speaker-permission"}
        with self.assertRaisesRegex(StudioError, "authorized"):
            self.studio.create_profile({"kind": "voice", "name": "demo", "settings": settings})
        profile = self.studio.create_profile({"type": "voice", "name": "demo", "settings": {
            **settings, "authorization_id": "test-grant", "allow_synthesis": True,
        }})
        self.assertNotIn("settings", profile)
        with self.assertRaisesRegex(StudioError, "Voice material"):
            self.studio.submit({"backend_id": "manual", "operation": "replace", "prompt": "Test",
                                "references": [{"role": "asset", "reference_id": ref["reference_id"]}]})
        origin = self.http()
        with self.assertRaises(HTTPError) as hidden:
            call(origin, "media/" + ref["sha256"], binary=True)
        self.assertEqual(hidden.exception.code, 404)
        with self.assertRaises(HTTPError) as scoped_hidden:
            call(origin, "revisions/" + result["revision_id"] + "/media/main/master", binary=True)
        self.assertEqual(scoped_hidden.exception.code, 404)

    def test_queued_and_running_cancel_and_failure(self):
        started = threading.Event()

        def blocker(_operation, request):
            request.progress(.3, "holding")
            started.set()
            request.cancel.wait(3)
            raise Cancelled

        self.studio.adapters["hold"] = Adapter("hold", "1", {"sound": {}}, blocker)
        running = self.studio.submit(self.sound("hold"))
        self.assertTrue(started.wait(2))
        queued = self.studio.submit(self.sound())
        self.assertEqual(self.studio.cancel(queued["job_id"])["status"], "cancelled")
        self.assertEqual(self.studio.cancel(running["job_id"])["phase"], "cancelling")
        self.assertEqual(self.wait(running)["status"], "cancelled")
        failed = self.wait(self.studio.submit(self.sound(parameters={"pitch": -1})))
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["error"]["code"], "generation_failed")
        self.assertEqual(failed["output_revision_ids"], [])
        self.assertEqual(self.store.list("revisions"), [])

    def test_reproducible_audio_derivative(self):
        from types import SimpleNamespace
        request = SimpleNamespace(params={"seed": 23}, cancel=threading.Event())
        a, media, _ = foley("sound", request)
        b, _, _ = foley("sound", request)
        self.assertEqual(a, b)
        self.assertEqual(derivative(a, media, request.cancel), derivative(b, media, request.cancel))

    def http(self):
        server = Server(0, self.studio)
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}"

    def test_windows_bridge_contract_and_origin_check(self):
        origin = self.http()
        available = call(origin, "capabilities")
        self.assertEqual(available["schema"], "alw.asset-studio.api.v1")
        for backend in available["backends"]:
            self.assertIn("id", backend)
            for operation in backend["operations"]:
                self.assertIn("reference_roles", operation)
                for role in operation["reference_roles"].values():
                    self.assertIn(role["access_class"], {"public", "restricted-voice"})
        profile = call(origin, "profiles", {"type": "style", "name": "base", "description": "Warm palette"})
        sequel = call(origin, "profiles", {"type": "style", "name": "base",
                                           "previous_version_id": profile["profile_version_id"]})
        self.assertEqual(sequel["version"], 2)
        reference = call(origin, "imports", {"filename": "lantern.png", "media_type": "image/png",
                                            "data_base64": base64.b64encode(reference_image()).decode(),
                                            "access_class": "public", **RIGHTS})
        self.assertEqual(reference["access_class"], "public")
        submitted = call(origin, "jobs", {"backend_id": "pillow-art", "operation": "image-edit",
                                         "prompt": "Tint the lantern blue", "parameters": {"color": "#2f8bba"},
                                         "profile_version_ids": [sequel["profile_version_id"]],
                                         "references": [{"reference_id": reference["reference_id"], "role": "image"}]})
        status = wait_for(origin, submitted["job_id"], 10)
        self.assertEqual(status["status"], "succeeded", status)
        revision = call(origin, "revisions/" + status["output_revision_ids"][0])
        file = revision["files"][0]
        blob = call(origin, "media/" + file["sha256"], binary=True)
        self.assertEqual((len(blob), digest(blob)), (file["byte_length"], file["sha256"]))
        request = HttpRequest(origin + "/v1/capabilities", headers={"Origin": "https://unrelated.example"})
        with self.assertRaises(HTTPError) as denied:
            urlopen(request)
        self.assertEqual(denied.exception.code, 403)

    def test_reject_mislabeled_reference_and_path_traversal(self):
        with self.assertRaises(ValueError):
            self.studio.import_media(reference_image(), "image/jpeg", RIGHTS)
        with self.assertRaises(ValueError):
            self.store.get("jobs", "../../outside")


if __name__ == "__main__":
    unittest.main()
