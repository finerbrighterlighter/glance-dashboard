#!/usr/bin/env python3
"""HostHatch account view of the oslo VPS -> assets/hosthatch/oslo.json for the Homelab page.

Source: HostHatch API v1 (https://docs.hosthatch.com/api/), all GET:
  /projects/{slug}/servers/{id}/          status, plan, bandwidth this month, billing (status, due date, amount)
  /projects/{slug}/servers/{id}/actions/  console/API action log (snapshots, reboots); provider-side reboots do not show here
  /projects/{slug}/snapshots/             3 slots per account
  /me/                                    account credit (0 when paid by card)
Key: HOSTHATCH_API_KEY in ../.env, read-only (set with set_hosthatch_key.sh).
The API sits behind Cloudflare, which blocks the urllib default User-Agent (403), so requests send a named one.
Run every 15 min from cron. On failure the previous file is kept.
"""
import json
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "hosthatch" / "oslo.json"
API = "https://console.hosthatch.com/api/v1"
HOSTNAME = "oslo"
SNAPSHOT_SLOTS = 3
BW_WARN_PCT = 80
SNAPSHOT_OLD_DAYS = 7


def token():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("HOSTHATCH_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    sys.exit("HOSTHATCH_API_KEY missing from .env")


def call(tok, path):
    req = urllib.request.Request(
        API + path,
        headers={"Authorization": f"Bearer {tok}", "User-Agent": "glance-hosthatch-cache/1"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def build(tok, now):
    slug = call(tok, "/projects/")["results"][0]["slug"]
    sid = next(s["id"] for s in call(tok, f"/projects/{slug}/servers/")["results"] if s["hostname"] == HOSTNAME)
    s = call(tok, f"/projects/{slug}/servers/{sid}/")
    actions = call(tok, f"/projects/{slug}/servers/{sid}/actions/?page_size=3")["results"]
    snaps = [x for x in call(tok, f"/projects/{slug}/snapshots/")["results"] if x["server_id"] == sid]
    credit = call(tok, "/me/")["billing_account"]

    bw = s["bandwidth"]
    total = bw["allocated_gb"] + bw["extra_gb"]
    pct = 100 * bw["used_gb"] / total if total else 0

    b = s["billing"]
    due = date.fromisoformat(b["next_due_date"])

    newest = max(snaps, key=lambda x: x["created_at"]) if snaps else None
    newest_age = (now - parse(newest["created_at"])).days if newest else None

    return {
        "updated": now.isoformat().replace("+00:00", "Z"),
        "status": s["status"],
        "running": s["status"] == "running",
        "plan": f"{s['plan']['name']} · {s['location']['city']}",
        "bw_used": bw["used_gb"],
        "bw_total": total,
        "bw_pct": round(pct, 1),
        "bw_width": min(100.0, max(0.0, pct)),  # same rule as usage_cache.py "width"
        "bw_warn": pct >= BW_WARN_PCT,
        "billing_status": b["status"],
        "billing_ok": b["status"] == "Active",
        "amount": f"${b['recurring_amount']}" if b["currency"] == "USD" else f"{b['recurring_amount']} {b['currency']}",
        "cycle": b["billing_cycle"],
        "due": due.strftime("%-d %b"),
        "due_in_days": (due - now.date()).days,
        "credit": credit.get("credit_balance") if credit.get("exists") and float(credit.get("credit_balance") or 0) > 0 else "",
        "snap_count": len(snaps),
        "snap_slots": SNAPSHOT_SLOTS,
        "snap_newest": newest["name"] if newest else "",
        "snap_newest_at": newest["created_at"] if newest else "",
        "snap_old": newest_age is None or newest_age > SNAPSHOT_OLD_DAYS,
        "actions": [
            {
                "type": a["type"].removeprefix("server.").replace("_", " "),
                "ok": a["status"] == "success",
                "status": a["status"],
                "at": a["started_at"],
            }
            for a in actions
        ],
    }


def main():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    try:
        data = build(token(), now)
    except Exception as e:  # keep the previous file
        print(f"{now.isoformat()} hosthatch_cache failed: {e}", file=sys.stderr)
        sys.exit(1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(OUT)


if __name__ == "__main__":
    main()
