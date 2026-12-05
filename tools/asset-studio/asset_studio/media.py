"""Bounded subprocesses, media validation and repeatable runtime derivatives."""

import io
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

MEDIA = {
    "image/png": ("png", "video"), "image/jpeg": ("jpg", "video"), "image/webp": ("webp", "video"),
    "audio/wav": ("wav", "audio"), "audio/ogg": ("ogg", "audio"), "video/mp4": ("mp4", "video"),
    "video/webm": ("webm", "video"),
}
FORMATS = {
    "png": {"png"}, "jpg": {"mjpeg"}, "webp": {"webp"}, "wav": {"wav"}, "ogg": {"ogg"},
    "mp4": {"mp4"}, "webm": {"webm"},
}
DEMUXERS = {"png": "png_pipe", "jpg": "jpeg_pipe", "webp": "webp_pipe", "wav": "wav",
            "ogg": "ogg", "mp4": "mov", "webm": "matroska"}
MAX_MEDIA = 24 * 1024 * 1024


class Cancelled(Exception):
    pass


def run(args, cancel, *, timeout=120):
    with tempfile.TemporaryFile() as log:
        with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=log, stderr=log) as process:
            deadline = time.monotonic() + timeout
            try:
                while process.poll() is None:
                    if cancel.wait(.05):
                        raise Cancelled
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Media tool exceeded its job timeout")
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
            log.seek(0, 2)
            log.seek(max(0, log.tell() - 8192))
            result = log.read()
            if process.returncode:
                raise RuntimeError(result.decode(errors="replace").strip().splitlines()[-1][:500]
                                   if result.strip() else "Media tool failed")
            return result


def ffmpeg():
    executable = shutil.which("ffmpeg")
    if not executable:
        raise RuntimeError("FFmpeg is unavailable")
    return [executable, "-v", "error", "-nostdin", "-y"]


def inspect(path, media_type, cancel):
    extension, expected = MEDIA[media_type]
    if path.stat().st_size > MAX_MEDIA:
        raise ValueError("Media exceeds the 24 MiB local limit")
    if media_type.startswith("image/"):
        from PIL import Image, UnidentifiedImageError
        try:
            with Image.open(path) as image:
                if image.format != {"png": "PNG", "jpg": "JPEG", "webp": "WEBP"}[extension]:
                    raise ValueError("Image encoding does not match the declared media type")
                width, height = image.size
                frames = getattr(image, "n_frames", 1)
                if width * height > 4096 * 4096 or frames > 180 or width * height * frames > 48_000_000:
                    raise ValueError("Image exceeds the decoded frame limit")
                image.verify()
                return {"codec_name": "mjpeg" if extension == "jpg" else extension, "width": width,
                        "height": height, "frames": frames}
        except UnidentifiedImageError as error:
            raise ValueError("Invalid image bytes") from error
    result = json.loads(run(["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", DEMUXERS[extension],
                             "-show_streams", "-show_format", "-of", "json", str(path)], cancel))
    streams = result["streams"]
    stream = next((item for item in streams if item["codec_type"] == expected), None)
    if not stream:
        raise ValueError("Declared media type does not match the stream")
    tokens = set(result["format"]["format_name"].split(","))
    if not tokens & FORMATS[extension]:
        raise ValueError("Container does not match the declared media type")
    info = {k: stream[k] for k in ("codec_name", "width", "height", "sample_rate", "channels") if k in stream}
    if stream.get("width", 0) * stream.get("height", 0) > 4096 * 4096:
        raise ValueError("Media frame exceeds the pixel limit")
    if "duration" in result["format"]:
        info["seconds"] = float(result["format"]["duration"])
        if info["seconds"] > 120:
            raise ValueError("Media exceeds the 120-second local limit")
    return info


def derivative(data, media_type, cancel, scratch=None):
    with tempfile.TemporaryDirectory(dir=scratch) as directory:
        work = Path(directory)
        source = work / ("input." + MEDIA[media_type][0])
        source.write_bytes(data)
        inspected = inspect(source, media_type, cancel)
        if inspected.get("frames", 1) > 1:
            if media_type != "image/webp":
                raise ValueError("Multi-frame images require WebP")
            return data, media_type, "animated-webp-preserve-frames-v1", inspected, inspected
        if media_type.startswith("image/"):
            from PIL import Image, ImageOps
            with Image.open(io.BytesIO(data)) as original:
                image = ImageOps.exif_transpose(original).convert("RGBA")
            image.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
            out = work / "runtime.webp"
            image.save(out, lossless=True, method=4, exact=True)
            result_type = "image/webp"
            recipe = "webp-lossless-alpha-max1024-v1"
        else:
            args = ffmpeg() + ["-protocol_whitelist", "file", "-f", DEMUXERS[MEDIA[media_type][0]],
                               "-i", str(source), "-map_metadata", "-1"]
            if media_type.startswith("audio/"):
                out = work / "runtime.ogg"
                args += ["-map", "0:a:0", "-vn", "-ac", "1", "-ar", "48000",
                         "-c:a", "libopus", "-b:a", "64k", "-serial_offset", "42", "-fflags", "+bitexact"]
                result_type = "audio/ogg"
                recipe = "opus-mono-48k-64k-v1"
            else:
                out = work / "runtime.mp4"
                args += ["-map", "0:v:0", "-an", "-vf", "scale='min(1280,iw)':-2,pad=ceil(iw/2)*2:ceil(ih/2)*2",
                         "-c:v", "libx264", "-threads", "1", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
                result_type = "video/mp4"
                recipe = "mp4-h264-opaque-max1280-v1"
            run(args + [str(out)], cancel)
        return out.read_bytes(), result_type, recipe, inspected, inspect(out, result_type, cancel)
