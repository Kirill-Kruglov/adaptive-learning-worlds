"""Optional installed model adapters. Configuration is operator-controlled."""

import json
import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener, Request
from uuid import uuid4

from .media import MAX_MEDIA, Cancelled, run
from .storage import canonical, digest

UNET = "qwen_image_edit_2511_fp8mixed.safetensors"
CLIP = "qwen_2.5_vl_7b_fp8_scaled.safetensors"
VAE = "qwen_image_vae.safetensors"
LORA = "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors"
QWEN = "models--Qwen--Qwen3-TTS-12Hz-1.7B-Base"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def image_graph(filename, prompt, seed, size):
    def node(kind, **inputs):
        return {"class_type": kind, "inputs": inputs}

    return {
        "unet": node("UNETLoader", unet_name=UNET, weight_dtype="default"),
        "lora": node("LoraLoaderModelOnly", model=["unet", 0], lora_name=LORA, strength_model=1.0),
        "ms": node("ModelSamplingAuraFlow", model=["lora", 0], shift=3.1),
        "cfg": node("CFGNorm", model=["ms", 0], strength=1.0),
        "clip": node("CLIPLoader", clip_name=CLIP, type="qwen_image", device="default"),
        "vae": node("VAELoader", vae_name=VAE),
        "image": node("LoadImage", image=filename),
        **{name: node("TextEncodeQwenImageEditPlus", clip=["clip", 0], vae=["vae", 0], image1=["image", 0],
                     prompt=text) for name, text in (("positive", prompt), ("negative", ""))},
        "latent": node("EmptySD3LatentImage", width=size, height=size, batch_size=1),
        "sample": node("KSampler", model=["cfg", 0], positive=["positive", 0], negative=["negative", 0],
                       latent_image=["latent", 0], seed=seed, steps=4, cfg=1.0, sampler_name="euler",
                       scheduler="simple", denoise=1.0),
        "decode": node("VAEDecode", samples=["sample", 0], vae=["vae", 0]),
        "save": node("SaveImage", images=["decode", 0], filename_prefix="asset-studio"),
    }


def comfy_adapter(url):
    from .backends import Adapter, bounded, role
    opener = build_opener(ProxyHandler({}), NoRedirect())
    url = url.rstrip("/")
    split = urlsplit(url)
    local = (split.scheme, split.hostname) == ("http", "127.0.0.1") and not any(
        [split.username, split.path, split.query, split.fragment])

    def http(path, data=None, content_type="application/json", timeout=12):
        request = Request(url + path, data, {"Content-Type": content_type})
        with opener.open(request, timeout=timeout) as response:
            if response.geturl() != url + path:
                raise ValueError("ComfyUI endpoint redirected")
            output = response.read(MAX_MEDIA + 1)
            if len(output) > MAX_MEDIA:
                raise ValueError("ComfyUI response exceeded the local limit")
            return output

    version = None
    why = "Set STUDIO_COMFY_URL to an installed, dedicated loopback ComfyUI endpoint with the Qwen edit graph."
    if local:
        try:
            stats = json.loads(http("/system_stats", timeout=2))
            for kind, key, filename in (("UNETLoader", "unet_name", UNET), ("CLIPLoader", "clip_name", CLIP),
                                        ("VAELoader", "vae_name", VAE), ("LoraLoaderModelOnly", "lora_name", LORA)):
                options = json.loads(http("/object_info/" + kind, timeout=2))
                if filename not in options[kind]["input"]["required"][key][0]:
                    raise ValueError("Missing weight: " + filename)
            version = stats["system"]["comfyui_version"]
            why = ""
        except (OSError, ValueError, KeyError, TypeError) as error:
            why = "Local ComfyUI probe failed: " + str(error)

    def generate(_operation, req):
        from .backends import image_from, png, require_params
        require_params(req.params, ("seed", "size"))
        name = uuid4().hex + ".png"
        boundary = "alw-" + uuid4().hex
        head = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
                "Content-Type: image/png\r\n\r\n").encode()
        body = head + png(image_from(req.refs["image"][0])) + f"\r\n--{boundary}--\r\n".encode()
        image = json.loads(http("/upload/image", body, "multipart/form-data; boundary=" + boundary))["name"]
        seed = int(bounded(req.params, "seed", 17, 0, 2**32 - 1))
        size = int(bounded(req.params, "size", 512, 256, 1024))
        if size % 16:
            raise ValueError("Qwen image dimensions must be multiples of 16")
        style = req.profiles.get("style", {}).get("settings", {}).get("prompt")
        prompt = req.prompt + (" " + style if style else "")
        graph = image_graph(image, prompt, seed, size)
        job = json.loads(http("/prompt", canonical({"prompt": graph})))["prompt_id"]
        req.progress(.2, "ComfyUI generation")
        for _ in range(900):
            if req.cancel.wait(1):
                # Only our queued job is removed. Shared global interrupt is unsafe.
                http("/queue", canonical({"delete": [job]}))
                raise Cancelled
            record = json.loads(http("/history/" + job)).get(job)
            if not record:
                continue
            if record["status"]["status_str"] != "success":
                raise RuntimeError("ComfyUI execution failed: " + str(record["status"].get("messages", []))[-500:])
            output = record["outputs"]["save"]["images"][0]
            data = http("/view?" + urlencode({k: output[k] for k in ("filename", "subfolder", "type")}))
            return data, "image/png", {
                "models": [UNET, CLIP, VAE, LORA], "comfyui": version, "seed": seed,
                "effective_prompt": prompt, "graph_sha256": digest(canonical(image_graph("<reference>", prompt, seed, size))),
                "steps": 4, "size": size, "model_license_review": "pending",
            }
        raise TimeoutError("ComfyUI generation exceeded 15 minutes")

    return Adapter("comfy-qwen-edit", version, {"image-edit": {"image": role(["image/png", "image/jpeg", "image/webp"])}},
                   generate, why)


