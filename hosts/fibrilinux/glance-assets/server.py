#!/usr/bin/env python3
"""Static server for the Glance data that only fibrilinux produces (Glance itself runs on orangefi).

/assets/<dir>/<file> -> ~/containers/glance/assets/<dir>/<file> for the dirs in SHARED only;
/api/healthz -> 200 (orangefi's cron_watch job fibrilinux_up probes it). Everything else 404.
Loopback only: tailscale serve :3080 publishes it on the tailnet (same URL the old Glance had).
"""
import http.server
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path.home() / "containers" / "glance" / "assets"
SHARED = {"ynab", "cronwatch"}   # producers: ynab glance.py, cron_watch.sh (pocketid moved to orangefi 2026-10-29)
HOST, PORT = "127.0.0.1", int(os.environ.get("GLANCE_ASSETS_PORT", "3080"))


class Handler(http.server.SimpleHTTPRequestHandler):
    def _resolve(self):
        parts = unquote(urlsplit(self.path).path).strip("/").split("/")
        if len(parts) != 3 or parts[0] != "assets" or parts[1] not in SHARED or parts[2].startswith("."):
            return None
        target = (ROOT / parts[1] / parts[2]).resolve()
        if (ROOT / parts[1]).resolve() not in target.parents or not target.is_file():
            return None
        return target

    def send_head(self):
        if urlsplit(self.path).path == "/api/healthz":
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        target = self._resolve()
        if target is None:
            self.send_error(404)
            return None
        f = open(target, "rb")
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(str(target)))
        self.send_header("Content-Length", str(os.fstat(f.fileno()).st_size))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        return f

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.command, self.path))


if __name__ == "__main__":
    http.server.ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
