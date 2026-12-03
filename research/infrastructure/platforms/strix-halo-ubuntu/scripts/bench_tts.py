#!/usr/bin/env python3
"""Speech synthesis + recognition benchmark. Runs INSIDE an existing PyTorch-ROCm image ($TTS_IMAGE).

  TTS : Qwen3-TTS-12Hz-1.7B-Base (bf16, ROCm GPU), ICL voice-clone mode.
        Reference voice = the public demo clip shipped inside the f5-tts package
        (basic_ref_en.wav, transcript known). No personal or third-party voice data.
  ASR : faster-whisper large-v3-turbo (CTranslate2, CPU int8 — CTranslate2 has no ROCm backend)
        and HF transformers whisper-small on the ROCm GPU.
        ASR of the synthesized audio gives a round-trip intelligibility proxy (WER/CER).

Metrics: load time, synthesis wall time, audio duration, real-time factor
(RTF = processing time / audio duration; < 1 is faster than real time), WER/CER.

Invoked by bench_tts.sh:
  /venv/qwen/bin/python /s/bench_tts.py /out
"""
import glob
import json
import os
import re
import sys
import time

import numpy as np
import soundfile as sf
import torch

OUT = sys.argv[1] if len(sys.argv) > 1 else "/out"
os.makedirs(OUT, exist_ok=True)
REF = glob.glob("/venv/f5/lib/python3.12/site-packages/f5_tts/infer/examples/basic/basic_ref_en.wav")[0]
REF_TEXT = "Some call me nature, others call me mother nature."

# Original short narration lines in the style of the pond prototype.
LINES = [
    ("English", "en", "Look, a little frog is sitting on the lily pad. Can you tap it to hear it sing?"),
    ("English", "en", "When the sun goes down, the pond gets darker and the frogs begin their evening song. "
                      "Which animals do you think are still awake?"),
    ("Russian", "ru", "Смотри, маленькая лягушка сидит на листе кувшинки. Нажми на неё, и она запоёт."),
    ("Russian", "ru", "Когда солнце садится, в пруду становится темнее, и лягушки начинают вечернюю песню."),
]


def snapshot(repo: str) -> str:
    # HF hub cache, or a faster-whisper download_root (/hf/whisper) using the same layout
    for root in ("/hf/hub", "/hf/whisper"):
        hit = glob.glob(f"{root}/models--{repo.replace('/', '--')}/snapshots/*")
        if hit:
            return hit[0]
    raise FileNotFoundError(f"{repo} not found under /hf/hub or /hf/whisper")


def save():
    with open(os.path.join(OUT, "tts_asr.json"), "w") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
        f.write("\n")


def norm(s: str) -> list[str]:
    s = s.lower().replace("ё", "е")
    return re.sub(r"[^\w\s]", " ", s).split()


def edit_distance(a, b) -> int:
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[-1]


def wer(ref: str, hyp: str) -> float:
    r, h = norm(ref), norm(hyp)
    return round(edit_distance(r, h) / max(1, len(r)), 3)


def cer(ref: str, hyp: str) -> float:
    r, h = " ".join(norm(ref)), " ".join(norm(hyp))
    return round(edit_distance(r, h) / max(1, len(r)), 3)


def sync():
    if torch.cuda.is_available():
        torch.cuda.synchronize()


res = {"device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
       "torch": torch.__version__, "hip": torch.version.hip, "tts": [], "asr": []}

# ---------------- TTS ----------------
from qwen_tts import Qwen3TTSModel  # noqa: E402

torch.cuda.reset_peak_memory_stats()
t0 = time.time()
tts = Qwen3TTSModel.from_pretrained(snapshot("Qwen/Qwen3-TTS-12Hz-1.7B-Base"), device_map="cuda:0",
                                    dtype=torch.bfloat16, attn_implementation="sdpa")
sync()
res["tts_model"] = "Qwen3-TTS-12Hz-1.7B-Base (bf16)"
res["tts_load_seconds"] = round(time.time() - t0, 2)
t0 = time.time()
prompt = tts.create_voice_clone_prompt(ref_audio=REF, ref_text=REF_TEXT, x_vector_only_mode=False)
sync()
res["tts_prompt_seconds"] = round(time.time() - t0, 2)

