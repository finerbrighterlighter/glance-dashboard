#!/usr/bin/env python3
"""Cloudflare edge traffic for htunteza.com -> assets/cloudflare/edge.json for the Homelab page.

Source: Cloudflare GraphQL Analytics API, rolling last 24 h. Glance cannot put a computed date
into a request body, so this script runs the query and Glance reads the JSON.
  httpRequestsAdaptiveGroups  totals, cache status, edge status codes, top hosts
  firewallEventsAdaptive      raw edge security events (Free plan has no grouped version), counted here
Token: CF_API_TOKEN in ../.env (read-only: Zone Analytics, Tunnel, Access audit logs).
Run every 15 min from cron. On failure the previous file is kept.
"""
import json
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "cloudflare" / "edge.json"
ZONE = "htunteza.com"
API = "https://api.cloudflare.com/client/v4"


def token():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("CF_API_TOKEN="):
            return line.split("=", 1)[1].strip().strip('"')
    sys.exit("CF_API_TOKEN missing from .env")


def call(tok, path, body=None):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


QUERY = """
query($z: String!, $s: Time!, $e: Time!) {
  viewer { zones(filter: {zoneTag: $z}) {
    total: httpRequestsAdaptiveGroups(limit: 1, filter: {datetime_geq: $s, datetime_lt: $e}) {
      count sum { edgeResponseBytes visits }
    }
    cache: httpRequestsAdaptiveGroups(limit: 20, filter: {datetime_geq: $s, datetime_lt: $e}) {
      count dimensions { cacheStatus }
    }
    status: httpRequestsAdaptiveGroups(limit: 100, filter: {datetime_geq: $s, datetime_lt: $e}) {
      count dimensions { edgeResponseStatus }
    }
    hosts: httpRequestsAdaptiveGroups(limit: 5, filter: {datetime_geq: $s, datetime_lt: $e}, orderBy: [count_DESC]) {
      count dimensions { clientRequestHTTPHost }
    }
    blocks: firewallEventsAdaptive(limit: 1000, filter: {datetime_geq: $s, datetime_lt: $e}, orderBy: [datetime_DESC]) {
      action source datetime clientRequestHTTPHost clientRequestPath clientCountryName
    }
  } }
}
"""

# Edge security event sources -> short labels
SOURCES = {
    "firewallManaged": "managed rules",
    "firewallCustom": "custom rule",
    "ratelimit": "rate limit",
    "securityLevel": "security level",
    "botFight": "bot fight",
    "bic": "browser check",
    "hot": "hotlink",
    "validation": "validation",
}


def human_bytes(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def build(tok, now):
    zone_id = call(tok, f"/zones?name={ZONE}")["result"][0]["id"]
    start = now - timedelta(hours=24)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    res = call(tok, "/graphql", {"query": QUERY, "variables": {"z": zone_id, "s": start.strftime(fmt), "e": now.strftime(fmt)}})
    if res.get("errors"):
        raise RuntimeError(res["errors"][0]["message"])
    z = res["data"]["viewer"]["zones"][0]

    total = z["total"][0] if z["total"] else {"count": 0, "sum": {"edgeResponseBytes": 0, "visits": 0}}
    requests = total["count"]
    cached = sum(g["count"] for g in z["cache"] if g["dimensions"]["cacheStatus"] in ("hit", "stale", "revalidated", "updating"))

    classes = Counter()
    for g in z["status"]:
        classes[f"{g['dimensions']['edgeResponseStatus'] // 100}xx"] += g["count"]

    # skip/allow/log events are exceptions or notes, not blocks (e.g. the verified-crawler skip rule)
    events = [e for e in z["blocks"] if e["action"] not in ("log", "skip", "allow")]
    by_source = Counter(SOURCES.get(e["source"], e["source"]) for e in events)

    return {
        "updated": now.astimezone().strftime("%H:%M"),
        "requests": f"{requests:,}",
        "visits": f"{total['sum']['visits']:,}",
        "bandwidth": human_bytes(total["sum"]["edgeResponseBytes"]),
        "cached_pct": f"{100 * cached / requests:.0f}%" if requests else "0%",
        "status": [{"class": c, "count": f"{classes.get(c, 0):,}"} for c in ("2xx", "3xx", "4xx", "5xx")],
        "has_5xx": classes.get("5xx", 0) > 0,
        "blocked": f"{len(events):,}" + ("+" if len(z["blocks"]) == 1000 else ""),
        "blocked_by": [{"source": s, "count": n} for s, n in by_source.most_common(4)],
        "hosts": [
            {"host": g["dimensions"]["clientRequestHTTPHost"], "count": f"{g['count']:,}"}
            for g in z["hosts"]
        ],
        "recent_blocks": [
            {
                "time": datetime.fromisoformat(e["datetime"].replace("Z", "+00:00")).astimezone().strftime("%H:%M"),
                "host": e["clientRequestHTTPHost"],
                "path": e["clientRequestPath"],
                "country": e["clientCountryName"],
                "source": SOURCES.get(e["source"], e["source"]),
            }
            for e in events[:5]
        ],
    }


def main():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    try:
        data = build(token(), now)
    except Exception as e:  # keep the previous file
        print(f"{now.isoformat()} cloudflare_cache failed: {e}", file=sys.stderr)
        sys.exit(1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(OUT)


if __name__ == "__main__":
    main()
