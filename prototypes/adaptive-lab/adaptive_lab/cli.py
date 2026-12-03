"""Command-line interface.

  python3 -m adaptive_lab validate                 # schemas + catalog + fixtures
  python3 -m adaptive_lab replay SCENARIO.json [--out TRACE.json] [--markdown TRACE.md]
  python3 -m adaptive_lab replay-all [--check]     # regenerate (or verify) traces/ from fixtures/scenarios/
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import canonical, catalog, render, schema
from .replay import replay

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "fixtures" / "scenarios"
TRACES = ROOT / "traces"


def cmd_validate(_args) -> int:
    cat = catalog.load()
    problems = []
    for p in sorted(SCENARIOS.glob("*.json")):
        problems += [f"{p.name}: {e}" for e in schema.validate(canonical.load(p), "scenario")]
    print(f"catalog OK: {len(cat.concepts)} concepts, {len(cat.experiences)} experiences, digest {cat.digest}")
    print(f"scenarios: {len(list(SCENARIOS.glob('*.json')))} checked")
    for e in problems:
        print("FAIL", e)
    return 1 if problems else 0


def _replay_to(path: Path, cat) -> tuple[str, str]:
    trace = replay(canonical.load(path), cat)
    return canonical.dumps(trace), render.markdown(trace)


def cmd_replay(args) -> int:
    cat = catalog.load()
    js, md = _replay_to(Path(args.scenario), cat)
    if args.out:
        Path(args.out).write_text(js, encoding="utf-8")
    if args.markdown:
        Path(args.markdown).write_text(md, encoding="utf-8")
    if not args.out and not args.markdown:
        sys.stdout.write(md)
    return 0


def cmd_replay_all(args) -> int:
    cat = catalog.load()
    stale = []
    for p in sorted(SCENARIOS.glob("*.json")):
        js, md = _replay_to(p, cat)
        for suffix, content in ((".trace.json", js), (".trace.md", md)):
            target = TRACES / f"{p.stem}{suffix}"
            if args.check:
                if not target.exists() or target.read_text(encoding="utf-8") != content:
                    stale.append(target.name)
            else:
                TRACES.mkdir(exist_ok=True)
                target.write_text(content, encoding="utf-8")
    if args.check:
        for s in stale:
            print("STALE", s)
        print("traces reproducible" if not stale else f"{len(stale)} trace file(s) differ")
        return 1 if stale else 0
    print(f"wrote traces for {len(list(SCENARIOS.glob('*.json')))} scenarios to {TRACES.relative_to(ROOT)}/")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="adaptive_lab", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate").set_defaults(fn=cmd_validate)
    r = sub.add_parser("replay")
    r.add_argument("scenario")
    r.add_argument("--out")
    r.add_argument("--markdown")
    r.set_defaults(fn=cmd_replay)
    ra = sub.add_parser("replay-all")
    ra.add_argument("--check", action="store_true", help="verify committed traces match a fresh replay")
    ra.set_defaults(fn=cmd_replay_all)
    args = ap.parse_args(argv)
    return args.fn(args)
