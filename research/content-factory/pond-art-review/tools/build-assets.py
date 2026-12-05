"""Build review plates and RGBA atlases from the exact ImageGen PNGs."""
import argparse
import hashlib
import json
import tempfile
from itertools import combinations
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance, features

ROOT = Path(__file__).resolve().parents[1]
SIZE = (960, 540)
POSES = ("frog-rest", "frog-crouch", "frog-jump", "frog-land")
NAMES = (*POSES, "lily", "reeds", "dragonfly", "fish", "plant", "leaf")
# Manually checked gutters. Upper and lower rows need separate splits because
# the source sheets follow the requested order more closely than a rigid grid.
GUTTERS = {
    "a": ((0, 390, 771, 1191, 1568, 1983), (0, 384, 794, 1186, 1594, 1983)),
    "b": ((0, 386, 738, 1188, 1580, 1983), (0, 366, 784, 1188, 1604, 1983)),
}
# x, y, width, height of packed rectangles. Keep at least 4 px of alpha
# between the painted silhouettes and each rectangle edge.
FRAMES = {
    **{name: (160 * (index % 3), 122 * (index // 3), 160, 122) for index, name in enumerate(POSES)},
    "lily": (160, 122, 160, 116),
    "reeds": (320, 122, 150, 184),
    "dragonfly": (0, 244, 116, 90),
    "fish": (116, 244, 150, 84),
    "plant": (266, 318, 140, 194),
    "leaf": (0, 346, 108, 106),
}
ANCHORS = {
    **dict.fromkeys(POSES, (80, 104)),
    "lily": (80, 58), "reeds": (75, 176), "dragonfly": (58, 42),
    "fish": (75, 42), "plant": (70, 186), "leaf": (54, 53),
}
# Display width and the source attachment point after alpha trimming.
FIT = dict(zip(NAMES, (
    (101, .50, .97), (105, .51, .96), (133, .50, .90), (109, .49, .96),
    (146, .50, .51), (122, .48, .98), (86, .50, .40), (128, .50, .50),
    (127, .52, .98), (65, .50, .50),
)))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def open_source(info, originals):
    src = originals / info["original_file"]
    if digest(src) != info["original_sha256"]:
        raise ValueError(f"Unexpected original: {src}")
    return Image.open(src)


def prepare_sprite(sheet, box, name):
    crop = sheet.crop(box)
    alpha = crop.getchannel("A")
    # Drop low-alpha speckle and restore the opacity of the painted interiors.
    # Keep intermediate coverage for antialiased edges and translucent wings.
    alpha = alpha.point(lambda value: round(max(0, min(1, (value - 34) / 209)) * 255))
    bounds = alpha.point(lambda value: 255 if value >= 80 else 0).getbbox()
    if not bounds:
        raise ValueError(f"Missing silhouette for {name}")
    left, top, right, bottom = bounds
    bounds = (max(0, left - 3), max(0, top - 3), min(crop.width, right + 3), min(crop.height, bottom + 3))
    crop.putalpha(alpha)
    crop = crop.crop(bounds)
    width, source_x, source_y = FIT[name]
    height = round(width * crop.height / crop.width)
    crop = crop.resize((width, height), Image.Resampling.LANCZOS)
    anchor_x, anchor_y = ANCHORS[name]
    x = round(anchor_x - width * source_x)
    y = round(anchor_y - height * source_y)
    _, _, frame_w, frame_h = FRAMES[name]
    if x < 4 or y < 4 or x + width > frame_w - 4 or y + height > frame_h - 4:
        raise ValueError(f"{name} crosses its atlas gutter: {(x, y, width, height)}")
    return crop, (x, y)


def night_grade(atlas, direction):
    rgb = ImageEnhance.Color(atlas.convert("RGB")).enhance(.83 if direction == "a" else .92)
    red, green, blue = rgb.split()
    return Image.merge("RGBA", (
        red.point(lambda v: round(.74 * v + 6)),
        green.point(lambda v: round(.83 * v + 8)),
        blue.point(lambda v: round(.88 * v + 21)),
        atlas.getchannel("A"),
    ))


def verify_atlas(day, night):
    with Image.open(day) as original, Image.open(night) as graded:
        alpha = original.getchannel("A")
        if ImageChops.difference(alpha, graded.getchannel("A")).getbbox():
            raise ValueError("The night grade changed the sprite coverage.")
        for name, (x, y, width, height) in FRAMES.items():
            mask = alpha.crop((x, y, x + width, y + height))
            bounds = mask.getbbox()
            if not bounds or min(bounds[0], bounds[1], width - bounds[2], height - bounds[3]) < 4:
                raise ValueError(f"Empty or clipped atlas sprite: {name}")
            ax, ay = ANCHORS[name]
            if not (0 < ax < width and 0 < ay < height):
                raise ValueError(f"Invalid attachment point: {name}")
        for first, second in combinations(FRAMES.values(), 2):
            ax, ay, aw, ah = first
            bx, by, bw, bh = second
            if max(ax, bx) < min(ax + aw, bx + bw) and max(ay, by) < min(ay + ah, by + bh):
                raise ValueError(f"Overlapping atlas regions: {first}, {second}")


def build(originals, dest, sources):
    for direction, gutters in GUTTERS.items():
        dest_dir = dest / direction
        dest_dir.mkdir(parents=True, exist_ok=True)
        for view in ("day", "night", "underwater"):
            with open_source(sources[f"{direction}-{view}"], originals) as source:
                source.convert("RGB").resize(SIZE, Image.Resampling.LANCZOS).save(
                    dest_dir / f"{view}.webp", quality=90, method=6
                )
        with open_source(sources[f"{direction}-atlas"], originals) as sheet:
            if sheet.mode != "RGBA" or sheet.size != (1983, 793):
                raise ValueError(f"Unexpected source sheet: {direction}")
            atlas = Image.new("RGBA", (512, 512))
            for index, name in enumerate(NAMES):
                row, cell = divmod(index, 5)
                top, bottom = ((0, 366), (380, 793))[row]
                sprite, (dx, dy) = prepare_sprite(
                    sheet, (gutters[row][cell], top, gutters[row][cell + 1], bottom), name
                )
                x, y, _, _ = FRAMES[name]
                atlas.paste(sprite, (x + dx, y + dy))
        atlas.save(dest_dir / "sprites.webp", lossless=True, method=6)
        night_grade(atlas, direction).save(dest_dir / "sprites-night.webp", lossless=True, method=6)
        verify_atlas(dest_dir / "sprites.webp", dest_dir / "sprites-night.webp")

    frames = {name: {"rect": FRAMES[name], "anchor": ANCHORS[name]} for name in NAMES}
    files = {}
    for path in sorted(dest.glob("*/*.webp")):
        with Image.open(path) as image:
            files[str(path.relative_to(dest))] = {
                "sha256": digest(path), "bytes": path.stat().st_size,
                "pixels": image.size, "mode": image.mode,
            }
    manifest = {
        "version": 1, "review": "pending owner art/rights approval; adult review only",
        "encoding": {"pillow": Image.__version__, "libwebp": features.version("webp")},
        "files": files, "frames": frames,
    }
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path, help="directory containing the original ImageGen PNGs")
    parser.add_argument("--check", action="store_true", help="re-export in scratch and compare all files")
    args = parser.parse_args()
    sources = {item["id"]: item for item in json.loads((ROOT / "imagegen-sources.json").read_text())["outputs"]}
    dest = ROOT / "assets"
    if not args.check:
        build(args.originals, dest, sources)
        return
    with tempfile.TemporaryDirectory() as scratch:
        rebuilt = Path(scratch)
        build(args.originals, rebuilt, sources)
        for path in sorted(item for item in rebuilt.rglob("*") if item.is_file()):
            relative = path.relative_to(rebuilt)
            if path.read_bytes() != (dest / relative).read_bytes():
                raise SystemExit(f"Asset mismatch: {relative}")
    print("All ten textures and the manifest match byte-for-byte.")


if __name__ == "__main__":
    main()