def qwen_adapter(hf_path):
    from .backends import Adapter, bounded, require_params, role
    hf = Path(hf_path).expanduser().resolve() if hf_path else None
    snapshots = sorted((hf / "hub" / QWEN / "snapshots").glob("*/config.json")) if hf else []
    version = None
    why = "Set STUDIO_QWEN_HF to the existing HF cache and STUDIO_QWEN_IMAGE to an installed engine image."
    docker_image = os.environ.get("STUDIO_QWEN_IMAGE", "tts-rocm:local")
    script = Path(__file__).with_name("qwen_container.py").resolve()
    if snapshots and shutil.which("docker") and Path("/dev/kfd").exists():
        try:
            result = subprocess.run(["docker", "image", "inspect", "--format", "{{.Id}}", docker_image],
                                    capture_output=True, text=True, timeout=8)
            if result.returncode == 0:
                version = result.stdout.strip()
                why = ""
        except (OSError, subprocess.TimeoutExpired):
            why = "The configured local Docker image could not be checked."

    def generate(_operation, req):
        import grp
        require_params(req.params, ("seed",))
        voice = req.profiles["voice"]["settings"]
        seed = int(bounded(req.params, "seed", 17, 0, 2**32 - 1))
        revision = snapshots[-1].parent.name
        config = {"snapshot": "/hf/hub/" + QWEN + "/snapshots/" + revision, "seed": seed,
                  "prompt": req.prompt, "transcript": voice["transcript"], "language": voice.get("language", "English")}
        (req.work / "voice.wav").write_bytes(req.refs["voice"][0])
        (req.work / "job.json").write_bytes(canonical(config))
        name = "alw-studio-tts-" + uuid4().hex
        command = ["docker", "run", "--pull=never", "--rm", "--name", name, "--network", "none",
                   "--device", "/dev/kfd", "--device", "/dev/dri", "--security-opt", "seccomp=unconfined",
                   "--group-add", str(grp.getgrnam("video").gr_gid), "--group-add", str(grp.getgrnam("render").gr_gid),
                   "-e", "HF_HUB_OFFLINE=1", "-e", "TRANSFORMERS_OFFLINE=1", "-e", "MIOPEN_FIND_MODE=FAST",
                   "-v", f"{hf}:/hf:ro", "-v", f"{script}:/studio-qwen.py:ro", "-v", f"{req.work}:/io",
                   version, "/venv/qwen/bin/python", "/studio-qwen.py"]
        req.progress(.2, "Qwen reference conditioning")
        try:
            run(command, req.cancel, timeout=300)
        except (Cancelled, TimeoutError):
            subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=15)
            raise
        details = json.loads((req.work / "metrics.json").read_bytes())
        return (req.work / "speech.wav").read_bytes(), "audio/wav", {
            "model": "Qwen/Qwen3-TTS-12Hz-1.7B-Base", "snapshot": revision, "seed": seed,
            "language": config["language"], "container": version, "model_license": "Apache-2.0", **details,
        }

    return Adapter("qwen-tts", version, {"speech": {"voice": role(["audio/wav"], mode="voice and transcript",
                                                                 access="restricted-voice")}},
                   generate, why)


def external_adapters():
    from .backends import Adapter
    models = os.environ.get("STUDIO_COMFY_MODEL_DIR")
    filename = "Wan2_1-I2V-14B-480p_fp8_e4m3fn_scaled_KJ.safetensors"
    installed = models and any((Path(models) / folder / filename).is_file()
                               for folder in ("diffusion_models", "unet"))
    wan = Adapter("wan-i2v", None, {}, None, "Installed Wan weights detected, but no Wan job adapter is enabled."
                  if installed else "Wan adapter unavailable. Set STUDIO_COMFY_MODEL_DIR for local inventory evidence.")
    return [comfy_adapter(os.environ.get("STUDIO_COMFY_URL", "")), qwen_adapter(os.environ.get("STUDIO_QWEN_HF")), wan]
