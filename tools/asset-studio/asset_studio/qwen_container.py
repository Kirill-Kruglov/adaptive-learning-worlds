"""Run a single authorized Qwen speech job with the existing offline image."""

import json
import time
from importlib.metadata import version
from pathlib import Path

import soundfile
import torch
from qwen_tts import Qwen3TTSModel


def main():
    root = Path("/io")
    job = json.loads((root / "job.json").read_text())
    started = time.monotonic()
    torch.manual_seed(job["seed"])
    torch.cuda.reset_peak_memory_stats()
    model = Qwen3TTSModel.from_pretrained(job["snapshot"], device_map="cuda:0",
                                         dtype=torch.bfloat16, attn_implementation="sdpa")
    model_ready = time.monotonic()
    waves, sample_rate = model.generate_voice_clone(
        text=job["prompt"], language=job["language"], ref_audio=str(root / "voice.wav"),
        ref_text=job["transcript"], x_vector_only_mode=False,
    )
    torch.cuda.synchronize()
    soundfile.write(root / "speech.wav", waves[0], sample_rate, subtype="PCM_16")
    info = {"qwen_tts_version": version("qwen-tts"), "torch": torch.__version__,
            "load_seconds": round(model_ready - started, 3),
            "generate_seconds": round(time.monotonic() - model_ready, 3),
            "peak_torch_allocated_bytes": torch.cuda.max_memory_allocated()}
    (root / "metrics.json").write_text(json.dumps(info))


if __name__ == "__main__":
    main()
