"""Original pond drawings, expressed as reusable curves and palette values."""

import math
import random

from PIL import Image, ImageDraw, ImageOps


SIZE = (960, 540)
ACTOR = (144, 124)
SEED = 1313


class Paint:
    """Draw at twice the pixel density for clean hand-shaped edges."""

    def __init__(self, size):
        self.size = size
        self.image = Image.new("RGBA", tuple(2 * v for v in size))
        self.draw = ImageDraw.Draw(self.image)

    @staticmethod
    def pixels(point):
        return tuple(round(v * 2) for v in point)

    def oval(self, box, fill, outline=None, width=1):
        self.draw.ellipse(self.pixels(box), fill, outline, width * 2)

    def line(self, points, fill, width=1):
        self.draw.line([self.pixels(p) for p in points], fill, width * 2, joint="curve")

    def curve(self, start, *segments, fill=None, stroke=None, width=1, close=()):
        points = [start]
        for handle1, handle2, end in segments:
            for step in range(1, 17):
                t = step / 16
                u = 1 - t
                points.append(tuple(u**3 * a + 3 * u**2 * t * b + 3 * u * t**2 * c + t**3 * d
                                    for a, b, c, d in zip(start, handle1, handle2, end)))
            start = end
        if fill:
            self.draw.polygon([self.pixels(p) for p in points + list(close)], fill)
        if stroke:
            self.line(points, stroke, width)

    def gradient(self, top, bottom, y=0):
        w, h = self.image.size
        ramp = Image.linear_gradient("L").resize((w, h - y * 2))
        self.image.paste(ImageOps.colorize(ramp, top, bottom), (0, y * 2))

    def paper(self, seed, inks):
        rng = random.Random(seed)
        grain = Paint(self.size)
        for _ in range(4400):
            x, y = rng.uniform(0, self.size[0]), rng.uniform(0, self.size[1])
            grain.oval((x, y, x + rng.uniform(.3, 1.6), y + rng.uniform(.3, 1.1)), rng.choice(inks))
        self.image = Image.alpha_composite(self.image, grain.image)

    def finish(self, mode="RGBA"):
        return self.image.resize(self.size, Image.Resampling.LANCZOS).convert(mode)


PALETTES = {
    "day": {
        "sky": ("#99bdb4", "#f6dc9e"), "water": ("#86bdb0", "#477e79"),
        "hill": ("#93a48a", "#738b72", "#557862"), "bank": "#56745c",
        "grass": "#779561", "wave": ("#aed1b2", "#67978a", "#c6d5ad"),
        "paper": ((71, 105, 91, 21), (255, 244, 200, 36)),
    },
    "night": {
        "sky": ("#28384d", "#687479"), "water": ("#507579", "#25474d"),
        "hill": ("#62787b", "#4b656c", "#3b555c"), "bank": "#3a5758",
        "grass": "#617969", "wave": ("#75979b", "#385e67", "#a2b6a4"),
        "paper": ((25, 49, 57, 29), (210, 223, 185, 25)),
    },
}


