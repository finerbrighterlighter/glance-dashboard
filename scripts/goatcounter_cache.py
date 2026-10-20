#!/usr/bin/env python3
"""GoatCounter stats for htunteza.com -> assets/goatcounter/stats.json for the Homelab page.

Source: GoatCounter API v0 (hosted, finerbrighterlighter.goatcounter.com). Four calls per run,
well under the 4 requests/second limit:
  stats/total      visitors per day, last 30 days -> today / 7 days / 30 days + sparkline
  stats/hits       top pages, last 7 days
  stats/toprefs    top referrers, last 7 days
  stats/locations  top countries, last 7 days
Days follow the site's timezone setting in GoatCounter.
Token: GOATCOUNTER_TOKEN in ../.env (API key with only "Read statistics").
Run every 15 min from cron. On failure the previous file is kept.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "goatcounter" / "stats.json"
SITE = "https://finerbrighterlighter.goatcounter.com"


def token():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("GOATCOUNTER_TOKEN="):
            if value := line.split("=", 1)[1].strip().strip('"'):
                return value
    sys.exit("GOATCOUNTER_TOKEN missing from .env")


def call(tok, path, **params):
    url = f"{SITE}/api/v0/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{path}: HTTP {e.code} {e.read()[:200].decode(errors='replace')}") from None


def build(tok, today):
    week = {"start": (today - timedelta(days=6)).isoformat(), "end": today.isoformat()}

    total = call(tok, "stats/total", start=(today - timedelta(days=29)).isoformat(), end=today.isoformat())
    daily = {s["day"]: s.get("daily", 0) for s in total.get("stats", [])}
    days = [(today - timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
    counts = [daily.get(d, 0) for d in days]
    peak = max(counts) or 1

    hits = call(tok, "stats/hits", limit=5, **week)
    refs = call(tok, "stats/toprefs", limit=5, **week)
    countries = call(tok, "stats/locations", limit=5, **week)

    return {
        "updated": datetime.now().strftime("%H:%M"),
        "today": f"{counts[-1]:,}",
        "week": f"{sum(counts[-7:]):,}",
        "month": f"{sum(counts):,}",
        "spark": [
            {"day": datetime.fromisoformat(d).strftime("%a %d %b"), "count": n, "pct": round(100 * n / peak)}
            for d, n in zip(days, counts)
        ],
        "pages": [{"path": h["path"], "count": f"{h['count']:,}"} for h in hits.get("hits", [])],
        "refs": [{"name": s["name"] or "(direct)", "count": f"{s['count']:,}"} for s in refs.get("stats", [])],
        "countries": [{"name": s["name"] or "(unknown)", "count": f"{s['count']:,}"} for s in countries.get("stats", [])],
    }


def main():
    try:
        data = build(token(), date.today())
    except SystemExit:
        raise
    except Exception as e:  # keep the previous file
        print(f"{datetime.now().isoformat(timespec='seconds')} goatcounter_cache failed: {e}", file=sys.stderr)
        sys.exit(1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(OUT)


if __name__ == "__main__":
    main()
