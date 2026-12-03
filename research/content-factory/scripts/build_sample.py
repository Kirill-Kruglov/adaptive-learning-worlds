"""Build or verify the local, deterministic Pond research sample."""

import argparse
import hashlib
import json
import math
import platform
import random
import struct
import tempfile
import wave
from pathlib import Path

from PIL import Image, __version__ as pillow_version, features

from pond_art import ACTOR, ANCHORS, POSES, SEED, composite, shore, sprites, underwater


ATLAS = 512
GUTTER = 2


def build_atlas(sources):
    sheet = Image.new("RGBA", (ATLAS, ATLAS))
    frames = {}
    occupied = []
    for index, (name, source) in enumerate(sources.items()):
        left, top, right, bottom = source.getbbox(alpha_only=True)
        tile = source.crop((left, top, right, bottom))
        w, h = tile.size
        x, y = 8 + 164 * (index % 3), 8 + 164 * (index // 3)
        rect = (x - GUTTER, y - GUTTER, x + w + GUTTER, y + h + GUTTER)
        assert rect[0] >= 0 and rect[1] >= 0 and rect[2] <= ATLAS and rect[3] <= ATLAS
        assert all(rect[2] <= a or c <= rect[0] or rect[3] <= b or d <= rect[1] for a, b, c, d in occupied)
        occupied.append(rect)
        sheet.paste(tile, (x, y))
        # Duplicate edges into a two-pixel gutter and extend both corners.
        for sx, dx in ((0, x - GUTTER), (w - 1, x + w)):
            edge = tile.crop((sx, 0, sx + 1, h)).resize((GUTTER, h), Image.Resampling.NEAREST)
            sheet.paste(edge, (dx, y))
        for sy, dy in ((0, y - GUTTER), (h - 1, y + h)):
            edge = sheet.crop((x - GUTTER, y + sy, x + w + GUTTER, y + sy + 1))
            sheet.paste(edge.resize((edge.width, GUTTER), Image.Resampling.NEAREST), (x - GUTTER, dy))
        ax, ay = ANCHORS[name]
        frames[name] = {
            "frame": {"x": x, "y": y, "w": w, "h": h},
            "rotated": False, "trimmed": True,
            "spriteSourceSize": {"x": left, "y": top, "w": w, "h": h},
            "sourceSize": {"w": ACTOR[0], "h": ACTOR[1]},
            "anchor": {"x": ax, "y": ay},
        }
    for name, meta in frames.items():
        x, y, w, h = (meta["frame"][key] for key in ("x", "y", "w", "h"))
        left, top = (meta["spriteSourceSize"][key] for key in ("x", "y"))
        sprite = sheet.crop((x, y, x + w, y + h))
        assert sprite.tobytes() == sources[name].crop((left, top, left + w, top + h)).tobytes()
        assert sprite.getchannel("A").getextrema() == (0, 255)
        assert sheet.crop((x - 1, y, x, y + h)).tobytes() == sheet.crop((x, y, x + 1, y + h)).tobytes()
        assert sheet.crop((x, y + h, x + w, y + h + 1)).tobytes() == sheet.crop((x, y + h - 1, x + w, y + h)).tobytes()
    assert all(frames[f"frog_{pose}"]["anchor"] == frames["frog_rest"]["anchor"] for pose in POSES)
    return sheet, {
        "frames": frames,
        "animations": {"frog_hop": ["frog_rest", "frog_crouch", "frog_air", "frog_rest"]},
        "meta": {"image": "pond-atlas.png", "format": "RGBA8888", "size": {"w": ATLAS, "h": ATLAS}, "scale": "1"},
    }


def contact_sheet(plates, sources):
    sheet = Image.new("RGB", (1040, 352), "#f0e4c9")
    for index, variant in enumerate(plates):
        image = composite(plates[variant], sources, variant).resize((328, 185), Image.Resampling.LANCZOS)
        sheet.paste(image, (16 + index * 340, 16))
    for index, pose in enumerate(POSES):
        picture = sources[f"frog_{pose}"]
        sheet.paste(picture, (304 + index * 144, 207), picture.getchannel("A"))
    return sheet


def make_water_cue(path):
    sample_rate, duration = 48_000, .48
    rng = random.Random(SEED + 73)
    pcm = bytearray()
    wet, peak = 0, 0
    for n in range(round(sample_rate * duration)):
        t = n / sample_rate
        wet = wet * .91 + rng.uniform(-1, 1) * .09
        attack = min(t / .014, 1)
        tail = min((duration - t) / .025, 1)
        drops = 0
        for offset, pitch in ((0, 265), (.074, 340), (.103, 416)):
            elapsed = t - offset
            if elapsed >= 0:
                drops += math.sin(math.tau * (pitch * elapsed + 160 * elapsed**2)) * math.exp(-41 * elapsed) * .038
        sample = round(32767 * (drops + wet * math.exp(-8 * t) * .045) * attack * tail)
        peak = max(peak, abs(sample))
        pcm.extend(struct.pack("<h", sample))
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        stream.writeframes(pcm)
    assert 0 < peak < 32767 and pcm[:2] == pcm[-2:] == b"\0\0"
    return {"channels": 1, "sample_rate_hz": sample_rate, "seconds": duration,
            "sample_peak_dbfs": round(20 * math.log10(peak / 32767), 2)}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    files = []

    def save(image, filename, purpose, **settings):
        image.save(out / filename, **settings)
        files.append({"file": filename, "purpose": purpose, "dimensions_px": list(image.size)})

    plates = {"day": shore("day"), "night": shore("night"), "underwater": underwater()}
    sources = sprites()
    for variant, plate in plates.items():
        save(plate, f"plate-{variant}.png", "Opaque scene plate")
    sheet, data = build_atlas(sources)
    save(sheet, "pond-atlas.png", "Transparent unrotated sprite frames and 2 px extruded gutters")
    write_json(out / "pond-atlas.json", data)
    files.append({"file": "pond-atlas.json", "purpose": "Draft Pixi spritesheet metadata"})
    save(contact_sheet(plates, sources), "contact-sheet.webp", "Review composition sheet", lossless=True)

    frames = [composite(plates["day"], sources, "day", math.tau * index / 24)
              .resize((480, 270), Image.Resampling.LANCZOS) for index in range(24)]
    save(frames[0], "motion-study.webp", "Review-only assembled animation", save_all=True,
         append_images=frames[1:], duration=83, loop=0, quality=80, method=4)
    with Image.open(out / "motion-study.webp") as animation:
        assert animation.n_frames == len(frames)
    files[-1].update({"frames": 24, "frame_duration_ms": 83, "repeat": "loop"})
    audio = make_water_cue(out / "water-cue.wav")
    files.append({"file": "water-cue.wav", "purpose": "Stylized tap cue, synthesized", **audio})
    for record in files:
        payload = (out / record["file"]).read_bytes()
        record.update({"sha256": digest(payload), "bytes": len(payload)})
    scripts = (Path(__file__), Path(__file__).with_name("pond_art.py"))
    write_json(out / "sample-manifest.json", {
        "scope": "Preliminary owner-review research. Import and release approval pending.",
        "asset_version": "0.1.0-study",
        "authoring": "Original AI-assisted Python drawing and sound synthesis",
        "external_inputs": [],
        "model": None, "prompt": None, "seed": SEED,
        "rights": "Project licensing pending owner decision",
        "script_source_sha256_utf8_lf": {
            script.name: digest(script.read_text(encoding="utf-8").encode("utf-8")) for script in scripts
        },
        "tool_versions": {
            "python": platform.python_version(), "pillow": pillow_version,
            "webp": features.version("webp"), "zlib": features.version("zlib"),
        },
        "files": files,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="output directory for sample files")
    mode.add_argument("--check", type=Path, help="regenerate and compare an existing sample directory")
    args = parser.parse_args()
    if args.out:
        build(args.out)
        return
    with tempfile.TemporaryDirectory(prefix="pond-art-check-") as temp:
        regenerated = Path(temp)
        build(regenerated)
        expected = {p.name for p in regenerated.iterdir()}
        actual = {p.name for p in args.check.iterdir() if p.is_file()}
        changed = {name for name in expected & actual
                   if (args.check / name).read_bytes() != (regenerated / name).read_bytes()}
        if expected != actual or changed:
            parser.exit(1, f"Sample mismatch: missing={sorted(expected - actual)}, "
                           f"unexpected={sorted(actual - expected)}, changed={sorted(changed)}\n")
        print(f"Verified {len(expected)} byte-identical sample files, including the provenance manifest.")


if __name__ == "__main__":
    main()
