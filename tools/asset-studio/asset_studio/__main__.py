"""Local authoring CLI. Calls use the same API as the desktop UI."""

import argparse
import base64
import json
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

from .api import Server
from .storage import LocalStorage, canonical
from .worker import Studio, TERMINAL


def call(origin, path, body=None, binary=False):
    parsed = urlsplit(origin)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.path not in {"", "/"}:
        raise ValueError("CLI URL must be an HTTP loopback origin on 127.0.0.1")
    address = origin.rstrip("/") + "/v1/" + path
    request = Request(address, canonical(body) if body is not None else None, {"Content-Type": "application/json"})
    with build_opener(ProxyHandler({})).open(request, timeout=30) as response:
        raw = response.read()
        return raw if binary else json.loads(raw)


def wait_for(origin, jid, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = call(origin, "jobs/" + jid)
        if result["status"] in TERMINAL:
            return result
        time.sleep(.2)
    raise TimeoutError("Wait timed out. Query the durable job ID or cancel it.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8250")
    sub = parser.add_subparsers(dest="cmd", required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--root", type=Path, default=Path(".studio"))
    serve.add_argument("--port", type=int, default=8250)
    serve.add_argument("--origin", action="append", default=[], help="Explicit local authoring UI origin")
    serve.add_argument("--unified", action="store_true", help="Use the authoritative project registry")
    sub.add_parser("capabilities")
    upload = sub.add_parser("import")
    upload.add_argument("file", type=Path)
    upload.add_argument("--media", required=True)
    upload.add_argument("--license", required=True)
    upload.add_argument("--source", required=True)
    upload.add_argument("--restricted-voice", action="store_true")
    for action in ("profile", "submit"):
        command = sub.add_parser(action)
        command.add_argument("file", type=Path)
    for action in ("status", "cancel", "wait", "revision"):
        command = sub.add_parser(action)
        command.add_argument("id")
        if action == "wait":
            command.add_argument("--timeout", type=float, default=900)
    review = sub.add_parser("review")
    review.add_argument("id")
    review.add_argument("decision", choices=["approved", "rejected", "withdrawn"])
    review.add_argument("--reviewer", required=True)
    review.add_argument("--note", required=True)
    export = sub.add_parser("export")
    export.add_argument("ids", nargs="+")
    export.add_argument("--out", type=Path, required=True)
    author = sub.add_parser("author", help="Call the same project routes as the GUI")
    author.add_argument("path")
    author.add_argument("--json", type=Path)
    author.add_argument("--out", type=Path)
    author.add_argument("--package", type=Path, help="POST a portable ZIP to packages/import")
    args = parser.parse_args()
    try:
        if args.cmd == "serve":
            # A single live worker owns queue recovery for a given filesystem root (Ubuntu).
            import fcntl
            from .registry import Registry
            from .unified import UnifiedStudio
            root = LocalStorage(args.root).root
            with (root / ".worker.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                storage = Registry(root) if args.unified else LocalStorage(root)
                studio = (UnifiedStudio if args.unified else Studio)(storage)
                try:
                    with Server(args.port, studio, args.origin) as server:
                        print(f"Asset Studio listening on http://127.0.0.1:{server.server_port}", flush=True)
                        server.serve_forever()
                except KeyboardInterrupt:
                    pass
                finally:
                    studio.close()
                    if args.unified:
                        storage.close()
            return 0
        match args.cmd:
            case "capabilities":
                result = call(args.url, "capabilities")
            case "import":
                result = call(args.url, "imports", {
                    "data_base64": base64.b64encode(args.file.read_bytes()).decode(), "media_type": args.media,
                    "access": "restricted-voice" if args.restricted_voice else "public",
                    "rights": {"license": args.license, "source": args.source},
                })
            case "profile" | "submit":
                result = call(args.url, "profiles" if args.cmd == "profile" else "jobs", json.loads(args.file.read_bytes()))
            case "status":
                result = call(args.url, "jobs/" + args.id)
            case "wait":
                result = wait_for(args.url, args.id, args.timeout)
            case "revision":
                result = call(args.url, "revisions/" + args.id)
            case "cancel":
                result = call(args.url, "jobs/" + args.id + "/cancel", {})
            case "review":
                result = call(args.url, "revisions/" + args.id + "/review",
                              {"decision": args.decision, "note": args.note, "reviewer": args.reviewer})
            case "export":
                result = call(args.url, "exports", {"revision_ids": args.ids})
                with args.out.open("xb") as target:
                    target.write(call(args.url, "exports/" + result["export_id"] + "/download", binary=True))
            case "author":
                from .portable import LIMIT
                body = json.loads(args.json.read_bytes()) if args.json else None
                if args.package:
                    if args.path.strip("/") != "packages/import" or args.json or args.package.stat().st_size > LIMIT + 1024 * 1024:
                        raise ValueError("Provide a bounded ZIP to author packages/import --package FILE")
                    body = {"data_base64": base64.b64encode(args.package.read_bytes()).decode()}
                result = call(args.url, "authoring/" + args.path.strip("/"), body, binary=bool(args.out))
                if args.out:
                    with args.out.open("xb") as target:
                        target.write(result)
                    result = {"saved": str(args.out)}
        sys.stdout.buffer.write(canonical(result))
        return int(isinstance(result, dict) and result.get("status") in {"failed", "cancelled"})
    except HTTPError as error:
        print(error.read().decode(errors="replace"), file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
