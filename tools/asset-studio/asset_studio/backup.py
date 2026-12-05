"""Explicit private workstation backups, independent of portable exports."""

import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path

from .storage import canonical, digest

SCHEMA = "alw.asset-studio.backup.v1"
PATH = re.compile(r"(?:registry[.]sqlite3|(?:blobs|private-blobs)/[0-9a-f]{64}|restricted-profiles/voice[.][a-z0-9._-]+[.]json)")
LIMIT = 100_000


def stream_hash(stream, sink=None):
    hash_value = hashlib.sha256()
    size = 0
    while block := stream.read(1024 * 1024):
        hash_value.update(block)
        size += len(block)
        if sink:
            sink.write(block)
    return {"sha256": hash_value.hexdigest(), "bytes": size}


def file_patterns(root):
    candidates = [root / "registry.sqlite3"]
    for directory in ("blobs", "private-blobs", "restricted-profiles"):
        target = root / directory
        if target.is_symlink():
            raise ValueError("Refusing symlinked storage directory")
        if target.is_dir():
            candidates.extend(target.iterdir())
    for path in sorted(candidates):
        if not path.is_file() or path.is_symlink() or not PATH.fullmatch(path.relative_to(root).as_posix()):
            raise ValueError("Unexpected file in registry storage")
        yield path


def backup(root, destination, include_restricted=False):
    root, destination = root.resolve(), destination.resolve()
    if root in destination.parents or not root.is_dir() or root.stat().st_mode & 0o077:
        raise ValueError("Keep the backup outside the private Studio root")
    with (root / ".worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        paths = list(file_patterns(root))
        contains_private = any(p.parent.name in {"private-blobs", "restricted-profiles"} for p in paths)
        if contains_private and not include_restricted:
            raise ValueError("This registry has private voice data. Use --include-restricted for a private local backup or portable export for transfers.")
        with tempfile.NamedTemporaryFile(dir=destination.parent) as staged:
            with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_STORED) as archive:
                entries = {}
                for path in paths:
                    name = path.relative_to(root).as_posix()
                    with path.open("rb") as source, archive.open(name, "w", force_zip64=True) as sink:
                        entries[name] = stream_hash(source, sink)
                manifest = canonical({"schema": SCHEMA, "restricted": contains_private, "files": entries})
                archive.writestr("backup.json", manifest)
                archive.writestr("backup.sha256", digest(manifest) + "\n")
            staged.flush()
            os.fsync(staged.fileno())
            os.link(staged.name, destination)
    return destination


def restore(source, destination, include_restricted=False):
    destination = destination.absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Restore requires a fresh destination")
    with zipfile.ZipFile(source) as archive:
        members = archive.infolist()
        names = {z.filename for z in members}
        if len(members) != len(names) or len(members) > LIMIT or any(
                z.flag_bits & 1 or z.compress_type != zipfile.ZIP_STORED for z in members):
            raise ValueError("Duplicate, oversized index, or unsupported backup container")
        control = {"backup.json", "backup.sha256"}
        if not control <= names or archive.getinfo("backup.json").file_size > 16 * 1024 * 1024 or archive.getinfo("backup.sha256").file_size != 65:
            raise ValueError("Missing or oversized backup manifest")
        manifest = archive.read("backup.json")
        if archive.read("backup.sha256") != digest(manifest).encode() + b"\n":
            raise ValueError("Backup manifest checksum mismatch")
        index = json.loads(manifest)
        if index["schema"] != SCHEMA or index["files"].keys() != names - control or "registry.sqlite3" not in names:
            raise ValueError("Unexpected backup schema or payload")
        contains_private = any(n.startswith(("private-blobs/", "restricted-profiles/")) for n in names)
        if index["restricted"] is not contains_private:
            raise ValueError("Backup manifest and payload disagree on restricted content")
        if contains_private and not include_restricted:
            raise ValueError("Use --include-restricted to restore this private local backup")
        if sum(z.file_size for z in members) > shutil.disk_usage(destination.parent).free:
            raise ValueError("Insufficient free space for restore")
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".studio-restore-") as directory:
            staging = Path(directory) / "restored"
            staging.mkdir(mode=0o700)
            for name, descriptor in index["files"].items():
                if not PATH.fullmatch(name) or archive.getinfo(name).file_size != descriptor["bytes"]:
                    raise ValueError("Unexpected backup entry " + name)
                target = staging / name
                target.parent.mkdir(mode=0o700, exist_ok=True)
                with archive.open(name) as stream, os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as sink:
                    got = stream_hash(stream, sink)
                if got != descriptor or name.startswith(("blobs/", "private-blobs/")) and got["sha256"] != target.name:
                    raise ValueError("Backup checksum mismatch: " + name)
            with sqlite3.connect("file:" + str(staging / "registry.sqlite3") + "?mode=ro", uri=True) as connection:
                if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("Restored registry integrity check failed")
                connection.execute("SELECT collection,id,data FROM records LIMIT 1").fetchall()
            if destination.exists() or destination.is_symlink():
                raise FileExistsError("Restore requires a fresh destination")
            staging.rename(destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["backup", "restore"])
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--include-restricted", action="store_true")
    args = parser.parse_args()
    try:
        result = (backup if args.operation == "backup" else restore)(args.source, args.destination, args.include_restricted)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(2, str(error) + "\n")
    print(result)


if __name__ == "__main__":
    main()
