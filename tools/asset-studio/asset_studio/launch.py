"""Start the two loopback processes for an isolated owner review."""

import argparse
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError

from .__main__ import call


def node24():
    bundled = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node"
    for executable in (os.environ.get("STUDIO_NODE"), shutil.which("node"), str(bundled)):
        if executable and Path(executable).is_file():
            version = subprocess.check_output([executable, "-p", "process.versions.node"], text=True)
            if int(version.split(".")[0]) >= 24:
                return executable
    raise SystemExit("An existing Node 24+ is required; set STUDIO_NODE to its full path.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    fallback = Path.home() / ".local/share/asset-studio-m1"
    preferred = Path("/data/asset-studio")
    default = preferred if (preferred.is_dir() and os.access(preferred, os.W_OK)) else fallback
    parser.add_argument("--root", default=os.environ.get("STUDIO_DATA_ROOT", default), type=Path)
    parser.add_argument("--gui-port", type=int, default=4226)
    parser.add_argument("--worker-port", type=int, default=8251)
    args = parser.parse_args()
    root = args.root.resolve()
    repository = Path(__file__).resolve().parents[3]
    if root == repository or repository in root.parents:
        raise SystemExit("Choose a data root outside the source checkout.")
    if any(port < 1024 or port > 65535 for port in (args.gui_port, args.worker_port)) or args.gui_port == args.worker_port:
        raise SystemExit("Use distinct unprivileged ports.")
    for port in (args.gui_port, args.worker_port):
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                listener.bind(("127.0.0.1", port))
            except OSError as error:
                raise SystemExit(f"Loopback port {port} is unavailable: {error}") from error
    node = node24()
    worker_url = f"http://127.0.0.1:{args.worker_port}"
    print(f"Registry data: {root}", flush=True)
    children = []
    def stop(_signum, _frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    try:
        worker = subprocess.Popen([sys.executable, "-B", "-m", "asset_studio", "serve", "--unified",
                                   "--root", str(root), "--port", str(args.worker_port)], start_new_session=True)
        children.append(worker)
        for _ in range(150):
            if worker.poll() is not None:
                raise SystemExit("The unified worker could not start.")
            try:
                if call(worker_url, "authoring/capabilities")["authority"] == "unified":
                    break
            except URLError:
                time.sleep(.2)
        else:
            raise SystemExit("Timed out waiting for the unified worker.")
        gui = subprocess.Popen([node, str(repository / "prototypes/asset-studio/server.mjs"), "--registry-url", worker_url,
                                "--port", str(args.gui_port)], start_new_session=True)
        children.append(gui)
        while all(p.poll() is None for p in children):
            time.sleep(.4)
    except KeyboardInterrupt:
        return 0
    finally:
        for child in reversed(children):
            if child.poll() is None:
                child.send_signal(signal.SIGINT)
        for child in children:
            try:
                child.wait(timeout=20)
            except subprocess.TimeoutExpired:
                child.terminate()
    return 1


if __name__ == "__main__":
    sys.exit(main())
