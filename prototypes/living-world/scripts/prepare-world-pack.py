"""Prepare private Issue #22 review assets with Pillow. Inputs and output stay local."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps, __version__ as pillow_version, features


ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--map", type=Path, required=True)
ap.add_argument("--sprites", type=Path, required=True)
ap.add_argument("--prior-pack", type=Path, help="Optional PR #19/21 asset directory")
ap.add_argument("--out", type=Path, required=True)
args = ap.parse_args()

REVIEW = "Pending owner art and publication-rights review. Adult owner bundle only."
LICENSE = "No repository or redistribution license approved."
files, layers, sprites = {}, [], {}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def output(name, image, source, *, lossless=True):
    filename = f"{name}.webp"
    path = args.out / filename
    image.save(path, lossless=lossless, quality=87, method=6)
    files[filename] = {
        "width": image.width, "height": image.height, "bytes": path.stat().st_size,
        "sha256": digest(path), "source": source, "review": REVIEW, "license": LICENSE,
    }
    return filename


def put_sprite(kind, pose, image, pivot, source):
    sprites.setdefault(kind, {})[pose] = {
        "file": output(f"{kind}-{pose}", image, source), "pivot": list(pivot),
    }


args.out.mkdir(parents=True, exist_ok=True)
map_source = {"method": "Built-in ImageGen, map plate", "sha256": digest(args.map)}
sheet_source = {"method": "Built-in ImageGen, transparent prop sheet", "sha256": digest(args.sprites)}
world = Image.open(args.map).convert("RGB")
sheet = Image.open(args.sprites).convert("RGBA")
if world.size != (1586, 992) or sheet.size != (1774, 887):
    ap.error("The authored map and sheet crops require the original 1586×992 and 1774×887 images.")

land = output("ground", world, map_source, lossless=False)
layers.append({"id": "ground", "file": land, "rect": [0, 0, 2400, 1460]})

# Isolate the lake interior at its original register. Rocks, dock and shore remain in ground.
water_edge = [
    (107, 482), (155, 431), (202, 371), (237, 318), (277, 277),
    (349, 270), (405, 298), (457, 293), (527, 331), (565, 372),
    (548, 428), (565, 459), (624, 498), (665, 532), (660, 561),
    (580, 535), (546, 580), (548, 644), (640, 658), (617, 697),
    (576, 712), (472, 753), (372, 748), (332, 686), (242, 701),
    (179, 660), (155, 611), (107, 571), (82, 544),
]
mask = Image.new("L", world.size)
ImageDraw.Draw(mask).polygon(water_edge, fill=255)
left, top, right, bottom = mask.getbbox()
water = world.copy()
water.putalpha(mask)
water = water.crop((left, top, right, bottom))
water_file = output("water", water, map_source, lossless=False)
layers.append({
    "id": "water", "file": water_file,
    "rect": [left * 2400 / world.width, top * 1460 / world.height,
             water.width * 2400 / world.width, water.height * 1460 / world.height],
})

# Fixed source crops include the full silhouette. Trim nearly invisible stray pixels.
crops = {
    "shrub": (8, 28, 454, 410), "basket": (488, 32, 850, 427),
    "chime": (949, 4, 1276, 428), "bird": (1377, 73, 1760, 404),
    "magnifier": (36, 462, 428, 865), "lantern": (480, 443, 849, 869),
    "reeds": (912, 439, 1283, 866),
}


def prop(rect):
    image = sheet.crop(rect)
    alpha = image.getchannel("A").point(lambda value: 0 if value < 28 else value)
    image.putalpha(alpha)
    return image.crop(alpha.getbbox())


for kind, rect in crops.items():
    image = prop(rect)
    pivot = (round(image.width * (0.41 if kind == "bird" else 0.5)), image.height - 3)
    put_sprite(kind, "idle", image, pivot, sheet_source)
    if kind == "shrub":
        pixels = image.load()
        for y in range(image.height):
            for x in range(image.width):
                red, green, blue, alpha = pixels[x, y]
                if 54 < x < image.width - 34 and y < image.height * 0.82 and red > 138 and red - green > 34 and green - blue < 64:
                    pixels[x, y] = (round(red * 0.52), min(255, round(green * 1.06 + 21)), blue, alpha)
        put_sprite(kind, "picked", image, pivot, sheet_source)
    if kind == "bird":
        for pose, angle in (("look", -8), ("hop", 13)):
            # Rotate on a padded bitmap around the identical feet, then keep that same pivot.
            padded = Image.new("RGBA", (image.width + 48, image.height + 96))
            padded.paste(image, (24, 24))
            fixed_pivot = (pivot[0] + 24, pivot[1] + 24)
            frame = padded.rotate(angle, Image.Resampling.BICUBIC, center=fixed_pivot)
            put_sprite(kind, pose, frame, fixed_pivot, sheet_source)

for kind, points in {
    "leafToken": [(1409, 624), (1447, 590), (1546, 562), (1545, 628), (1522, 678),
                  (1474, 701), (1409, 728), (1411, 703), (1400, 654)],
    "waveToken": [(1570, 593), (1604, 590), (1630, 569), (1654, 573), (1676, 598),
                  (1696, 612), (1699, 633), (1687, 657), (1698, 687), (1683, 706),
                  (1652, 705), (1628, 725), (1598, 720), (1588, 695), (1563, 688),
                  (1553, 663), (1567, 637), (1557, 614)],
}.items():
    mask = Image.new("L", sheet.size)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    token = sheet.copy()
    token.putalpha(mask)
    token = ImageOps.expand(token.crop(mask.getbbox()), border=2)
    put_sprite(kind, "idle", token, (token.width // 2, token.height - 2), sheet_source)

if args.prior_pack:
    prior_manifest = json.loads((args.prior_pack / "manifest.json").read_text())
    name = "b/sprites.webp"
    atlas = args.prior_pack / name
    prior_hash = digest(atlas)
    pinned = "d1fa0ce3f943a41001668eae7075b9623d3a501e4b93ae03c1e87a2f41285b2d"
    if prior_hash != pinned or prior_manifest["files"][name]["sha256"] != pinned:
        ap.error("Prior B sprite atlas does not match PR #19's pinned SHA-256.")
    x, y, w, h = prior_manifest["frames"]["leaf"]["rect"]
    leaf = Image.open(atlas).crop((x, y, x + w, y + h))
    source = {"method": "PR #19 B leaf atlas crop, as used by PR #21", "sha256": prior_hash}
    put_sprite("researchLeaf", "idle", leaf, (54, 53), source)

manifest = {
    "version": 1, "packId": "living-pond-woodland", "bounds": [2400, 1460],
    "review": REVIEW, "license": LICENSE,
    "encoding": {"pillow": pillow_version, "libwebp": features.version("webp")},
    "layers": layers, "sprites": sprites, "files": files,
}
(args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
