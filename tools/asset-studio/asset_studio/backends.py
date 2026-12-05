"""Adapter registry. Each operation declares the reference modalities it consumes."""

import io
import importlib.util
import math
import random
import shutil
import subprocess
import wave
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .media import Cancelled, ffmpeg, run


def png(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def image_from(data):
    from PIL import Image
    return Image.open(io.BytesIO(data)).convert("RGBA")


def tool_version(name):
    if not shutil.which(name):
        return None
    result = subprocess.run([name, "-version"], capture_output=True, text=True, timeout=4)
    return result.stdout.splitlines()[0] if result.returncode == 0 and result.stdout else None


def bounded(params, name, default, low, high):
    value = params.get(name, default)
    if not isinstance(value, (int, float)) or not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


def require_params(params, allowed):
    unknown = params.keys() - set(allowed)
    if unknown:
        raise ValueError("Unsupported backend parameters: " + ", ".join(sorted(unknown)))


@dataclass
class Request:
    prompt: str
    params: dict
    profiles: dict
    refs: dict
    work: Path
    cancel: object
    progress: Callable


@dataclass
class Adapter:
    id: str
    version: str | None
    operations: dict
    generate: Callable
    unavailable: str = ""

    def describe(self):
        formats = {"image-edit": "image/png", "character": "image/png", "animation": "video/mp4",
                   "flipbook": "image/webp", "keyframes": "image/png",
                   "speech": "audio/wav", "sound": "audio/wav"}
        labels = {"animation": "Video clip", "flipbook": "Interactive flipbook", "keyframes": "Keyframe sequence"}
        operations = [{"id": op, "label": labels.get(op, op.replace("-", " ").title()), "reference_roles": roles,
                       "media_type": formats.get(op), "supports_revision": True}
                      for op, roles in self.operations.items()]
        return {"id": self.id, "label": self.id.replace("-", " ").title(),
                "version": self.version, "available": self.version is not None,
                "operations": operations, "unavailable_reason": self.unavailable or None}


def role(media, low=1, high=1, mode="content", access="public"):
    return {"media": media, "min": low, "max": high, "conditioning": mode, "access_class": access}


def paint(operation, req):
    from PIL import Image, ImageDraw, ImageFilter, ImageOps, __version__
    style = req.profiles.get("style", {}).get("settings", {})
    primary = req.params.get("color", style.get("color", "#509898"))
    if operation == "image-edit":
        require_params(req.params, ("color", "rim"))
        source = image_from(req.refs["image"][0])
        source.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
        colors = ImageOps.colorize(source.convert("L"), "#102631", "#f6e9ce", mid=primary).convert("RGBA")
        colors.putalpha(source.getchannel("A"))
        border = int(bounded(req.params, "rim", 0, 0, 9))
        if border:
            edge = Image.new("RGBA", source.size, style.get("rim_color", "#f4bd68"))
            edge.putalpha(source.getchannel("A").filter(ImageFilter.MaxFilter(border * 2 + 1)))
            edge.alpha_composite(colors)
            colors = edge
        return png(colors), "image/png", {"pillow": __version__, "source_pixels_used": True}

    require_params(req.params, ("pose", "hand_offset"))
    character = req.profiles.get("character", {}).get("settings", {})
    if not character:
        raise ValueError("Character rendering requires a pinned character profile")
    pose = req.params.get("pose", "rest")
    if pose not in {"rest", "reach", "jump"}:
        raise ValueError("Pose must be rest, reach or jump")
    shift = {"rest": 0, "reach": -9, "jump": -32}[pose]
    hand = int(bounded(req.params, "hand_offset", 0, -22, 22))
    image = Image.new("RGBA", (320, 320))
    draw = ImageDraw.Draw(image)
    stroke = "#182f3a"
    body = character.get("shell", primary)
    badge = character.get("badge", "#f0ac60")
    draw.ellipse([72, 280, 250, 299], fill="#24354038")
    for x in [115, 198]:
        draw.rounded_rectangle([x - 21, 249 + shift, x + 23, 278 + shift], 12,
                               fill=stroke)
    elbow = {"rest": 211, "reach": 149, "jump": 173}[pose] + shift + hand
    draw.line([(205, 192 + shift), (245, elbow), (262, elbow - 9)], fill=stroke, width=15, joint="curve")
    draw.ellipse([252, elbow - 18, 273, elbow + 2], fill=badge)
    draw.rounded_rectangle([90, 168 + shift, 226, 259 + shift], 35, fill=body, outline=stroke, width=6)
    draw.rounded_rectangle([66, 77 + shift, 250, 177 + shift], 44, fill=body, outline=stroke, width=6)
    draw.rounded_rectangle([91, 100 + shift, 225, 152 + shift], 23, fill=stroke)
    for x in [121, 192]:
        draw.ellipse([x - 8, 116 + shift, x + 8, 132 + shift], fill="#ddf9ee")
    draw.line([(157, 77 + shift), (157, 55 + shift)], fill=stroke, width=6)
    draw.ellipse([148, 43 + shift, 166, 61 + shift], fill=badge, outline=stroke, width=3)
    draw.regular_polygon((158, 211 + shift, 17), n_sides=3, rotation=0, fill=badge)
    return png(image), "image/png", {"pillow": __version__, "rig": "round-bot/v1", "anchor": [160, 280]}


def motion(_operation, req):
    from PIL import Image
    require_params(req.params, ("fps", "seconds", "lift"))
    frames = [image_from(data) for data in req.refs["pose"]]
    fps = int(bounded(req.params, "fps", 16, 8, 30))
    duration = bounded(req.params, "seconds", 1.5, .5, 6)
    lift = bounded(req.params, "lift", 36, 0, 64)
    count = round(duration * fps)
    bitmaps = []
    if _operation == "keyframes":
        return png(frames[0]), "image/png", {"representation": {
            "type": "animation.keyframes", "ticks_per_second": fps, "duration_ticks": count,
            "keys": [{"tick": round(i * (count - 1) / (len(frames) - 1)), "reference_index": i}
                     for i in range(len(frames))], "pivot": [0.5, 0.875],
        }}
    for index in range(count):
        if req.cancel.is_set():
            raise Cancelled
        phase = index / (count - 1)
        source = frames[min(int(phase * len(frames)), len(frames) - 1)].copy()
        source.thumbnail((320, 320), Image.Resampling.LANCZOS)
        frame = Image.new("RGBA", (384, 384), (0, 0, 0, 0) if _operation == "flipbook" else "#e2eee6")
        frame.alpha_composite(source, ((384 - source.width) // 2, 56 - round(lift * math.sin(math.pi * phase))))
        if _operation == "flipbook":
            bitmaps.append(frame)
        else:
            frame.convert("RGB").save(req.work / f"frame-{index:04d}.png")
        req.progress(.1 + .55 * (index + 1) / count, "rendering frames")
    if _operation == "flipbook":
        output = io.BytesIO()
        durations = [round((i + 1) * 1000 / fps) - round(i * 1000 / fps) for i in range(count)]
        bitmaps[0].save(output, format="WEBP", save_all=True, append_images=bitmaps[1:],
                        duration=durations, loop=0, lossless=True)
        return output.getvalue(), "image/webp", {"representation": {
            "type": "animation.frames", "loop": "repeat", "pivot": [0.5, 0.875],
            "ticks_per_second": fps, "duration_ticks": count, "alpha": True,
        }}
    out = req.work / "animation.mp4"
    run(ffmpeg() + ["-framerate", str(fps), "-i", str(req.work / "frame-%04d.png"),
                    "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p", str(out)], req.cancel)
    return out.read_bytes(), "video/mp4", {"fps": fps, "frames": count, "method": "pose-keyframes",
                                         "representation": {"type": "media.clip", "interactive": False,
                                                            "ticks_per_second": fps, "duration_ticks": count}}


def foley(_operation, req):
    require_params(req.params, ("seconds", "pitch", "seed"))
    duration = bounded(req.params, "seconds", .65, .1, 5)
    pitch = bounded(req.params, "pitch", 440, 80, 1600)
    seed = int(bounded(req.params, "seed", 17, 0, 2**32 - 1))
    random_source = random.Random(seed)
    samples = array("h")
    import sys
    for index in range(round(48000 * duration)):
        if index % 1024 == 0 and req.cancel.is_set():
            raise Cancelled
        t = index / 48000
        envelope = min(1, t / .014) * math.exp(-6 * t / duration) * min(1, (duration - t) / .04)
        ring = math.sin(2 * math.pi * pitch * t) + .24 * math.sin(2 * math.pi * pitch * 1.62 * t)
        samples.append(round(13000 * envelope * (ring + .20 * random_source.uniform(-1, 1))))
    if sys.byteorder != "little":
        samples.byteswap()
    stream = io.BytesIO()
    with wave.open(stream, "wb") as writer:
        writer.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        writer.writeframes(samples.tobytes())
    return stream.getvalue(), "audio/wav", {"synth": "damped-chime/v1", "seed": seed}


def flite_clip(text, work, cancel):
    # textfile keeps authored punctuation outside FFmpeg's filter expression.
    path = work / "speech.txt"
    path.write_text(text, encoding="utf-8")
    out = work / "stock.wav"
    run(ffmpeg() + ["-f", "lavfi", "-i", f"flite=textfile='{path}':voice=kal16", str(out)], cancel)
    return out


def duration(data):
    with wave.open(io.BytesIO(data)) as stream:
        return stream.getnframes() / stream.getframerate()


def speech(_operation, req):
    require_params(req.params, ("pace",))
    voice = req.profiles["voice"]["settings"]
    if voice.get("stock_voice") != "kal16" or voice.get("basis") != "licensed-synthetic-reference":
        raise ValueError("Flite pacing supports the licensed Kal16 synthetic profile only")
    out = flite_clip(req.prompt, req.work, req.cancel)
    reference = req.refs["voice"][0]
    # Match syllable-rate proxy using voiced clip duration per transcript word.
    seconds_per_word = duration(reference) / len(voice["transcript"].split())
    desired_duration = seconds_per_word * len(req.prompt.split())
    tempo = min(2, max(.5, duration(out.read_bytes()) / desired_duration))
    tempo = min(2, max(.5, tempo * bounded(req.params, "pace", 1, .7, 1.4)))
    paced = req.work / "paced.wav"
    run(ffmpeg() + ["-i", str(out), "-af", f"atempo={tempo:.6f}", str(paced)], req.cancel)
    return paced.read_bytes(), "audio/wav", {"voice": "flite-kal16", "tempo": round(tempo, 6),
                                              "conditioning": "reference pacing"}


def discover():
    pillow = importlib.util.find_spec("PIL") is not None
    ff = tool_version("ffmpeg")
    filters = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True,
                             timeout=4).stdout if ff else ""
    encoders = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True,
                              timeout=4).stdout if ff else ""
    video = ff and pillow and " libx264 " in encoders
    from .external import external_adapters
    adapters = [
        Adapter("pillow-art", "1" if pillow else None,
                {"image-edit": {"image": role(["image/png", "image/jpeg", "image/webp"])},
                 "character": {}}, paint, "" if pillow else "Pillow is absent"),
        Adapter("pose-animation", ff if video else None,
                {op: {"pose": role(["image/png", "image/webp"], 2, 8, "ordered keyframes")}
                 for op in ("animation", "flipbook", "keyframes")},
                motion, "" if video else "Pillow and an FFmpeg build with libx264 are required"),
        Adapter("procedural-foley", "1", {"sound": {}}, foley),
        Adapter("flite-pacing", ff if " flite " in filters else None,
                {"speech": {"voice": role(["audio/wav"], mode="pacing only; stock Kal16 timbre",
                                           access="restricted-voice")}},
                speech, "" if " flite " in filters else "FFmpeg libflite filter is absent"),
    ]
    return {adapter.id: adapter for adapter in [*adapters, *external_adapters()]}
