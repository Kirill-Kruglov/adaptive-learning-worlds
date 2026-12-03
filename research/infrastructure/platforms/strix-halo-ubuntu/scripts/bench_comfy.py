#!/usr/bin/env python3
"""Illustration and animation benchmarks through ComfyUI (existing ROCm image + existing weights).

Stages (each starts its own throw-away ComfyUI container so peak memory is per stage):
  image : Qwen-Image-Edit-2511 fp8 + Lightning 4-step LoRA.
          A synthetic flat-colour "pond sketch" (drawn locally with Pillow) is turned
          into a picture-book illustration -> sketch-to-illustration workflow.
          1 cold run (includes model load) + N warm runs with different seeds.
  video : Wan2.1 I2V 14B 480p fp8 (KJ scaled) + lightx2v 4-step distill LoRA via
          ComfyUI-WanVideoWrapper. Animates the illustration produced by `image`
          ("living illustration" workflow). Default 33 frames @16 fps ≈ 2 s.

Graphs follow node conventions of a pipeline already working on this machine;
model files are mounted read-only, outputs go to a scratch directory.

  python3 bench_comfy.py --stage image --comfy-dir DIR --work DIR --out results/image
  python3 bench_comfy.py --stage video --comfy-dir DIR --work DIR --out results/image
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

IMAGE_PROMPT = ("Turn this rough sketch into a gentle hand-painted watercolor picture-book illustration "
                "for small children: a calm pond with a friendly green frog sitting on a lily pad, reeds "
                "on the bank, soft morning light, simple shapes, warm pastel colors, no text.")
VIDEO_PROMPT = ("gentle picture-book animation: the frog slowly blinks and breathes, reeds sway in a light "
                "breeze, small ripples move across the pond, calm, smooth motion, static camera")
VIDEO_NEG = ("bright tones, overexposed, static, blurred details, subtitles, worst quality, low quality, "
             "JPEG artifacts, deformed, text on screen, fast motion")


def http(api: str, path: str, data: dict | None = None, timeout: float = 30):
    req = urllib.request.Request(api + path, data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def draw_sketch(path: str, w: int = 1024, h: int = 1024) -> None:
    """Deterministic flat-colour layout sketch (no external assets)."""
    from PIL import Image, ImageDraw  # available in the ComfyUI image; host fallback below
    im = Image.new("RGB", (w, h), (235, 240, 225))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, int(h * 0.38)], fill=(200, 225, 245))                 # sky
    d.ellipse([int(w * .08), int(h * .40), int(w * .92), int(h * .92)], fill=(90, 150, 200))  # pond
    d.ellipse([int(w * .35), int(h * .58), int(w * .65), int(h * .72)], fill=(70, 150, 70))   # lily pad
    d.ellipse([int(w * .43), int(h * .50), int(w * .57), int(h * .63)], fill=(110, 190, 80))  # frog body
    for ex in (.46, .54):
        d.ellipse([int(w * (ex - .02)), int(h * .48), int(w * (ex + .02)), int(h * .52)], fill="white")
        d.ellipse([int(w * (ex - .008)), int(h * .49), int(w * (ex + .008)), int(h * .51)], fill="black")
    for x in range(int(w * .05), int(w * .30), 28):                              # reeds
        d.line([x, int(h * .75), x + 10, int(h * .30)], fill=(60, 110, 50), width=8)
    im.save(path)


def image_graph(img: str, seed: int, w: int, h: int, prefix: str) -> dict:
    return {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_edit_2511_fp8mixed.safetensors", "weight_dtype": "default"}},
        "lora": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["unet", 0], "lora_name": "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors", "strength_model": 1.0}},
        "ms": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["lora", 0], "shift": 3.1}},
        "cn": {"class_type": "CFGNorm", "inputs": {"model": ["ms", 0], "strength": 1.0}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_2.5_vl_7b_fp8_scaled.safetensors", "type": "qwen_image", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
        "img": {"class_type": "LoadImage", "inputs": {"image": img}},
        "pos0": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["clip", 0], "vae": ["vae", 0], "image1": ["img", 0], "prompt": IMAGE_PROMPT}},
        "neg0": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["clip", 0], "vae": ["vae", 0], "image1": ["img", 0], "prompt": ""}},
        "pos": {"class_type": "FluxKontextMultiReferenceLatentMethod", "inputs": {"conditioning": ["pos0", 0], "reference_latents_method": "index_timestep_zero"}},
        "neg": {"class_type": "FluxKontextMultiReferenceLatentMethod", "inputs": {"conditioning": ["neg0", 0], "reference_latents_method": "index_timestep_zero"}},
        "lat": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "ks": {"class_type": "KSampler", "inputs": {"model": ["cn", 0], "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["lat", 0],
                                                    "seed": seed, "steps": 4, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["ks", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": prefix}},
    }


def video_graph(img: str, seed: int, w: int, h: int, frames: int, prefix: str) -> dict:
    return {
        "lora": {"class_type": "WanVideoLoraSelect", "inputs": {"lora": "lightx2v_I2V_14B_480p_cfg_step_distill_rank64_bf16.safetensors", "strength": 1.0}},
        "model": {"class_type": "WanVideoModelLoader", "inputs": {"model": "Wan2_1-I2V-14B-480p_fp8_e4m3fn_scaled_KJ.safetensors", "base_precision": "bf16",
                                                                  "quantization": "fp8_e4m3fn_scaled", "load_device": "main_device", "attention_mode": "sdpa", "lora": ["lora", 0]}},
        "vae": {"class_type": "WanVideoVAELoader", "inputs": {"model_name": "Wan2_1_VAE_bf16.safetensors", "precision": "bf16"}},
        "clipv": {"class_type": "CLIPVisionLoader", "inputs": {"clip_name": "clip_vision_h.safetensors"}},
        "img": {"class_type": "LoadImage", "inputs": {"image": img}},
        "rs": {"class_type": "ImageResizeKJv2", "inputs": {"image": ["img", 0], "width": w, "height": h, "upscale_method": "lanczos", "keep_proportion": "crop",
                                                          "pad_color": "0, 0, 0", "crop_position": "center", "divisible_by": 16, "device": "cpu"}},
        "cve": {"class_type": "WanVideoClipVisionEncode", "inputs": {"clip_vision": ["clipv", 0], "image_1": ["rs", 0], "strength_1": 1.0, "strength_2": 1.0,
                                                                     "crop": "center", "combine_embeds": "average", "force_offload": True, "tiles": 0, "ratio": 0.5}},
        "te": {"class_type": "WanVideoTextEncodeCached", "inputs": {"model_name": "umt5-xxl-enc-fp8_e4m3fn.safetensors", "precision": "bf16", "positive_prompt": VIDEO_PROMPT,
                                                                    "negative_prompt": VIDEO_NEG, "quantization": "disabled", "use_disk_cache": False, "device": "gpu"}},
        "i2v": {"class_type": "WanVideoImageToVideoEncode", "inputs": {"width": w, "height": h, "num_frames": frames, "noise_aug_strength": 0.0, "start_latent_strength": 1.0,
                                                                       "end_latent_strength": 1.0, "force_offload": True, "vae": ["vae", 0], "clip_embeds": ["cve", 0],
                                                                       "start_image": ["rs", 0], "fun_or_fl2v_model": False, "tiled_vae": False}},
        "samp": {"class_type": "WanVideoSampler", "inputs": {"model": ["model", 0], "image_embeds": ["i2v", 0], "text_embeds": ["te", 0], "steps": 4, "cfg": 1.0,
                                                             "shift": 5.0, "seed": seed, "force_offload": True, "scheduler": "unipc", "riflex_freq_index": 0}},
        "dec": {"class_type": "WanVideoDecode", "inputs": {"vae": ["vae", 0], "samples": ["samp", 0], "enable_vae_tiling": False,
                                                           "tile_x": 272, "tile_y": 272, "tile_stride_x": 144, "tile_stride_y": 128}},
        "out": {"class_type": "VHS_VideoCombine", "inputs": {"images": ["dec", 0], "frame_rate": 16, "loop_count": 0, "filename_prefix": prefix,
                                                             "format": "video/h264-mp4", "pingpong": False, "save_output": True}},
    }


def run_prompt(api: str, graph: dict, timeout: float) -> dict:
    try:
        pid = http(api, "/prompt", {"prompt": graph, "client_id": str(uuid.uuid4())})["prompt_id"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode()[:3000]) from e
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = http(api, f"/history/{pid}")
        if pid in h:
            st = h[pid]["status"]
            ts = {m[0]: m[1].get("timestamp") for m in st.get("messages", []) if isinstance(m, list) and len(m) == 2}
            exec_s = None
            if ts.get("execution_start") and (ts.get("execution_success") or ts.get("execution_error")):
                exec_s = round(((ts.get("execution_success") or ts.get("execution_error")) - ts["execution_start"]) / 1000, 2)
            return {"status": st.get("status_str"), "exec_seconds": exec_s, "client_seconds": round(time.time() - t0, 2),
                    "error": None if st.get("status_str") == "success" else json.dumps(st.get("messages"))[-2000:]}
        time.sleep(1)
    return {"status": "timeout", "client_seconds": timeout}


def start_comfy(a, run_dir: str) -> str:
    vg = subprocess.run(["getent", "group", "video"], capture_output=True, text=True).stdout.split(":")[2]
    rg = subprocess.run(["getent", "group", "render"], capture_output=True, text=True).stdout.split(":")[2]
    name = f"alw-bench-comfy-{os.getpid()}"
    cmd = ["docker", "run", "-d", "--rm", "--name", name, "--device", "/dev/kfd", "--device", "/dev/dri",
           "--group-add", vg, "--group-add", rg, "--security-opt", "seccomp=unconfined",
           "-p", f"127.0.0.1:{a.port}:8188", "-e", "TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1",
           "-v", f"{a.comfy_dir}:/comfy:ro", "-v", f"{run_dir}:/run_io", "-w", "/comfy", a.image,
           "python", "main.py", "--listen", "0.0.0.0", "--use-pytorch-cross-attention", "--preview-method", "none",
           "--output-directory", "/run_io/output", "--input-directory", "/run_io/input",
           "--temp-directory", "/run_io/temp", "--user-directory", "/run_io/user", "--disable-auto-launch"]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    return name


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["image", "video"], required=True)
    ap.add_argument("--comfy-dir", required=True, help="existing ComfyUI checkout with models/ and custom_nodes/")
    ap.add_argument("--work", required=True, help="scratch dir for inputs/outputs (not committed)")
    ap.add_argument("--out", required=True, help="results dir")
    ap.add_argument("--image", default=os.environ.get("COMFY_IMAGE"), required=not os.environ.get("COMFY_IMAGE"))
    ap.add_argument("--port", type=int, default=18188)
    ap.add_argument("--warm-runs", type=int, default=3)
    ap.add_argument("--width", type=int, default=0)
    ap.add_argument("--height", type=int, default=0)
    ap.add_argument("--frames", type=int, default=33)
    a = ap.parse_args()

    run_dir = os.path.join(os.path.abspath(a.work), "comfy_run")
    for sub in ("input", "output", "temp", "user"):
        os.makedirs(os.path.join(run_dir, sub), exist_ok=True)
    os.makedirs(a.out, exist_ok=True)
    api = f"http://127.0.0.1:{a.port}"

    if a.stage == "image":
        draw_sketch(os.path.join(run_dir, "input", "pond_sketch.png"))
    else:
        src = sorted(f for f in os.listdir(os.path.join(run_dir, "output")) if f.startswith("alw_image_s1_"))
        if not src:
            print("run --stage image first (needs its output as the start frame)", file=sys.stderr)
            return 2
        shutil.copy(os.path.join(run_dir, "output", src[0]), os.path.join(run_dir, "input", "pond_illustration.png"))

    name = start_comfy(a, run_dir)
    t_start = time.time()
    try:
        while True:
            try:
                http(api, "/system_stats", timeout=5)
                break
            except Exception:
                if time.time() - t_start > 300:
                    raise TimeoutError("ComfyUI did not start")
                time.sleep(2)
        startup_s = round(time.time() - t_start, 1)
        stats = http(api, "/system_stats")
        runs = []
        if a.stage == "image":
            w, h = a.width or 1024, a.height or 1024
            for i, seed in enumerate(range(1, a.warm_runs + 2)):
                r = run_prompt(api, image_graph("pond_sketch.png", seed, w, h, f"alw_image_s{seed}"), 1800)
                r.update({"seed": seed, "cold": i == 0, "width": w, "height": h, "steps": 4})
                runs.append(r)
                print(json.dumps(r), file=sys.stderr)
        else:
            w, h = a.width or 832, a.height or 480
            for i, seed in enumerate(range(1, a.warm_runs + 2)):
                r = run_prompt(api, video_graph("pond_illustration.png", seed, w, h, a.frames, f"alw_video_s{seed}"), 3600)
                r.update({"seed": seed, "cold": i == 0, "width": w, "height": h, "frames": a.frames, "fps": 16, "steps": 4})
                runs.append(r)
                print(json.dumps(r), file=sys.stderr)
        logs = subprocess.run(["docker", "logs", name], capture_output=True, text=True)
        log_txt = (logs.stdout + logs.stderr)
    finally:
        subprocess.run(["docker", "stop", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    warm = [r["exec_seconds"] for r in runs if not r["cold"] and r["status"] == "success" and r["exec_seconds"]]
    summary = {
        "stage": a.stage,
        "comfyui_startup_seconds": startup_s,
        "system": {k: stats.get("system", {}).get(k) for k in ("os", "python_version", "pytorch_version", "comfyui_version")},
        "device": [{k: d.get(k) for k in ("name", "type", "vram_total")} for d in stats.get("devices", [])],
        "runs": runs,
        "warm_mean_seconds": round(sum(warm) / len(warm), 2) if warm else None,
    }
    with open(os.path.join(a.out, f"{a.stage}.json"), "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    with open(os.path.join(a.out, f"{a.stage}.comfy.log"), "w") as f:
        f.write("\n".join(l for l in log_txt.splitlines() if "it/s" not in l and "s/it" not in l)[-20000:])
    return 0 if all(r["status"] == "success" for r in runs) else 1


if __name__ == "__main__":
    sys.exit(main())
