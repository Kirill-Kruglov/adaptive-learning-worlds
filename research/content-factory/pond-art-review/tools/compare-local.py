"""Run a reference-preserving Qwen edit pair inside an isolated ComfyUI container."""
import hashlib
import json
import subprocess
import threading
import time
import urllib.error
from pathlib import Path

from bench_comfy import http, image_graph, run_prompt

RUN = Path("/run_io")
API = "http://127.0.0.1:8188"
GPU_GTT = Path("/sys/class/drm/card1/device/mem_info_gtt_used")
PROMPTS = {
    "lighting": (
        "Relight this exact picture-book pond at quiet moonlit night. Preserve the camera, horizon, "
        "shoreline, each tree and bank, every reflection shape and the watercolor textures. Change only "
        "the lighting and colors. Add a small crescent moon in the upper right and its soft reflection. "
        "Keep the water open. No animals, text or new foreground objects."
    ),
    "style": (
        "Redraw this exact picture-book pond in richly colored original hand-painted cel-gouache game art. "
        "Preserve the camera, horizon, shoreline, each tree and bank and the open water. Keep daylight. "
        "Use broad organic paint strokes, emerald plants, teal water, warm amber light and cobalt shadows. "
        "No animals, text or new foreground objects."
    ),
}


def sample_gtt():
    try:
        return int(GPU_GTT.read_text())
    except (OSError, ValueError):
        return None


def run():
    command = [
        "python", "/comfy/main.py", "--listen", "127.0.0.1", "--use-pytorch-cross-attention",
        "--preview-method", "none", "--disable-all-custom-nodes", "--disable-auto-launch",
        "--input-directory", str(RUN / "input"), "--output-directory", str(RUN / "output"),
        "--temp-directory", str(RUN / "temp"), "--user-directory", str(RUN / "user"),
    ]
    results = {
        "input_sha256": hashlib.sha256((RUN / "input/reference.png").read_bytes()).hexdigest(),
        "runs": {},
    }
    with (RUN / "server.log").open("w") as log, subprocess.Popen(command, stdout=log, stderr=log) as server:
        try:
            start = time.monotonic()
            while True:
                try:
                    stats = http(API, "/system_stats", timeout=2)
                    break
                except (urllib.error.URLError, TimeoutError):
                    if server.poll() is not None or time.monotonic() - start > 60:
                        raise RuntimeError("ComfyUI startup failed. See server.log.")
                    time.sleep(1)
            results["startup_seconds"] = round(time.monotonic() - start, 2)
            results["system"] = {key: stats["system"].get(key) for key in ("comfyui_version", "pytorch_version")}
            for label, prompt in PROMPTS.items():
                graph = image_graph("reference.png", 13013, 960, 544, label)
                graph["pos0"]["inputs"]["prompt"] = prompt
                (RUN / f"{label}.graph.json").write_text(json.dumps(graph, indent=2) + "\n")
                samples = []
                done = threading.Event()

                def sample():
                    while not done.is_set():
                        reading = sample_gtt()
                        if reading is not None:
                            samples.append(reading)
                        done.wait(0.5)

                sampling = threading.Thread(target=sample)
                sampling.start()
                try:
                    result = run_prompt(API, graph, timeout=300)
                finally:
                    done.set()
                    sampling.join()
                if result["status"] != "success":
                    raise RuntimeError(f"{label}: {result}")
                result["gtt_host_first_bytes"] = samples[0] if samples else None
                result["gtt_host_sampled_peak_bytes"] = max(samples, default=None)
                result["gtt_host_samples"] = len(samples)
                status = Path(f"/proc/{server.pid}/status").read_text().splitlines()
                result["server_peak_rss_kib_since_start"] = next(
                    (int(line.split()[1]) for line in status if line.startswith("VmHWM:")), None
                )
                output, = (RUN / "output").glob(f"{label}_*.png")
                result["output_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
                results["runs"][label] = result
                (RUN / "results.json").write_text(json.dumps(results, indent=2) + "\n")
        finally:
            server.terminate()


if __name__ == "__main__":
    run()
