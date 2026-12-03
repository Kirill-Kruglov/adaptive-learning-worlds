#!/usr/bin/env python3
"""Validate a platform's benchmark results before committing them.

Checks (exit 1 on any failure):
  1. Privacy: no file under results/ contains the local home path, user name,
     host name, e-mail addresses or token-like strings (hf_..., sk-..., ghp_...).
  2. Schema: every *.measure.json has command/exit_code/wall_seconds/measured.
  3. Sanity: llama-bench / llama-server JSON parse and report positive throughput;
     media JSON reports successful runs.
  4. Scripts: every *.py under common/ and the platform's scripts/ compiles and every
     *.sh passes `bash -n`.

Usage: check_results.py research/infrastructure/platforms/<platform>
"""
from __future__ import annotations

import getpass
import glob
import json
import os
import re
import socket
import subprocess
import sys

TOKEN_RE = re.compile(r"\b(hf_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16})\b")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TEXT_EXT = (".json", ".md", ".txt", ".log", ".csv")


def main() -> int:
    plat = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    common = os.path.dirname(os.path.abspath(__file__))
    errors: list[str] = []
    home = os.path.expanduser("~")
    user = getpass.getuser()
    host = socket.gethostname()
    forbidden = [x for x in {home, f"/home/{user}", host} if x and len(x) > 3]

    files = [f for f in glob.glob(os.path.join(plat, "results", "**", "*"), recursive=True)
             if os.path.isfile(f) and f.endswith(TEXT_EXT)]
    files += glob.glob(os.path.join(plat, "*.md"))
    for f in files:
        txt = open(f, errors="replace").read()
        rel = os.path.relpath(f, plat)
        for bad in forbidden:
            if bad in txt:
                errors.append(f"privacy: {rel} contains a local identifier ({'home path' if bad.startswith('/') else 'host/user name'})")
        if TOKEN_RE.search(txt):
            errors.append(f"privacy: {rel} contains a token-like string")
        for m in EMAIL_RE.findall(txt):
            if not m.endswith(("anthropic.com", "example.com", "noreply.github.com")):
                errors.append(f"privacy: {rel} contains an e-mail-like string")
                break

    for f in glob.glob(os.path.join(plat, "results", "**", "*.measure.json"), recursive=True):
        rel = os.path.relpath(f, plat)
        try:
            d = json.load(open(f))
        except json.JSONDecodeError as e:
            errors.append(f"schema: {rel}: {e}")
            continue
        for k in ("command", "exit_code", "wall_seconds", "measured", "started_utc"):
            if k not in d:
                errors.append(f"schema: {rel} missing '{k}'")
        if d.get("exit_code") not in (0, None) and not d.get("expected_failure"):
            errors.append(f"result: {rel} exit_code={d.get('exit_code')} (set expected_failure with a reason if intentional)")

    for f in glob.glob(os.path.join(plat, "results", "llm", "*.json")):
        if f.endswith(".measure.json"):
            continue
        rel = os.path.relpath(f, plat)
        try:
            d = json.load(open(f))
        except json.JSONDecodeError as e:
            errors.append(f"llm: {rel}: {e}")
            continue
        rows = d if isinstance(d, list) else d.get("results", [])
        if not rows:
            errors.append(f"llm: {rel} has no rows")
        for r in rows:
            v = r.get("avg_ts", r.get("tg_tps_mean"))
            if not v or v <= 0:
                errors.append(f"llm: {rel} non-positive throughput")

    for f in glob.glob(os.path.join(plat, "results", "image", "*.json")):
        if f.endswith(".measure.json"):
            continue
        d = json.load(open(f))
        bad = [r for r in d.get("runs", []) if r.get("status") != "success"]
        if bad and not d.get("expected_failure"):
            errors.append(f"media: {os.path.relpath(f, plat)} has {len(bad)} failed runs")

    scripts = sorted(set(glob.glob(os.path.join(common, "*.py")) + glob.glob(os.path.join(plat, "scripts", "*.py"))))
    for f in scripts:
        try:
            compile(open(f).read(), f, "exec")
        except SyntaxError as e:
            errors.append(f"script: {os.path.relpath(f, plat)}:{e.lineno}: {e.msg}")
    for f in sorted(set(glob.glob(os.path.join(common, "*.sh")) + glob.glob(os.path.join(plat, "scripts", "*.sh")))):
        r = subprocess.run(["bash", "-n", f], capture_output=True, text=True)
        if r.returncode:
            errors.append(f"script: bash -n {os.path.relpath(f, plat)}: {r.stderr.strip()}")

    print(f"checked {len(files)} result files, {len(scripts)} python scripts")
    for e in errors:
        print("FAIL", e)
    print("OK" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