def shore(variant):
    p = PALETTES[variant]
    d = Paint(SIZE)
    d.gradient(*p["sky"])
    if variant == "day":
        d.oval((176, 52, 285, 161), "#eadba7")
        d.oval((193, 68, 267, 142), "#fff1bb")
        d.curve((541, 111), ((568, 88), (613, 95), (628, 84)),
                ((659, 53), (712, 85), (709, 107)), ((750, 92), (780, 111), (797, 118)),
                fill="#e8debc", close=((541, 118),))
    else:
        d.curve((217, 69), ((178, 91), (213, 148), (246, 137)),
                ((258, 133), (267, 128), (271, 113)), ((235, 123), (212, 101), (217, 69)),
                fill="#f7e8bd")
        for x, y, r in ((106, 61, 1.5), (359, 103, 2), (495, 50, 1.5), (640, 70, 2), (803, 42, 1.5), (860, 122, 2)):
            d.oval((x - r, y - r, x + r, y + r), "#e7dfb6")
    for start, curves, color in [
        ((0, 197), (((112, 125), (177, 165), (264, 203)), ((373, 255), (471, 165), (572, 156)),
                    ((744, 143), (845, 191), (960, 152))), p["hill"][0]),
        ((0, 204), (((162, 165), (209, 228), (335, 231)), ((511, 241), (565, 172), (699, 176)),
                    ((775, 166), (861, 226), (960, 206))), p["hill"][1]),
        ((0, 246), (((145, 220), (229, 267), (397, 245)), ((551, 224), (671, 208), (755, 228)),
                    ((830, 247), (898, 254), (960, 240))), p["hill"][2]),
    ]:
        d.curve(start, *curves, fill=color, close=((960, 300), (0, 300)))
    d.gradient(*p["water"], y=270)
    d.curve((0, 255), ((175, 240), (192, 295), (379, 274)),
            ((589, 228), (684, 245), (805, 267)), ((881, 275), (912, 250), (960, 253)),
            fill=p["bank"], close=((960, 275), (0, 279)))
    d.curve((0, 277), ((130, 257), (197, 303), (381, 277)),
            ((577, 254), (687, 250), (800, 277)), ((857, 291), (927, 273), (960, 269)),
            stroke=p["wave"][0], width=2)
    rng = random.Random(SEED)
    for index in range(58):
        x, y = rng.uniform(25, 900), rng.uniform(289, 518)
        w = rng.uniform(9, 46) * (1 + (y - 289) / 245)
        d.curve((x, y), ((x + w / 3, y - 1.7), (x + w * .7, y - 2), (x + w, y)),
                stroke=p["wave"][index % 3], width=1 + (index % 5 == 0))
    for x, y in ((146, 318), (806, 336), (241, 466), (742, 460)):
        d.oval((x - 34, y - 5, x + 34, y + 7), p["wave"][1])
        d.curve((x - 22, y - 1), ((x - 8, y - 23), (x + 17, y - 18), (x + 25, y - 3)),
                ((x + 15, y + 5), (x - 14, y + 5), (x - 22, y - 1)), fill=p["grass"])
        if variant == "day" and x in (146, 742):
            for dx, dy in ((-8, -13), (0, -19), (8, -13)):
                d.oval((x + dx - 6, y + dy - 6, x + dx + 6, y + dy + 5), "#eee1a4")
            d.oval((x - 4, y - 16, x + 4, y - 9), "#dab464")
    d.paper(SEED + 25, p["paper"])
    return d.finish("RGB")


def underwater():
    d = Paint(SIZE)
    d.gradient("#a6cbb8", "#355a60")
    for i, x in enumerate(range(40, 950, 86)):
        d.curve((x, 24), ((x + 22, 90), (x + 5, 116), (x + 27, 186)),
                ((x + 8, 123), (x - 17, 65), (x - 5, 36)), fill=("#92b7ad", "#99beb0")[i % 2])
    d.curve((0, 25), ((185, -4), (334, 64), (508, 29)), ((664, -3), (817, 54), (960, 30)),
            fill="#ccddbe", close=((960, 0), (0, 0)))
    d.curve((0, 39), ((207, 4), (347, 71), (504, 38)), ((667, 3), (817, 66), (960, 40)),
            stroke="#dfe4bf", width=3)
    for y, color in ((420, "#63807a"), (463, "#a4a783")):
        d.curve((0, y), ((146, y - 48), (353, y + 54), (510, y + 8)),
                ((747, y - 47), (818, y - 17), (960, y + 14)), fill=color, close=((960, 540), (0, 540)))
    for x, y, size in ((82, 462, 76), (138, 475, 55), (865, 476, 100), (906, 500, 71)):
        d.curve((x, y), ((x - size / 2, y - size / 2), (x + size / 2, y - size), (x - size / 5, y - size)),
                ((x - size / 1.5, y - size / 2), (x - 5, y - size / 2), (x, y)), fill="#426e61")
    for x, y, r in ((368, 472, 28), (421, 489, 23), (693, 480, 46), (791, 427, 38), (174, 514, 50)):
        d.oval((x - r, y - r / 3, x + r, y + r / 3), "#848f7b")
        d.oval((x - r * .8, y - r / 3, x + r * .6, y + r / 8), "#b4b38f")
    # The lily stem sits on the horizontal axis of the surface composition.
    d.curve((564, 32), ((534, 106), (589, 168), (560, 234)),
            ((548, 287), (601, 332), (580, 443)), stroke="#5b775f", width=8)
    d.curve((561, 186), ((565, 222), (604, 202), (610, 270)), stroke="#72917c", width=3)
    d.curve((572, 256), ((526, 266), (516, 296), (534, 338)), stroke="#72917c", width=4)
    d.paper(SEED + 51, ((48, 87, 88, 30), (214, 230, 190, 31)))
    return d.finish("RGB")


