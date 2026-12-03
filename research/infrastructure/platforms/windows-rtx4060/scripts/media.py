"""Benchmark existing FFmpeg encoders on generated video or audio."""

import argparse
import json
import re
import subprocess
from statistics import median
from threading import Event, Thread


def read_vram():
    try:
        result = subprocess.run(
            ["nvidia-smi", "-i", "0", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, check=True, timeout=3,
        )
        return int(result.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def sample_vram(stop, samples):
    while not stop.is_set():
        value = read_vram()
        if value is not None:
            samples.append(value)
        stop.wait(0.10)


def run_encode(ffmpeg, workload, sample_gpu):
    if workload == "opus":
        arguments = [
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
            "-t", "30", "-af", "volume=-6dB", "-c:a", "libopus", "-b:a", "64k",
        ]
        units = 30
    else:
        arguments = [
            "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30",
            "-frames:v", "300", "-an", "-pix_fmt", "yuv420p",
        ]
        if workload == "h264-nvenc":
            arguments += ["-c:v", "h264_nvenc", "-gpu", "0", "-preset", "p4"]
        else:
            arguments += ["-c:v", "libx264", "-threads", "4", "-preset", "veryfast"]
        units = 300

    baseline = read_vram() if sample_gpu else None
    stop = Event()
    samples = []
    sampler = Thread(target=sample_vram, args=(stop, samples)) if baseline is not None else None
    if sampler is not None:
        sampler.start()
    try:
        result = subprocess.run(
            [ffmpeg, "-hide_banner", "-nostdin", "-nostats", "-benchmark", "-progress", "pipe:1",
             *arguments, "-f", "null", "-"],
            capture_output=True, text=True, check=True, timeout=120,
        )
    finally:
        stop.set()
        if sampler is not None:
            sampler.join()

    progress = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    if progress.get("progress") != "end":
        raise RuntimeError("FFmpeg did not report completion")
    if workload == "opus":
        if int(progress.get("out_time_us", "0")) < 30_000_000:
            raise RuntimeError("FFmpeg did not encode 30 seconds of audio")
    elif int(progress.get("frame", "0")) != units:
        raise RuntimeError("FFmpeg did not encode 300 frames")

    timing = re.search(r"\brtime=(\d+(?:\.\d+)?)s", result.stderr)
    memory = re.search(r"\bmaxrss=(\d+)KiB", result.stderr)
    if timing is None or float(timing[1]) <= 0:
        raise RuntimeError("FFmpeg did not report a positive elapsed time")
    seconds = float(timing[1])
    return {
        "seconds": seconds,
        "units_per_s": round(units / seconds, 2),
        "peak_host_working_set_mib": round(int(memory[1]) / 1024, 2) if memory and int(memory[1]) else None,
        "device_vram_baseline_mib": baseline,
        "device_vram_sampled_peak_mib": max(samples) if samples else None,
        "device_vram_sample_count": len(samples),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload", choices=("h264-cpu", "h264-nvenc", "opus"))
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--sample-vram", action="store_true", help="sample NVIDIA device 0 during NVENC")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    if args.sample_vram and args.workload != "h264-nvenc":
        parser.error("--sample-vram requires h264-nvenc")
    try:
        version = subprocess.run(
            [args.ffmpeg, "-version"], capture_output=True, text=True, check=True, timeout=10,
        ).stdout.splitlines()[0]
        trials = [run_encode(args.ffmpeg, args.workload, args.sample_vram) for _ in range(args.repeats)]
    except subprocess.CalledProcessError as error:
        parser.exit(1, error.stderr or f"FFmpeg exited with status {error.returncode}\n")
    print(json.dumps({
        "workload": args.workload,
        "ffmpeg": version,
        "unit": "audio seconds" if args.workload == "opus" else "frames",
        "median_seconds": median(trial["seconds"] for trial in trials),
        "median_units_per_s": round(median(trial["units_per_s"] for trial in trials), 2),
        "trials": trials,
    }, indent=2))


if __name__ == "__main__":
    main()
