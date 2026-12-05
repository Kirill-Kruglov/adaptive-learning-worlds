"""Loopback-only HTTP surface for the authoring UI and CLI."""

import base64
import binascii
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from .media import MAX_MEDIA
from .storage import canonical
from .worker import API, StudioError, object_value


class Server(ThreadingHTTPServer):
    def __init__(self, port, studio, origins=()):
        self.studio = studio
        self.origins = frozenset(origins)
        super().__init__(("127.0.0.1", port), Handler)


class Handler(BaseHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        if self.command == "GET" and code == 200 and self.path.startswith("/v1/jobs/"):
            return
        super().log_request(code, size)

    def _send(self, status, value, media="application/json"):
        raw = canonical(value) if media == "application/json" else value
        self.send_response(status)
        self.send_header("Content-Type", media)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        origin = self.headers.get("Origin")
        if origin in self.server.origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _error(self, status, code, message):
        self._send(status, {"schema": API, "error": {"code": code, "message": message}})

    def _json(self):
        if self.headers.get_content_type() != "application/json":
            raise ValueError("Send application/json")
        length = int(self.headers.get("Content-Length", 0))
        cap = 66 * 1024 * 1024 if self.path == "/v1/authoring/packages/import" else MAX_MEDIA * 4 // 3 + 8192
        if not 1 <= length <= cap:
            raise ValueError("Request exceeds the local limit")
        self.connection.settimeout(15)
        return object_value(json.loads(self.rfile.read(length)), "request")

    def _authorized(self):
        port = self.server.server_port
        if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
            self._error(403, "forbidden_host", "Use the loopback studio origin")
            return False
        origin = self.headers.get("Origin")
        if origin and origin not in self.server.origins and origin not in {
            f"http://127.0.0.1:{port}", f"http://localhost:{port}",
        }:
            self._error(403, "forbidden_origin", "Origin is outside the owner allowlist")
            return False
        return True

    def do_OPTIONS(self):
        if self._authorized():
            self._send(200, {"schema": API})

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def _dispatch(self, method):
        if not self._authorized():
            return
        try:
            path = urlsplit(self.path).path.strip("/").split("/")
            if not path or path[0] != "v1":
                raise FileNotFoundError
            status, data, media = self._route(method, path[1:])
            self._send(status, data, media)
        except FileNotFoundError:
            self._error(404, "not_found", "Resource does not exist")
        except FileExistsError:
            self._error(409, "immutable_conflict", "The ID already exists")
        except StudioError as error:
            status = 409 if error.code == "approval_required" else 422
            self._error(status, error.code, str(error))
        except (ValueError, TypeError, KeyError, IndexError, binascii.Error, TimeoutError) as error:
            self._error(400, "invalid_request", str(error)[:500] or "Invalid request")
        except RuntimeError as error:
            self._error(422, "media_validation_failed", str(error)[:500])

    def _route(self, method, path):
        studio = self.server.studio
        store = studio.storage
        media = "application/json"
        if path[:1] == ["authoring"] and hasattr(studio, "registry_id"):
            from .authoring import route
            def read():
                body = self._json()
                if path[-1:] == ["jobs"] and self.headers.get("Idempotency-Key"):
                    body["idempotency_key"] = self.headers["Idempotency-Key"]
                return body
            return route(studio, method, path[1:], read)
        if method == "GET":
            match path:
                case ["capabilities"]:
                    return 200, studio.capabilities(), media
                case ["revisions"]:
                    return 200, {"items": [studio.describe_revision(r) for r in store.list("revisions")]}, media
                case ["revisions", rid]:
                    return 200, studio.describe_revision(store.get("revisions", rid)), media
                case ["jobs"]:
                    return 200, {"items": store.list("jobs")}, media
                case [("jobs" | "exports") as collection, rid]:
                    return 200, store.get(collection, rid), media
                case ["profiles"]:
                    return 200, {"items": [studio.public_profile(r) for r in store.list("profiles")]}, media
                case ["profiles", pid]:
                    return 200, studio.public_profile(store.get("profiles", pid)), media
                case ["revisions", rid, "reviews"]:
                    store.get("revisions", rid)
                    return 200, {"items": studio.reviews(rid)}, media
                case ["revisions", rid, "media", slot, ("master" | "runtime") as edition]:
                    if hasattr(studio, "edition"):
                        data, kind = studio.edition(store.get("revisions", rid), slot, edition)
                        return 200, data, kind
                    file = store.get("revisions", rid)["slots"].get(slot, {}).get(edition)
                    if not file:
                        raise FileNotFoundError
                    return 200, studio.output_bytes(file["sha256"]), file["media_type"]
                case ["exports", eid, "download"]:
                    export = store.get("exports", eid)
                    if hasattr(studio, "assert_runtime_rights") and export["kind"] == "runtime":
                        for pin in export["manifest"]["pins"]:
                            studio.assert_runtime_rights(pin["revision_id"])
                    return 200, store.read_blob(export["sha256"]), "application/zip"
                case ["media", hash_value]:
                    for revision in store.list("revisions"):
                        for slot in revision["slots"].values():
                            for edition in ("runtime", "master"):
                                file = slot[edition]
                                if file["sha256"] == hash_value:
                                    return 200, studio.output_bytes(hash_value), file["media_type"]
                    raise FileNotFoundError
        else:
            match path:
                case ["imports"]:
                    body = self._json()
                    rights = body.get("rights") or {"license": body.get("license"), "source": body.get("source")}
                    imported = studio.import_media(
                        base64.b64decode(body["data_base64"], validate=True), body["media_type"], rights,
                        body.get("access_class", body.get("access", "public")),
                    )
                    return 201, imported, media
                case ["profiles"]:
                    return 201, studio.create_profile(self._json()), media
                case ["jobs"]:
                    return 202, studio.submit(self._json()), media
                case ["jobs", jid, "cancel"]:
                    self._json()
                    return 202, studio.cancel(jid), media
                case ["revisions", rid, "review"]:
                    return 201, studio.review(rid, self._json()), media
                case ["exports"]:
                    return 201, studio.export(self._json()["revision_ids"]), media
        raise FileNotFoundError
