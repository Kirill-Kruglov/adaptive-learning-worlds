"""Storage contract and local, content-addressed filesystem implementation."""

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Protocol


def canonical(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def key(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,79}", value):
        raise ValueError("Invalid identifier")
    return value


class Storage(Protocol):
    def put(self, collection: str, name: str, value: dict, *, replace: bool = False): ...
    def get(self, collection: str, name: str) -> dict: ...
    def list(self, collection: str) -> list[dict]: ...
    def blob(self, data: bytes, *, restricted: bool = False) -> str: ...
    def read_blob(self, sha256: str, *, restricted: bool = False) -> bytes: ...


class LocalStorage:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.root.stat().st_mode & 0o077:
            raise ValueError("Studio storage directory must have mode 0700")

    @staticmethod
    def _write(path, data, replace=False):
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            staged = Path(stream.name)
            try:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
                stream.close()
                if replace:
                    os.replace(staged, path)
                else:
                    os.link(staged, path)
            finally:
                staged.unlink(missing_ok=True)

    def put(self, collection, name, value, *, replace=False):
        self._write(self.root / key(collection) / (key(name) + ".json"), canonical(value), replace)

    def get(self, collection, name):
        return json.loads((self.root / key(collection) / (key(name) + ".json")).read_bytes())

    def list(self, collection):
        return [json.loads(path.read_bytes()) for path in sorted((self.root / key(collection)).glob("*.json"))]

    def _blob_path(self, hash_value, restricted):
        if not re.fullmatch(r"[0-9a-f]{64}", hash_value):
            raise ValueError("Invalid SHA-256")
        return self.root / ("private-blobs" if restricted else "blobs") / hash_value

    def blob(self, data, *, restricted=False):
        hash_value = digest(data)
        path = self._blob_path(hash_value, restricted)
        if not path.exists():
            try:
                self._write(path, data)
            except FileExistsError:
                pass
        return hash_value

    def read_blob(self, sha256, *, restricted=False):
        data = self._blob_path(sha256, restricted).read_bytes()
        if digest(data) != sha256:
            raise ValueError("Stored bytes do not match SHA-256")
        return data