def frog(pose):
    d = Paint(ACTOR)
    y = {"rest": 0, "crouch": 7, "air": -12}[pose]
    ink, green, flank, belly = "#354c3b", "#9baa57", "#71874e", "#e0d69d"
    if pose == "air":
        d.curve((56, 82), ((32, 87), (14, 103), (24, 109)),
                ((40, 117), (58, 103), (64, 94)), fill=flank, stroke=ink, width=2)
        d.curve((87, 84), ((115, 86), (127, 99), (123, 105)),
                ((116, 116), (94, 106), (80, 95)), fill=flank, stroke=ink, width=2)
    else:
        d.oval((19, 74, 64, 109), flank, ink, 2)
        d.oval((82, 74, 125, 109), flank, ink, 2)
        d.line([(26, 104), (39, 106), (54, 105)], "#a1a265", 2)
        d.line([(91, 105), (102, 106), (116, 102)], "#a1a265", 2)
    d.oval((41, 53 + y, 106, 104), green, ink, 2)
    d.oval((52, 66 + y, 98, 99), belly)
    d.curve((29, 55 + y), ((23, 32 + y), (27, 17 + y), (45, 17 + y)),
            ((56, 16 + y), (62, 24 + y), (63, 34 + y)), ((70, 32 + y), (75, 32 + y), (81, 33 + y)),
            ((84, 16 + y), (101, 13 + y), (110, 24 + y)), ((120, 35 + y), (119, 43 + y), (115, 55 + y)),
            ((111, 72 + y), (40, 78 + y), (29, 55 + y)), fill=green, stroke=ink, width=2)
    for x in (46, 100):
        d.oval((x - 10, 26 + y, x + 10, 47 + y), "#eee6b6")
        d.oval((x - 3, 31 + y, x + 7, 44 + y), ink)
        d.oval((x + 2, 32 + y, x + 5, 35 + y), "#f9edc8")
    d.curve((62, 53 + y), ((68, 60 + y), (81, 62 + y), (87, 52 + y)), stroke=ink, width=2)
    for x, dy, r in ((39, 54, 2), (44, 57, 1.3), (47, 53, 1), (100, 56, 1.5), (105, 54, 2)):
        d.oval((x - r, dy - r + y, x + r, dy + r + y), "#d1a272")
    return d.finish()


def lily():
    d = Paint(ACTOR)
    d.oval((4, 70, 140, 97), (38, 83, 71, 85))
    d.curve((74, 72), ((99, 65), (108, 58), (125, 52)), ((105, 34), (34, 37), (12, 59)),
            ((-1, 88), (70, 100), (113, 87)), ((128, 81), (130, 78), (130, 75)),
            ((104, 77), (99, 73), (74, 72)), fill="#77944f", stroke="#456743", width=2)
    d.line([(72, 70), (45, 64), (20, 66)], "#aeb36f", 2)
    d.line([(73, 72), (53, 82), (36, 83)], "#aeb36f", 2)
    return d.finish()


def leaf():
    d = Paint(ACTOR)
    d.oval((17, 65, 125, 90), (45, 85, 64, 82))
    d.curve((17, 70), ((46, 48), (55, 47), (114, 48)),
            ((102, 86), (61, 102), (17, 70)), fill="#d8b15f", stroke="#7e713f", width=2)
    d.curve((17, 70), ((55, 80), (81, 65), (103, 54)), stroke="#927943", width=2)
    d.line([(55, 72), (44, 61)], "#927943")
    d.line([(69, 70), (81, 78)], "#927943")
    return d.finish()


