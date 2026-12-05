"""Run an independent CLI/API reference-to-portable acceptance on local services."""

import argparse
import base64
import json
from pathlib import Path
from urllib.error import HTTPError

from .__main__ import call, wait_for
from .demo import reference_image
from .portable import read_package
from .storage import canonical, digest


def run(url, destination, receiver=None):
    destination.mkdir(mode=0o700, parents=True)

    def api(path, body=None, binary=False):
        return call(url, "authoring/" + path, body, binary)

    project = api("projects", {"name": "CLI acceptance"})["project_id"]
    path = "projects/" + project
    source = api(path + "/references", {
        "data_base64": base64.b64encode(reference_image()).decode(), "media_type": "image/png",
        "filename": "lantern-reference.png", "license": "Original repository fixture, local review",
    })
    brief = {"title": "Portable lantern", "prompt": "Glaze the original lantern in teal",
             "references": [source["reference_id"]], "option": "pillow-art/image-edit"}
    api(path + "/draft", brief)
    job = {"title": brief["title"], "prompt": brief["prompt"], "backend_id": "pillow-art",
           "operation": "image-edit", "parameters": {"color": "#509898"},
           "references": [{"reference_id": source["reference_id"], "role": "image"}],
           "outputs": {"primary": {}, "preserved": {"color": "#315e49"}}}

    def produce(request):
        candidate = api(path + "/jobs", request)
        completed = wait_for(url, candidate["job_id"], 90)
        if completed["status"] != "succeeded":
            raise RuntimeError(json.dumps(completed))
        return call(url, "revisions/" + completed["revision_id"])

    before = produce({**job, "idempotency_key": "acceptance-candidate"})
    correction = {field: val for field, val in job.items() if field != "outputs"}
    after = produce({**correction, "prompt": "Change the main glaze to terracotta", "target_slot": "primary",
                     "parameters": {"color": "#855447"}, "parent_revision_id": before["revision_id"]})
    assert before["asset_id"] == after["asset_id"]
    assert before["slots"]["primary"]["master"]["sha256"] != after["slots"]["primary"]["master"]["sha256"]
    assert before["slots"]["preserved"] == after["slots"]["preserved"]
    assert call(url, "revisions/" + before["revision_id"]) == before
    revision = path + "/revisions/" + after["revision_id"]
    selection = {"kind": "runtime", "revision_ids": [after["revision_id"]]}

    def expects_gate(code):
        try:
            api(path + "/exports", selection)
        except HTTPError as error:
            assert json.loads(error.read())["error"]["code"] == code
        else:
            raise AssertionError("Runtime export unexpectedly bypassed " + code)

    expects_gate("approval_required")
    api(revision + "/review", {"decision": "approved", "notes": "Inspected local acceptance fixture",
                               "reviewer": "Local technical acceptance"})
    expects_gate("license_required")
    api(revision + "/license", {"reviewer": "Local technical acceptance", "confirm_components": True,
                                "evidence": "Original repository reference fixture and local Pillow color transform."})
    packages = {}
    for kind in ("runtime", "asset", "project"):
        descriptor = api(path + "/exports", {**selection, "kind": kind})
        archive = api(path + "/exports/" + descriptor["export_id"], binary=True)
        manifest, _ = read_package(archive)
        assert digest(archive) == descriptor["sha256"] and manifest["kind"] == kind
        (destination / (kind + ".zip")).write_bytes(archive)
        packages[kind] = descriptor["sha256"]

    archive = (destination / "project.zip").read_bytes()
    imported = call(receiver or url, "authoring/packages/import",
                    {"data_base64": base64.b64encode(archive).decode(), "expected_sha256": digest(archive)})
    recovered = call(receiver or url, "revisions/" + after["revision_id"])
    assert recovered == after and project in imported["project_ids"]
    profiles = {"project_id": project, "asset_id": before["asset_id"], "import": imported, "packages": packages,
                "revisions": [{"id": rev["revision_id"], "wall_seconds": rev["metrics"]["wall_seconds"]}
                              for rev in (before, after)]}
    (destination / "report.json").write_bytes(canonical(profiles))
    return profiles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8251")
    parser.add_argument("--receiver", help="An independently launched registry for validated transfer")
    args = parser.parse_args()
    print(json.dumps(run(args.url, args.destination, args.receiver), indent=2))


if __name__ == "__main__":
    main()