# warm-up (excluded)
tts.generate_voice_clone(text="Hello.", language="English", voice_clone_prompt=prompt)
for i, (lang, code, text) in enumerate(LINES):
    for take in range(2):
        torch.manual_seed(take)
        sync(); t0 = time.time()
        wavs, sr = tts.generate_voice_clone(text=text, language=lang, voice_clone_prompt=prompt)
        sync(); dt = time.time() - t0
        y = np.asarray(wavs[0], dtype=np.float32)
        dur = len(y) / sr
        path = os.path.join(OUT, f"tts_{i}_{code}_t{take}.wav")
        sf.write(path, y, sr)
        res["tts"].append({"line": i, "lang": code, "take": take, "chars": len(text), "seconds": round(dt, 2),
                           "audio_seconds": round(dur, 2), "rtf": round(dt / dur, 3), "sample_rate": sr,
                           "file": os.path.basename(path)})
        print(json.dumps(res["tts"][-1]), flush=True)
res["tts_peak_torch_gib"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)
save()
del tts
torch.cuda.empty_cache()

# ---------------- ASR ----------------
texts = {i: t for i, (_, _, t) in enumerate(LINES)}
files = [(r["line"], r["lang"], os.path.join(OUT, r["file"]), r["audio_seconds"]) for r in res["tts"]]

from faster_whisper import WhisperModel  # noqa: E402
import librosa  # noqa: E402


def load16k(path):
    # Decode ourselves: faster-whisper 1.2.1's PyAV decoder calls av.open(metadata_errors=...),
    # which the PyAV version in this image rejects (TypeError) -> pass float32 16 kHz arrays.
    y, sr = sf.read(path, dtype="float32")
    return librosa.resample(y, orig_sr=sr, target_sr=16000) if sr != 16000 else y


t0 = time.time()
fw = WhisperModel(snapshot("mobiuslabsgmbh/faster-whisper-large-v3-turbo"), device="cpu",
                  compute_type="int8", cpu_threads=16)
load = round(time.time() - t0, 2)
for line, lang, path, dur in files:
    t0 = time.time()
    segs, _ = fw.transcribe(load16k(path), language=lang, beam_size=5)
    hyp = " ".join(s.text for s in segs).strip()
    dt = time.time() - t0
    res["asr"].append({"engine": "faster-whisper large-v3-turbo cpu-int8 16 threads", "load_seconds": load,
                       "line": line, "lang": lang, "seconds": round(dt, 2), "rtf": round(dt / dur, 3),
                       "wer": wer(texts[line], hyp), "cer": cer(texts[line], hyp), "hypothesis": hyp})
    print(json.dumps(res["asr"][-1], ensure_ascii=False), flush=True)
save()
del fw

ws = snapshot("openai/whisper-small")
if not glob.glob(os.path.join(ws, "*.safetensors")) + glob.glob(os.path.join(ws, "pytorch_model.bin")):
    # Inventory finding: the local cache entry has config/tokenizer files only, no weights.
    res["asr_gpu_skipped"] = "openai/whisper-small cache has no weight files (would require a download)"
    print(res["asr_gpu_skipped"], flush=True)
else:
    from transformers import pipeline  # noqa: E402

    t0 = time.time()
    asr = pipeline("automatic-speech-recognition", model=snapshot("openai/whisper-small"),
                   torch_dtype=torch.float16, device="cuda:0")
    sync()
    load = round(time.time() - t0, 2)
    asr({"raw": load16k(files[0][2]), "sampling_rate": 16000}, generate_kwargs={"language": files[0][1]})  # warm-up
    for line, lang, path, dur in files:
        sync(); t0 = time.time()
        hyp = asr({"raw": load16k(path), "sampling_rate": 16000},
                  generate_kwargs={"language": lang, "task": "transcribe"})["text"].strip()
        sync(); dt = time.time() - t0
        res["asr"].append({"engine": "transformers whisper-small fp16 rocm-gpu", "load_seconds": load,
                           "line": line, "lang": lang, "seconds": round(dt, 2), "rtf": round(dt / dur, 3),
                           "wer": wer(texts[line], hyp), "cer": cer(texts[line], hyp), "hypothesis": hyp})
        print(json.dumps(res["asr"][-1], ensure_ascii=False), flush=True)

save()
