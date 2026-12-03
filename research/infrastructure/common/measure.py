#!/usr/bin/env python3
"""Run a command while sampling GPU / host memory, power and temperature.

Platform-neutral wrapper used by the benchmark scripts. It only reads public
sysfs/procfs counters and never records environment variables, user names,
host names or file contents.

Supported sensors:
  * AMD amdgpu (sysfs): mem_info_{vram,gtt}_used, gpu_busy_percent,
    hwmon power1_average/power1_input (uW), temp1_input (m°C)
  * NVIDIA: nvidia-smi query (if present; used on the Windows/WSL/Linux CUDA box)
  * Host: /proc/meminfo MemAvailable (Linux only)

Usage:
  measure.py --out result.json [--label NAME] [--interval 0.25] -- CMD ARGS...

The command's stdout/stderr are written to <out>.log; the summary JSON has the
exact command line, wall time, exit code and peak/baseline sensor values.
Peak "delta" values are relative to a short baseline taken before the command
starts, so they approximate the command's own footprint *only if nothing else
allocates GPU memory at the same time* (see report for caveats).
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
import time


def _read_int(path: str) -> int | None:
    try:
        with open(path) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return None


def find_amdgpu() -> str | None:
    for dev in sorted(glob.glob("/sys/class/drm/card*/device")):
        if os.path.exists(os.path.join(dev, "mem_info_gtt_used")):
            return dev
    return None


def host_mem_available_kb() -> int | None:
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1])
    except OSError:
        pass
    return None


class Sampler:
    def __init__(self, interval: float):
        self.interval = interval
        self.amd = find_amdgpu()
        self.hwmon = None
        if self.amd:
            hw = sorted(glob.glob(os.path.join(self.amd, "hwmon", "hwmon*")))
            self.hwmon = hw[0] if hw else None
        self.nvsmi = shutil.which("nvidia-smi") if not self.amd else None
        self.samples: list[dict] = []
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True)

    def sample(self) -> dict:
        s: dict = {"t": time.monotonic()}
        if self.amd:
            vram = _read_int(os.path.join(self.amd, "mem_info_vram_used"))
            gtt = _read_int(os.path.join(self.amd, "mem_info_gtt_used"))
            s["gpu_mem_bytes"] = (vram or 0) + (gtt or 0)
            s["gpu_busy_pct"] = _read_int(os.path.join(self.amd, "gpu_busy_percent"))
            if self.hwmon:
                p = _read_int(os.path.join(self.hwmon, "power1_average"))
                if p is None:
                    p = _read_int(os.path.join(self.hwmon, "power1_input"))
                s["power_w"] = p / 1e6 if p is not None else None
                t = _read_int(os.path.join(self.hwmon, "temp1_input"))
                s["temp_c"] = t / 1000 if t is not None else None
        elif self.nvsmi:
            try:
                out = subprocess.run(
                    [self.nvsmi, "--query-gpu=memory.used,utilization.gpu,power.draw,temperature.gpu",
                     "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=5).stdout.strip().splitlines()[0]
                mem, util, pwr, tmp = [x.strip() for x in out.split(",")]
                s["gpu_mem_bytes"] = int(float(mem) * 2**20)
                s["gpu_busy_pct"] = float(util)
                s["power_w"] = float(pwr) if pwr not in ("[N/A]", "N/A") else None
                s["temp_c"] = float(tmp)
            except Exception:  # sensor failure must never kill a benchmark
                pass
        s["host_mem_available_kb"] = host_mem_available_kb()
        return s

    def _loop(self):
        while not self._stop.is_set():
            self.samples.append(self.sample())
            self._stop.wait(self.interval)

    def start(self):
        self._t.start()

    def stop(self):
        self._stop.set()
        self._t.join()
        self.samples.append(self.sample())


def redact(text: str) -> str:
    """Keep published results free of local directory layout, user name and home path.

    Asset directories passed via env vars (e.g. COMFY_DIR=/data/x) are shown as $COMFY_DIR.
    """
    pairs = [(os.environ.get(v, ""), f"${v}") for v in ("COMFY_DIR", "HF_DIR", "MODELS_DIR", "WORK", "RESULTS_DIR")]
    for val, name in sorted(pairs, key=lambda p: -len(p[0])):
        if len(val) > 1:
            text = text.replace(val.rstrip("/"), name)
    home = os.path.expanduser("~")
    return text.replace(home, "~") if home and home != "/" else text


def _vals(samples, key):
    return [s[key] for s in samples if s.get(key) is not None]


def summarize(baseline: list[dict], run: list[dict]) -> dict:
    out: dict = {}
    bmem = _vals(baseline, "gpu_mem_bytes")
    rmem = _vals(run, "gpu_mem_bytes")
    if bmem and rmem:
        base = sorted(bmem)[len(bmem) // 2]
        out["gpu_mem_baseline_gib"] = round(base / 2**30, 2)
        out["gpu_mem_peak_gib"] = round(max(rmem) / 2**30, 2)
        out["gpu_mem_peak_delta_gib"] = round((max(rmem) - base) / 2**30, 2)
    hb = _vals(baseline, "host_mem_available_kb")
    hr = _vals(run, "host_mem_available_kb")
    if hb and hr:
        out["host_mem_available_baseline_gib"] = round(max(hb) / 2**20, 2)
        out["host_mem_available_min_gib"] = round(min(hr) / 2**20, 2)
        out["host_mem_peak_delta_gib"] = round((max(hb) - min(hr)) / 2**20, 2)
    p = _vals(run, "power_w")
    if p:
        out["power_avg_w"] = round(sum(p) / len(p), 1)
        out["power_max_w"] = round(max(p), 1)
    pb = _vals(baseline, "power_w")
    if pb:
        out["power_idle_w"] = round(sum(pb) / len(pb), 1)
    t = _vals(run, "temp_c")
    if t:
        out["temp_max_c"] = round(max(t), 1)
    b = _vals(run, "gpu_busy_pct")
    if b:
        out["gpu_busy_avg_pct"] = round(sum(b) / len(b), 1)
    out["n_samples"] = len(run)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="summary JSON path; command log goes to <out>.log")
    ap.add_argument("--label", default="")
    ap.add_argument("--interval", type=float, default=0.25)
    ap.add_argument("--baseline-seconds", type=float, default=2.0)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if not cmd:
        ap.error("no command given")

    s = Sampler(a.interval)
    baseline = []
    t_end = time.monotonic() + a.baseline_seconds
    while time.monotonic() < t_end:
        baseline.append(s.sample())
        time.sleep(a.interval)

    log_path = a.out + ".log"
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    started = dt.datetime.now(dt.timezone.utc)
    s.start()
    t0 = time.monotonic()
    with open(log_path, "w") as log:
        rc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT).returncode
    wall = time.monotonic() - t0
    s.stop()

    summary = {
        "label": a.label,
        "started_utc": started.isoformat(timespec="seconds"),
        "command": redact(shlex.join(cmd)),
        "exit_code": rc,
        "wall_seconds": round(wall, 2),
        "sensors": "amdgpu-sysfs" if s.amd else ("nvidia-smi" if s.nvsmi else "host-only"),
        "measured": summarize(baseline, s.samples),
        "log": os.path.basename(log_path),
    }
    with open(a.out, "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    print(json.dumps(summary["measured"]), file=sys.stderr)
    return rc


if __name__ == "__main__":
    sys.exit(main())
