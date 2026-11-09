#!/usr/bin/env python3
"""Pocket ID audit log (id.htunteza.com) -> assets/pocketid/stats.json for the Homelab page.

Source: Pocket ID admin API, GET /api/audit-logs/all, newest first, up to 500 events (Pocket ID keeps 90 days).
Key: ~/containers/pocket-id/secrets/api_key (admin key, made by set_api_key.sh).
Geo comes from Pocket ID itself (CLOUDFLARE_LOCATION_HEADERS=true): country only, from CF-IPCountry (city would need
the zone managed transform add_visitor_location_headers; left off by choice). Events from before 2026-10-21 have no geo.
Alerts: any event in the last 7 days that is not a routine SIGN_IN / CLIENT_AUTHORIZATION (new passkey, new client,
token sign-in, ...). Shown on the Pocket ID tab and as a red line on the Access tab.
IPs: only the last group is written out, never the full address.
Run every 15 min from cron. On failure the previous file is kept.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "pocketid" / "stats.json"
KEY = Path.home() / "containers" / "pocket-id" / "secrets" / "api_key"
BASE = "https://id.htunteza.com/api/audit-logs/all"  # Pocket ID on oslo since 2026-11-09 (was loopback :8087 on orangefi)

ROUTINE = {"SIGN_IN", "CLIENT_AUTHORIZATION"}
LABELS = {
    "SIGN_IN": "Sign-in",
    "TOKEN_SIGN_IN": "Token sign-in",
    "ONE_TIME_ACCESS_TOKEN_SIGN_IN": "One-time token sign-in",
    "CLIENT_AUTHORIZATION": "Authorized",
    "NEW_CLIENT_AUTHORIZATION": "New client authorized",
    "DEVICE_CODE_AUTHORIZATION": "Device code",
    "NEW_DEVICE_CODE_AUTHORIZATION": "New device code",
    "PASSKEY_ADDED": "Passkey added",
    "PASSKEY_REMOVED": "Passkey removed",
    "ACCOUNT_CREATED": "Account created",
}


def fetch(key):
    events, page = [], 1
    while len(events) < 500:
        q = urllib.parse.urlencode({
            "pagination[limit]": 100, "pagination[page]": page,
            "sort[column]": "createdAt", "sort[direction]": "desc",
        })
        req = urllib.request.Request(f"{BASE}?{q}", headers={"X-API-Key": key, "User-Agent": "glance-pocketid-cache/1.0"})  # Cloudflare 1010 blocks the urllib default UA
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.load(r)
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"audit-logs: HTTP {e.code}") from None
        events += d.get("data", [])
        if page >= d.get("pagination", {}).get("totalPages", 0):
            return events
        page += 1
    return events


def ip_tag(ip):
    if not ip:
        return ""
    return "…" + (ip.rsplit(":", 1)[-1] if ":" in ip else ip.rsplit(".", 1)[-1])


def row(e):
    data = e.get("data") or {}
    geo = ", ".join(x for x in (e.get("city"), e.get("country")) if x)
    return {
        "time": e["createdAt"],
        "event": LABELS.get(e["event"], e["event"].replace("_", " ").capitalize()),
        "alert": e["event"] not in ROUTINE,
        "client": data.get("clientName") or data.get("passkeyName") or "",
        "device": e.get("device") or "",
        "geo": geo or "no geo",
        "ip": ip_tag(e.get("ipAddress")),
    }


def build(events, now):
    def since(days):
        cut = now - timedelta(days=days)
        return [e for e in events if datetime.fromisoformat(e["createdAt"].replace("Z", "+00:00")) >= cut]

    def sign_ins(evs):
        return sum(e["event"].endswith("SIGN_IN") for e in evs)

    week = since(7)
    alerts = [row(e) for e in week if e["event"] not in ROUTINE]
    return {
        "updated": datetime.now().strftime("%H:%M"),
        "today": sign_ins(since(1)),
        "week": sign_ins(week),
        "month": sign_ins(since(30)),
        "alert_count": len(alerts),
        "alerts": alerts[:5],
        "recent": [row(e) for e in events[:8]],
    }


def main():
    try:
        data = build(fetch(KEY.read_text().strip()), datetime.now(timezone.utc))
    except Exception as e:  # keep the previous file
        print(f"{datetime.now().isoformat(timespec='seconds')} pocketid_cache failed: {e}", file=sys.stderr)
        sys.exit(1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(OUT)


if __name__ == "__main__":
    main()
