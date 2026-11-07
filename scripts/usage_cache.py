#!/usr/bin/env python3
"""AI usage snapshot (fibrilinux usage dashboard) -> assets/usage/now.json for the AI usage widget (Home page).

Source: the usage dashboard's /api/now on fibrilinux (~/Sandbox/usage_dashboard, tailscale serve :8084), reached via
FIBRILINUX_CHECK in ../.env. Runs on orangefi so the widget keeps the last numbers while the laptop is down.
Adds "updated_at" (RFC 3339, from the API's own "now") for the widget's "updated … ago" line, and "groups":
one entry per provider with its bar rows and footnote lines (same layout as the usage dashboard's Now tab:
bars together, one note line per distinct reset time, then one pace line).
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


NAMES = {"claude": "Claude", "codex": "Codex", "copilot": "Copilot", "antigravity": "Antigravity",
         "openrouter": "OpenRouter"}


def dur(s):
    s = max(0, int(s))
    if s >= 172800:
        return f"{round(s / 86400)}d"
    if s >= 3600:
        return f"{s // 3600}h {s % 3600 // 60:02d}m"
    return f"{round(s / 60)}m"


def row(c):
    pct = c.get("used_pct")
    idle = bool(c.get("idle")) or (pct == 0 and c.get("resets_at") is None)
    pace = c.get("pace_label")
    hot = pace == "ahead" and (c.get("projected_pct") or 0) >= 100
    return {"label": c["label"].replace(" · ", " "), "pct": pct or 0.0, "width": min(100.0, max(0.0, pct or 0.0)),
            "elapsed": None if idle else c.get("elapsed_pct"), "idle": idle, "stale": bool(c.get("stale")),
            "hot": hot or (pct or 0) >= 100, "resets_at": None if idle else c.get("resets_at"),
            "extra": "" if idle else " · ".join(x for x in (pace, c.get("amount_label")) if x)}


def notes(rows, now):
    if len(rows) == 1:
        r = rows[0]
        text = " · ".join(x for x in ((f"resets in {dur(r['resets_at'] - now)}" if r["resets_at"] else ""), r["extra"]) if x)
        return [{"head": r["label"], "text": text}] if text else []
    by_reset = {}
    for r in rows:
        if r["resets_at"]:
            by_reset.setdefault(r["resets_at"], []).append(r["label"])
    out = [{"head": ", ".join(ls), "text": f"{'reset' if len(ls) > 1 else 'resets'} in {dur(ts - now)}"}
           for ts, ls in by_reset.items()]
    extras = [r for r in rows if r["extra"]]
    if extras:
        out.append({"head": "Pace", "text": " · ".join(f"{r['label']} {r['extra']}" for r in extras)})
    return out


def groups(data):
    out = []
    for c in data["cards"]:   # the API sorts by provider, then window
        p = c.get("provider")
        if c.get("credit") is not None:
            out.append({"name": NAMES.get(p, p), "credit": c["credit"], "stale": bool(c.get("stale")), "rows": [], "notes": []})
            continue
        if not out or out[-1]["provider"] != p or out[-1]["credit"] is not None:
            out.append({"provider": p, "name": NAMES.get(p, p), "credit": None, "stale": False, "rows": []})
        out[-1]["rows"].append(row(c))
        out[-1]["stale"] = out[-1]["stale"] or bool(c.get("stale"))
    for g in out:
        g.setdefault("provider", None)
        if g["credit"] is None:
            g["notes"] = notes(g["rows"], int(data["now"]))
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
    data["updated_at"] = datetime.fromtimestamp(int(data["now"]), timezone.utc).isoformat()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(OUT)


if __name__ == "__main__":
    main()
