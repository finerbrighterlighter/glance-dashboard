#!/usr/bin/env python3
"""AI usage snapshot (usage dashboard) -> assets/usage/now.json for the AI usage widget (Home page).

Source: the usage dashboard's /api/now on oslo (~/Sandbox/usage_dashboard, 127.0.0.1:8084 via OSLO_CHECK in ../.env)
since 2026-11-09. The collector runs on fibrilinux and pushes the db to oslo after each run, so the server always
answers, also while the laptop is off. Adds "updated_at" (RFC 3339) = the newest successful collect over all
providers (`providers.*.last_ok`), not the API's "now", for the widget's "updated … ago" line, and "groups":
one entry per provider with its bar rows. Bars only: reset and pace details live on the usage dashboard.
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
        if line.startswith("OSLO_CHECK="):
            if value := line.split("=", 1)[1].strip().strip('"'):
                return value
    sys.exit("usage cache: OSLO_CHECK missing in .env")


NAMES = {"claude": "Claude", "codex": "Codex", "copilot": "Copilot", "antigravity": "Antigravity",
         "openrouter": "OpenRouter"}


def row(c):
    pct = c.get("used_pct")
    idle = bool(c.get("idle")) or (pct == 0 and c.get("resets_at") is None)
    pace = c.get("pace_label")
    hot = pace == "ahead" and (c.get("projected_pct") or 0) >= 100
    return {"label": c["label"].replace(" · ", " "), "pct": pct or 0.0, "width": min(100.0, max(0.0, pct or 0.0)),
            "elapsed": None if idle else c.get("elapsed_pct"), "idle": idle, "stale": bool(c.get("stale")),
            "hot": hot or (pct or 0) >= 100}


def groups(data):
    out = []
    for c in data["cards"]:   # the API sorts by provider, then window
        p = c.get("provider")
        if c.get("credit") is not None:
            out.append({"provider": p, "name": NAMES.get(p, p), "credit": c["credit"], "stale": bool(c.get("stale")), "rows": []})
            continue
        if not out or out[-1]["provider"] != p or out[-1]["credit"] is not None:
            out.append({"provider": p, "name": NAMES.get(p, p), "credit": None, "stale": False, "rows": []})
        out[-1]["rows"].append(row(c))
        out[-1]["stale"] = out[-1]["stale"] or bool(c.get("stale"))
    return out


def main():
    url = base_url() + ":8084/api/now"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
    except Exception as e:  # laptop down or tailnet hiccup: keep the last good file
        sys.exit(f"usage cache: {url}: {e}; keeping previous file")
    if not isinstance(data.get("cards"), list) or not data.get("now"):
        sys.exit("usage cache: unexpected response (no cards/now); keeping previous file")
    data["groups"] = groups(data)
    # Data age, not request time: the server on oslo answers even when fibrilinux stopped pushing.
    oks = [v.get("last_ok") for v in (data.get("providers") or {}).values() if isinstance(v.get("last_ok"), (int, float))]
    data["updated_at"] = datetime.fromtimestamp(int(max(oks) if oks else data["now"]), timezone.utc).isoformat()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(OUT)


if __name__ == "__main__":
    main()
