"""Benchmark an existing local model with synthetic inputs on CPU or PyTorch CUDA/HIP."""

import argparse
import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def local_model(torch, args, path, device):
    if args.workload == "bert":
        from transformers import BertForMaskedLM, BertTokenizer

        tokenizer = BertTokenizer.from_pretrained(path, local_files_only=True)
        model = BertForMaskedLM.from_pretrained(
            path, local_files_only=True, use_safetensors=True
        ).eval().to(device)
        inputs = tokenizer(
            "A green frog jumps from a [MASK] into the pond.",
            max_length=32, padding="max_length", truncation=True, return_tensors="pt",
        ).to(device)
        return lambda: model(**inputs).logits, 32, "input token slots"

    if args.workload == "alexnet":
        from torchvision.models import alexnet

        model = alexnet(weights=None)
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        model.eval().to(device)
        generator = torch.Generator().manual_seed(4)
        image = torch.rand((1, 3, 224, 224), generator=generator).to(device)
        return lambda: model(image), 1, "images"

    from diffusers import AutoencoderKL, StableDiffusionPipeline

    dtype = torch.float32 if args.device == "cpu" else torch.float16
    vae = AutoencoderKL.from_pretrained(
        args.vae.resolve(), local_files_only=True, use_safetensors=True, torch_dtype=dtype
    )
    pipeline = StableDiffusionPipeline.from_pretrained(
        path, vae=vae, local_files_only=True, use_safetensors=True, torch_dtype=dtype
    ).to(device)
    pipeline.set_progress_bar_config(disable=True)

    def render():
        return pipeline(
            "Watercolor children's book illustration of reeds and a frog beside a pond",
            width=512, height=512, num_inference_steps=20, guidance_scale=7.5,
            generator=torch.Generator(device="cpu").manual_seed(4),
        ).images[0]

    return render, 1, "images"


def host_peak_mib():
    if os.name == "nt":
        try:
            import psutil
        except ImportError:
            return None
        return round(psutil.Process().memory_info().peak_wset / (1024 ** 2), 2)

    import resource
    import sys

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    divisor = 1024 ** 2 if sys.platform == "darwin" else 1024
    return round(peak / divisor, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload", choices=("bert", "alexnet", "diffusion"))
    parser.add_argument("model", type=Path, help="existing local snapshot or AlexNet weight file")
    parser.add_argument("--vae", type=Path, help="existing local VAE snapshot for diffusion")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda", help="cuda also selects HIP on ROCm builds")
    parser.add_argument("--repeats", type=positive_int, default=3)
    parser.add_argument("--iterations", type=positive_int, default=1)
    parser.add_argument("--threads", type=positive_int, default=4)
    args = parser.parse_args()
    path = args.model.resolve()
    valid_model = path.is_file() if args.workload == "alexnet" else path.is_dir()
    if not valid_model:
        parser.error("provide an existing local model path")
    if args.workload == "diffusion" and (args.vae is None or not args.vae.is_dir()):
        parser.error("diffusion requires an existing local VAE snapshot via --vae")

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

    import torch

    torch.set_num_threads(args.threads)
    gpu = args.device == "cuda"
    device = torch.device(args.device)
    if gpu and not torch.cuda.is_available():
        parser.error("this PyTorch installation has no usable CUDA or HIP device")

    def synchronize():
        if gpu:
            torch.cuda.synchronize(device)

    synchronize()
    if gpu:
        torch.cuda.reset_peak_memory_stats(device)
    start = perf_counter()
    run, units_per_iteration, unit = local_model(torch, args, path, device)
    synchronize()
    model_load_s = perf_counter() - start

    with torch.inference_mode():
        start = perf_counter()
        output = run()
        synchronize()
        warmup_s = perf_counter() - start
        if args.workload == "diffusion":
            extrema = output.getextrema()
            if output.size != (512, 512) or not any(lo < hi for lo, hi in extrema):
                raise RuntimeError("expected a non-constant 512×512 image")
        elif not torch.isfinite(output).all().item():
            raise RuntimeError("expected finite logits")
        del output

        elapsed = []
        for _ in range(args.repeats):
            synchronize()
            start = perf_counter()
            for _ in range(args.iterations):
                run()
            synchronize()
            elapsed.append(perf_counter() - start)

    peak_gpu = None
    if gpu:
        peak_gpu = {
            "allocated_mib": round(torch.cuda.max_memory_allocated(device) / (1024 ** 2), 2),
            "reserved_mib": round(torch.cuda.max_memory_reserved(device) / (1024 ** 2), 2),
        }
    print(json.dumps({
        "workload": args.workload,
        "device": torch.cuda.get_device_name(device) if gpu else "cpu",
        "torch": str(torch.__version__),
        "cuda_build": torch.version.cuda,
        "hip_build": torch.version.hip,
        "threads": args.threads,
        "iterations_per_repeat": args.iterations,
        "model_load_s": round(model_load_s, 4),
        "warmup_s": round(warmup_s, 4),
        "repeat_s": [round(value, 4) for value in elapsed],
        "median_s_per_iteration": round(median(elapsed) / args.iterations, 4),
        "median_units_per_s": round(units_per_iteration * args.iterations / median(elapsed), 2),
        "unit": unit,
        "peak_host_working_set_mib": host_peak_mib(),
        "peak_torch_gpu_memory": peak_gpu,
    }, indent=2))


if __name__ == "__main__":
    main()
