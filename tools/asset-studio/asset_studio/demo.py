"""Create five real local production examples and paired revision evidence."""

import argparse
import base64
import hashlib
import json
import tempfile
import threading
import time
from pathlib import Path

from .__main__ import call, wait_for
from .backends import flite_clip, png
from .media import MEDIA
from .storage import canonical

ORIGINAL = {"license": "original demo material, owner publication review pending",
            "source": "Issue #25, generated from original procedural inputs"}
FLITE = {"license": "Flite CMU permissive software/voice terms; synthetic reference",
         "source": "https://github.com/festvox/flite/blob/master/COPYING"}
REF_TEXT = "This is an original synthetic timing reference. Listen for the gentle chime, then move the little robot."


def reference_image():
    from PIL import Image, ImageDraw
    picture = Image.new("RGBA", (512, 512))
    draw = ImageDraw.Draw(picture)
    draw.rounded_rectangle((160, 82, 352, 393), 45, "#163846", width=16)
    draw.rounded_rectangle((196, 163, 316, 332), 24, "#76b8ae", outline="#1d5362", width=10)
    draw.rectangle((208, 291, 304, 376), fill="#3e9395")
    draw.rounded_rectangle((145, 356, 368, 412), 16, "#274f58")
    draw.rounded_rectangle((213, 67, 300, 116), 19, "#efae58", outline="#573b42", width=7)
    draw.arc((182, 43, 331, 191), start=180, end=360, fill="#573b42", width=15)
    draw.ellipse((231, 207, 281, 257), fill="#f8db89")
    return png(picture)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8250")
    parser.add_argument("--image", choices=["pillow-art", "comfy-qwen-edit"], default="pillow-art")
    parser.add_argument("--voice", choices=["flite-pacing", "qwen-tts"], default="flite-pacing")
    args = parser.parse_args()
    args.destination.mkdir(mode=0o700, parents=True)
    cases = []

    def api(path, body=None, binary=False):
        return call(args.url, path, body, binary)

    def upload(data, media, role, rights=ORIGINAL, access="public"):
        result = api("imports", {"data_base64": base64.b64encode(data).decode(), "media_type": media,
                                 "access_class": access, **rights})
        return {"reference_id": result["reference_id"], "role": role}

    def profile(kind, name, settings):
        return api("profiles", {"type": kind, "name": name, "settings": settings})["profile_version_id"]

    def create(asset, backend, operation, prompt, outputs, *, references=(), profiles=(), parent=None, rights=ORIGINAL):
        job = api("jobs", {"asset_id": asset, "backend_id": backend, "operation": operation,
                           "prompt": prompt, "outputs": outputs, "parent_revision_id": parent,
                           "references": list(references), "profile_version_ids": list(profiles), "rights": rights})
        print(asset, job["job_id"], flush=True)
        completed = wait_for(args.url, job["job_id"], 1200)
        if completed["status"] != "succeeded":
            raise RuntimeError(json.dumps(completed["error"]))
        return api("revisions/" + completed["output_revision_ids"][0])

    def master(revision, slot, edition="master"):
        return api(f"revisions/{revision['revision_id']}/media/{slot}/{edition}", binary=True)

    def evidence(name, original, corrected, change):
        assert corrected["parent_revision_id"] == original["revision_id"]
        for slot in corrected["changed_slots"]:
            assert original["slots"][slot]["master"]["sha256"] != corrected["slots"][slot]["master"]["sha256"]
        for slot in original["slots"].keys() - set(corrected["changed_slots"]):
            assert original["slots"][slot] == corrected["slots"][slot]
        target = args.destination / name
        target.mkdir(mode=0o700)
        for label, revision in (("original", original), ("corrected", corrected)):
            for slot, content in revision["slots"].items():
                for edition, record in ((key, content[key]) for key in ("master", "runtime")):
                    encoded = master(revision, slot, edition)
                    assert hashlib.sha256(encoded).hexdigest() == record["sha256"]
                    extension = MEDIA[record["media_type"]][0]
                    (target / f"{label}-{slot}-{edition}.{extension}").write_bytes(encoded)
            (target / (label + ".json")).write_bytes(canonical(revision))
        cases.append({"example": name, "correction": change, "original": original["revision_id"],
                      "corrected": corrected["revision_id"], "changed_slots": corrected["changed_slots"],
                      "original_wall_seconds": original["metrics"]["wall_seconds"],
                      "corrected_wall_seconds": corrected["metrics"]["wall_seconds"]})
        (args.destination / "report.json").write_bytes(canonical({"examples": cases}))

    run_prefix = "demo-" + str(time.time_ns())
    style = profile("style", run_prefix, {"color": "#59a5a0", "rim_color": "#f2bc76",
                                          "prompt": "Original simple game prop, clean silhouette, no lettering."})
    owned = reference_image()
    (args.destination / "lantern-reference.png").write_bytes(owned)
    reference = upload(owned, "image/png", "image")
    prompt = "Render this reference as a ceramic lantern. Keep the rectangular body, centered circular lamp and top handle. Teal glaze, neutral light background."
    revise = "Change only the glaze from teal to terracotta. Keep the lantern body, top handle, lamp, lighting, camera and framing."
    lantern = run_prefix + "-lantern"
    image_options = {"seed": 29, "size": 512} if args.image == "comfy-qwen-edit" else {}
    first = create(lantern, args.image, "image-edit", prompt, {"lantern": image_options},
                   references=[reference], profiles=[style])
    prior = upload(master(first, "lantern"), "image/png", "image")
    revised_options = image_options if args.image == "comfy-qwen-edit" else {"color": "#b86b51"}
    second = create(lantern, args.image, "image-edit", revise, {"lantern": revised_options},
                    references=[prior], profiles=[style], parent=first["revision_id"])
    evidence("01-object", first, second, "Teal to terracotta glaze from the first render as edit target")

    character = profile("character", run_prefix, {"shell": "#65a397", "badge": "#f2bc76"})
    actor = run_prefix + "-actor"
    poses = create(actor, "pillow-art", "character", "Round Bot with a triangle badge and twin eye lights.",
                   {pose: {"pose": pose} for pose in ("rest", "reach", "jump")}, profiles=[style, character])
    corrected = create(actor, "pillow-art", "character", "Raise only the reaching arm for a clearer silhouette.",
                       {"reach": {"pose": "reach", "hand_offset": -21}}, profiles=[style, character],
                       parent=poses["revision_id"])
    evidence("02-character", poses, corrected, "Raised the reach arm; rest and jump are byte-identical")

    keyframes = [upload(master(corrected, pose), "image/png", "pose") for pose in ("rest", "jump", "reach", "rest")]
    clip = run_prefix + "-motion"
    move = create(clip, "pose-animation", "animation", "Round Bot hops and lands.", {"hop": {"lift": 44}},
                  references=keyframes, profiles=[character])
    slower = create(clip, "pose-animation", "animation", "Retain the poses, reduce jump height and slow the landing.",
                    {"hop": {"lift": 20, "seconds": 2.0}}, references=keyframes,
                    profiles=[character], parent=move["revision_id"])
    evidence("03-animation", move, slower, "Same ordered image keyframes, 2 s and lower lift")

    chime = run_prefix + "-chime"
    sound = create(chime, "procedural-foley", "sound", "Make a short workshop confirmation chime.",
                   {"cue": {"pitch": 560, "seconds": .65, "seed": 17}})
    softer = create(chime, "procedural-foley", "sound", "Lower the pitch and shorten the tail.",
                    {"cue": {"pitch": 390, "seconds": .42, "seed": 17}}, parent=sound["revision_id"])
    evidence("04-sound", sound, softer, "Lower pitch and shorter decay with the seed fixed")

    with tempfile.TemporaryDirectory(prefix="studio-synthetic-voice-") as temporary:
        speech_reference = flite_clip(REF_TEXT, Path(temporary), threading.Event()).read_bytes()
    voice_ref = upload(speech_reference, "audio/wav", "voice", FLITE, access="restricted-voice")
    voice = profile("voice", run_prefix, {
        "reference_id": voice_ref["reference_id"], "basis": "licensed-synthetic-reference",
        "allow_synthesis": True, "transcript": REF_TEXT, "stock_voice": "kal16",
        "language": "English", "authorization_id": "flite-kal16-stock-synthetic-review",
    })
    line = run_prefix + "-speech"
    voice_rights = {"license": "local review only; synthetic stock reference; distribution pending",
                    "source": FLITE["source"]}
    speech_options = {"seed": 19} if args.voice == "qwen-tts" else {}
    spoken = create(line, args.voice, "speech", "Place the lantern here and listen for the chime.",
                    {"phrase": speech_options}, references=[voice_ref], profiles=[voice], rights=voice_rights)
    revised_speech = speech_options if args.voice == "qwen-tts" else {"pace": .89}
    take = create(line, args.voice, "speech", "Set down the lantern. Listen for the chime.",
                  {"phrase": revised_speech}, references=[voice_ref], profiles=[voice],
                  parent=spoken["revision_id"], rights=voice_rights)
    evidence("05-speech", spoken, take, "Shorter instruction and a deliberate pause; same pinned reference")

    revisions = [example["corrected"] for example in cases]
    for rid in revisions:
        api("revisions/" + rid + "/review", {"decision": "approved", "reviewer": "local-demo-operator",
                                             "note": "Technical packaging check only for this local demo"})
    a = api("exports", {"revision_ids": revisions})
    b = api("exports", {"revision_ids": list(reversed(revisions))})
    assert a["sha256"] == b["sha256"]
    archive = api("exports/" + a["export_id"] + "/download", binary=True)
    assert hashlib.sha256(archive).hexdigest() == a["sha256"]
    (args.destination / "runtime-review.zip").write_bytes(archive)
    (args.destination / "report.json").write_bytes(canonical({"examples": cases, "package_sha256": a["sha256"],
                                                               "publication": "owner review pending"}))


if __name__ == "__main__":
    main()
