#!/usr/bin/env python3
"""Build a Markdown table from llama-bench / llama_server_bench.py results + measure.py summaries.

Usage: summarize_llm.py results/llm > llm_table.md
"""
import glob
import json
import os
import sys


def fmt(m, s):
    return f"{m:.1f} ± {s:.1f}" if m is not None else "—"


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "."
    print("| Model file | Method | Size GiB | pp512 t/s | tg128 t/s | pp @4k ctx t/s | tg @4k ctx t/s | Peak GPU mem Δ GiB | Avg / max W | Max °C |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for mf in sorted(glob.glob(os.path.join(d, "*.measure.json"))):
        m = json.load(open(mf))
        res_path = mf.replace(".measure.json", ".json")
        label = m.get("label", os.path.basename(mf))
        model, method = label.rsplit(" [", 1) if " [" in label else (label, "?]")
        method = method.rstrip("]")
        meas = m.get("measured", {})
        cols = ["—"] * 4
        size = "—"
        if m.get("exit_code") != 0 or not os.path.exists(res_path):
            cols = ["failed"] * 4
        else:
            r = json.load(open(res_path))
            if isinstance(r, list):  # llama-bench
                size = f"{r[0]['model_size'] / 2**30:.1f}"
                def pick(np_, ng, dep):
                    for x in r:
                        if x["n_prompt"] == np_ and x["n_gen"] == ng and x["n_depth"] == dep:
                            return fmt(x["avg_ts"], x["stddev_ts"])
                    return "—"
                cols = [pick(512, 0, 0), pick(0, 128, 0), pick(512, 0, 4096), pick(0, 128, 4096)]
            else:  # server
                rows = {x["prompt_tokens"]: x for x in r["results"]}
                a, b = rows.get(512), rows.get(4096)
                cols = [fmt(a["pp_tps_mean"], a["pp_tps_stdev"]) if a else "—",
                        fmt(a["tg_tps_mean"], a["tg_tps_stdev"]) if a else "—",
                        (fmt(b["pp_tps_mean"], b["pp_tps_stdev"]) + "†") if b else "—",
                        fmt(b["tg_tps_mean"], b["tg_tps_stdev"]) if b else "—"]
        print(f"| {model} | {method} | {size} | " + " | ".join(cols) +
              f" | {meas.get('gpu_mem_peak_delta_gib', '—')} | {meas.get('power_avg_w', '—')} / {meas.get('power_max_w', '—')}"
              f" | {meas.get('temp_max_c', '—')} |")
    print("\n† server method: throughput of processing a 4096-token prompt from empty context "
          "(llama-bench instead measures 512 new tokens on top of a 4096-token context).")


if __name__ == "__main__":
    main()