def reed():
    d = Paint(ACTOR)
    d.curve((67, 118), ((60, 77), (48, 48), (45, 23)), stroke="#566f48", width=4)
    d.curve((71, 118), ((76, 81), (90, 47), (98, 24)), stroke="#64784c", width=4)
    d.curve((70, 118), ((43, 112), (26, 90), (20, 60)), ((51, 78), (53, 100), (70, 118)), fill="#778f5e")
    d.curve((70, 118), ((92, 92), (104, 78), (130, 81)), ((112, 98), (104, 108), (70, 118)), fill="#7f925c")
    d.line([(45, 24), (41, 8)], "#8d6249", 8)
    d.line([(98, 25), (103, 9)], "#a57752", 8)
    return d.finish()


def fish():
    d = Paint(ACTOR)
    d.curve((95, 66), ((109, 47), (115, 47), (135, 46)), ((127, 59), (127, 66), (137, 82)),
            ((114, 83), (105, 74), (95, 66)), fill="#cf925f", stroke="#765e54", width=2)
    d.curve((54, 47), ((59, 35), (71, 32), (87, 33)), ((82, 39), (85, 48), (88, 54)),
            fill="#d5a064", stroke="#765e54", width=2)
    d.curve((15, 64), ((34, 42), (72, 46), (98, 61)), ((90, 80), (50, 94), (15, 64)),
            fill="#ddb786", stroke="#765e54", width=2)
    d.curve((27, 70), ((44, 72), (63, 72), (80, 65)), stroke="#f4d7a0", width=3)
    d.oval((34, 57, 42, 65), "#3c4e45")
    return d.finish()


POSES = ("rest", "crouch", "air")
ANCHORS = {
    **{f"frog_{pose}": (0.5, 105 / 124) for pose in POSES},
    "lily": (0.5, 72 / 124), "leaf": (0.5, 72 / 124),
    "reed": (0.5, 118 / 124), "fish": (0.5, 67 / 124),
}


def sprites():
    return {**{f"frog_{pose}": frog(pose) for pose in POSES},
            "lily": lily(), "leaf": leaf(), "reed": reed(), "fish": fish()}


def composite(plate, sources, variant, phase=0):
    canvas = plate.convert("RGBA")

    def place(name, x, y, scale=1, angle=0, mirror=False, grade=None):
        sprite = sources[name]
        if grade:
            tint = Image.new("RGBA", sprite.size, grade)
            tint.putalpha(sprite.getchannel("A"))
            sprite = Image.blend(sprite, tint, .22)
        if mirror:
            sprite = ImageOps.mirror(sprite)
        px, py = ANCHORS[name]
        if angle:
            pivot = (sprite.width * px, sprite.height * py)
            sprite = sprite.rotate(angle, Image.Resampling.BICUBIC, center=pivot)
        if scale != 1:
            sprite = sprite.resize(tuple(round(v * scale) for v in sprite.size), Image.Resampling.LANCZOS)
        canvas.alpha_composite(sprite, (round(x - sprite.width * px), round(y - sprite.height * py)))

    if variant == "underwater":
        place("fish", 594 + 52 * math.sin(phase), 272, 1.25)
        place("fish", 370, 338, .53, mirror=True, grade="#789c8d")
    else:
        shade = "#43597c" if variant == "night" else None
        place("lily", 568, 346, 1.37, grade=shade)
        place("leaf", 310 + 13 * math.sin(phase), 413, .82, angle=2.5 * math.sin(phase), grade=shade)
        s = phase / math.tau
        hop = math.sin(math.pi * (s - .29) / .32) if .29 < s < .61 else 0
        pose = "air" if hop else ("crouch" if .19 < s < .29 else "rest")
        place(f"frog_{pose}", 568, 338 - 38 * hop, 1.18, grade=shade)
        place("reed", 86, 527, 1.5, angle=2.7 * math.sin(phase), grade=shade)
        place("reed", 904, 527, 1.55, angle=-2.7 * math.sin(phase), mirror=True, grade=shade)
    return canvas.convert("RGB")
