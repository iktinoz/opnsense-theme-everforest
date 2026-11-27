#!/usr/bin/env python3
"""Serve preview/index.html with the built themes, without an OPNsense system.

The server maps URLs the same way OPNsense does:
  /ui/themes/everforest-*/...  -> src/opnsense/www/themes/everforest-*/...
  /ui/themes/opnsense*/...     -> <core>/src/opnsense/www/themes/...   (fonts)
  /css/..., /js/...            -> <core>/src/opnsense/www/...          (fallback files)

<core> is an optional opnsense/core checkout. Without it, fonts, icons and the
core fallback CSS are missing, but the colors are still correct.

Usage: scripts/preview.py [--core PATH] [--port 8000]
Then open http://localhost:8000/?theme=everforest-dark
"""

import argparse
import functools
import http.server
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Handler(http.server.SimpleHTTPRequestHandler):
    core = None

    def translate_path(self, path):
        path = path.split("?", 1)[0].split("#", 1)[0]
        if path in ("/", "/index.html"):
            return str(ROOT / "preview" / "index.html")
        if path.startswith("/ui/themes/everforest-"):
            return str(ROOT / "src/opnsense/www/themes" / path[len("/ui/themes/"):])
        if self.core and path.startswith("/ui/themes/"):
            return str(self.core / "src/opnsense/www/themes" / path[len("/ui/themes/"):])
        if self.core and path.startswith(("/css/", "/js/", "/fonts/")):
            return str(self.core / "src/opnsense/www" / path.lstrip("/"))
        return str(ROOT / "preview" / "missing")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--core", type=Path, help="path to an opnsense/core checkout")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    Handler.core = args.core.resolve() if args.core else None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), functools.partial(Handler))
    print(f"Preview: http://localhost:{args.port}/?theme=everforest-dark")
    server.serve_forever()


if __name__ == "__main__":
    main()
