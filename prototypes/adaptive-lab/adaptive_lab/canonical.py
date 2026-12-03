"""Canonical JSON and content hashes, so identical inputs always give identical ids and traces."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def dumps(obj: Any) -> str:
    """Deterministic, human-diffable JSON (sorted keys, 2-space indent, UTF-8, trailing newline)."""
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def compact(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(obj: Any, length: int = 12) -> str:
    return hashlib.sha256(compact(obj).encode("utf-8")).hexdigest()[:length]


def load(path: str | Path) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write(path: str | Path, obj: Any) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(dumps(obj))
