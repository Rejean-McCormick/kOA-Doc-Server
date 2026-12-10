#!/usr/bin/env python3
"""Start kOA Doc Server on loopback only."""
from __future__ import annotations
import argparse
import sys
import threading
import webbrowser
from pathlib import Path
from koa_docserver.server import create_server


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="kOA Doc Server — local documentation workspace")
    p.add_argument("--root", type=Path, default=Path("C:/mycode") if sys.platform == "win32" else Path.home() / "mycode", help="kOA portfolio root")
    p.add_argument("--data", type=Path, default=Path.home() / "Downloads" / "kOA_DocServer", help="Exports and workspace data")
    p.add_argument("--port", type=int, default=0, help="Local port (0 = any free port)")
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args(argv)
    try:
        server, app = create_server(args.root.resolve(), args.data.resolve(), args.port)
    except (OSError, ValueError) as exc:
        print(f"[ERROR] Could not start kOA Doc Server: {exc}", file=sys.stderr)
        return 1
    url = f"http://127.0.0.1:{server.server_port}/"
    print("\n=== kOA Doc Server v1.4.3 ===", flush=True)
    print(f"Portfolio : {args.root}", flush=True)
    print(f"Catalog   : {app.sources.catalog.path}", flush=True)
    print(f"Exports   : {args.data / 'exports'}", flush=True)
    print(f"Interface : {url}", flush=True)
    print("To stop: Ctrl+C. Source repositories are not modified.\n", flush=True)
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever(poll_interval=0.4)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
