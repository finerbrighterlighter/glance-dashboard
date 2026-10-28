#!/usr/bin/env python3
"""AI usage snapshot (fibrilinux usage dashboard) -> assets/usage/now.json for the AI usage widget (Home page).

Source: the usage dashboard's /api/now on fibrilinux (~/Sandbox/usage_dashboard, tailscale serve :8084), reached via
FIBRILINUX_CHECK in ../.env. Runs on orangefi so the widget keeps the last numbers while the laptop is down.
Adds "updated_at" (RFC 3339, from the API's own "now") for the widget's "updated … ago" line.
Run every 5 min from cron. On failure the previous file is kept.
"""
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "usage" / "now.json"


def base_url():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("FIBRILINUX_CHECK="):
            if value := line.split("=", 1)[1].strip().strip('"'):
                return value
    sys.exit("usage cache: FIBRILINUX_CHECK missing in .env")


def main():
    url = base_url() + ":8084/api/now"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
    except Exception as e:  # laptop down or tailnet hiccup: keep the last good file
        sys.exit(f"usage cache: {url}: {e}; keeping previous file")
    if not isinstance(data.get("cards"), list) or not data.get("now"):
        sys.exit("usage cache: unexpected response (no cards/now); keeping previous file")
    data["updated_at"] = datetime.fromtimestamp(int(data["now"]), timezone.utc).isoformat()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(OUT)


if __name__ == "__main__":
    main()
