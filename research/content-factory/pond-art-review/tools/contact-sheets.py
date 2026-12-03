"""Create the A/B sheets from six Chromium canvas captures and the packed sprites."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = Path("/usr/share/fonts/truetype/dejavu")
PAPER = "#f4f1e7"
INK = "#233d34"
MUTED = "#496456"
HEADINGS = ("A  ·  Illustrated encyclopedia", "B  ·  Expressive game art")
W, MARGIN, GAP = 1360, 30, 22
PANEL = (W - 2 * MARGIN - GAP) // 2


def font(size, serif=False):
    filename = "DejaVuSerif.ttf" if serif else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT / filename), size)


def start(title, subtitle, height):
    image = Image.new("RGB", (W, height), PAPER)
    painter = ImageDraw.Draw(image)
    painter.text((MARGIN, 22), title, font=font(40, True), fill=INK)
    painter.text((MARGIN, 79), subtitle, font=font(19), fill=MUTED)
    return image, painter


def label(painter, x, y, text, size=19):
    painter.text((x, y), text, font=font(size), fill=INK)


def save(image, path):
    image.save(path, quality=91, method=6)


def environments(captures, dest):
    width = PANEL
    height = round(width * 9 / 16)
    bottom = 155 + 3 * (height + 42) + 6
    sheet, painter = start("Living Pond / Environments",
        "The same interactive scene rendered in two art directions", bottom)
    for column, (pack, heading) in enumerate(zip("ab", HEADINGS)):
        x = MARGIN + column * (PANEL + GAP)
        label(painter, x, 119, heading, 23)
        for row, (slug, view) in enumerate((("day", "Day"), ("night", "Night"), ("underwater", "Underwater"))):
            y = 155 + row * (height + 42)
            with Image.open(captures / f"{pack}-{slug}.png") as image:
                sheet.paste(image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS), (x, y))
            label(painter, x, y + height + 7, view, 17)
    save(sheet, dest / "environments.webp")


def sprites(dest):
    names = ["frog-rest", "frog-crouch", "frog-jump", "frog-land", "lily",
             "reeds", "dragonfly", "fish", "plant", "leaf"]
    labels = ["Rest", "Crouch", "Jump", "Land", "Lily pad",
              "Reeds", "Dragonfly", "Fish", "Pondweed", "Loose leaf"]
    frames = json.loads((ROOT / "assets/manifest.json").read_text())["frames"]
    sheet, painter = start("Living Pond / Sprites",
        "Frog and habitat layers on a checkerboard, with the frog's common pivot marked", 500)
    cell_w, cell_h = PANEL // 5, 132
    for column, (pack, heading) in enumerate(zip("ab", HEADINGS)):
        x0 = MARGIN + column * (PANEL + GAP)
        label(painter, x0, 119, heading, 23)
        with Image.open(ROOT / f"assets/{pack}/sprites.webp") as atlas:
            for index, (name, caption) in enumerate(zip(names, labels)):
                row, cell = divmod(index, 5)
                x, y = x0 + cell * cell_w, 159 + row * 160
                cell_img = Image.new("RGBA", (cell_w - 5, cell_h), "#e7ebe0")
                squares = ImageDraw.Draw(cell_img)
                for dy in range(0, cell_img.height, 15):
                    for dx in range((dy // 15 % 2) * 15, cell_img.width, 30):
                        squares.rectangle((dx, dy, dx + 14, dy + 14), fill="#f6f8ee")
                sx, sy, sw, sh = frames[name]["rect"]
                ax, ay = frames[name]["anchor"]
                scale = .73 if row == 0 else min(.85, 120 / sh, (cell_w - 10) / sw)
                crop = atlas.crop((sx, sy, sx + sw, sy + sh)).resize(
                    (round(sw * scale), round(sh * scale)), Image.Resampling.LANCZOS
                )
                px = cell_img.width // 2
                py = 100 if index < 4 else round((cell_h - crop.height) / 2 + ay * scale)
                cell_img.alpha_composite(crop, (px - round(ax * scale), py - round(ay * scale)))
                if index < 4:
                    squares.line((px - 5, py, px + 5, py), fill="#37575a", width=1)
                    squares.line((px, py - 4, px, py + 4), fill="#37575a", width=1)
                sheet.paste(cell_img, (x, y))
                label(painter, x + 2, y + cell_h + 5, caption, 16)
    save(sheet, dest / "sprites.webp")


def local_comparison(scratch, dest):
    width = (W - 2 * MARGIN - 2 * GAP) // 3
    height = round(width * 9 / 16)
    sheet, painter = start("Living Pond / Strix Halo study",
        "Two local Qwen edits of the earlier procedural plate, each using seed 13013", 192 + height)
    for index, (source, caption) in enumerate((
        (ROOT.parent / "samples/plate-day.png", "PR #14 reference"),
        (next((scratch / "output").glob("lighting_*.png")), "Lighting edit · cold"),
        (next((scratch / "output").glob("style_*.png")), "Style edit · warm"),
    )):
        x = MARGIN + index * (width + GAP)
        with Image.open(source) as image:
            sheet.paste(image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS), (x, 119))
        label(painter, x, 130 + height, caption, 18)
    save(sheet, dest / "strix-halo.webp")


if __name__ == "__main__":
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("captures", type=Path)
    arguments.add_argument("--local-scratch", type=Path)
    args = arguments.parse_args()
    destination = ROOT / "contact-sheets"
    environments(args.captures, destination)
    sprites(destination)
    if args.local_scratch:
        local_comparison(args.local_scratch, destination)
