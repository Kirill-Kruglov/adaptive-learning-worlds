#!/usr/bin/env python3
"""Benchmark an already-running llama.cpp server via its native /completion API.

Platform-neutral (stdlib only) so the same client works against the ROCm
server on Linux and a CUDA/Vulkan server on Windows. It is used for models
that the local `llama-bench` build cannot load, and to cross-check llama-bench.

For each prompt length P it sends a deterministic synthetic prompt of ~P
tokens with cache_prompt=false, generates N tokens with greedy sampling and
ignore_eos, and records the server-reported timings:
  prompt_per_second    -> prompt processing (pp) throughput
  predicted_per_second -> token generation (tg) throughput

Usage:
  llama_server_bench.py --url http://127.0.0.1:18080 --out result.json \
      [--prompt-tokens 512,4096] [--gen-tokens 128] [--reps 3]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request

# Neutral filler text; repeated and trimmed to the requested token count.
FILLER = (
    "A small pond holds frogs, fish, reeds and insects. In the morning the water is cool, "
    "at noon the sun warms the surface and in the evening the frogs begin to sing. "
)


def post(url: str, payload: dict, timeout: float = 900) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def get(url: str, timeout: float = 10) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read())


def wait_ready(base: str, timeout: float) -> None:
    t_end = time.time() + timeout
    while time.time() < t_end:
        try:
            if get(base + "/health").get("status") == "ok":
                return
        except (urllib.error.URLError, ConnectionError, OSError, json.JSONDecodeError):
            pass
        time.sleep(2)
    raise TimeoutError(f"server at {base} not ready after {timeout}s")


def make_prompt(base: str, n_tokens: int) -> list[int]:
    toks = post(base + "/tokenize", {"content": FILLER * (n_tokens // 30 + 2)})["tokens"]
    return toks[:n_tokens]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--prompt-tokens", default="512,4096")
    ap.add_argument("--gen-tokens", type=int, default=128)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--ready-timeout", type=float, default=600)
    a = ap.parse_args()
    base = a.url.rstrip("/")

    wait_ready(base, a.ready_timeout)
    props = {}
    try:
        p = get(base + "/props")
        props = {k: p.get(k) for k in ("build_info", "model_path", "n_ctx")}
        props["n_ctx"] = p.get("default_generation_settings", {}).get("n_ctx", props.get("n_ctx"))
    except Exception:
        pass

    # Warm-up (excluded): loads kernels / first-touch pages.
    post(base + "/completion", {"prompt": make_prompt(base, 64), "n_predict": 8,
                                "temperature": 0, "cache_prompt": False})

    rows = []
    for n_prompt in [int(x) for x in a.prompt_tokens.split(",")]:
        prompt = make_prompt(base, n_prompt)
        pp, tg = [], []
        for _ in range(a.reps):
            r = post(base + "/completion", {
                "prompt": prompt, "n_predict": a.gen_tokens, "temperature": 0,
                "ignore_eos": True, "cache_prompt": False})
            t = r["timings"]
            pp.append(t["prompt_per_second"])
            tg.append(t["predicted_per_second"])
        rows.append({
            "prompt_tokens": len(prompt), "gen_tokens": a.gen_tokens, "reps": a.reps,
            "pp_tps_mean": round(statistics.mean(pp), 2),
            "pp_tps_stdev": round(statistics.stdev(pp), 2) if len(pp) > 1 else 0.0,
            "tg_tps_mean": round(statistics.mean(tg), 2),
            "tg_tps_stdev": round(statistics.stdev(tg), 2) if len(tg) > 1 else 0.0,
        })
        print(json.dumps(rows[-1]), file=sys.stderr)

    with open(a.out, "w") as f:
        json.dump({"method": "llama-server /completion timings", "server": props, "results": rows}, f, indent=2)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
