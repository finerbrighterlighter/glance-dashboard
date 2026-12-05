# glance_assets — fibrilinux widget data for the oslo Glance (was orangefi until 2026-11-09)

Location: `~/containers/glance/hosts/fibrilinux/glance-assets/` in the glance-dashboard repo since 2026-12-06 (was `~/Sandbox/glance_assets/`, no git).

Glance runs on oslo since 2026-11-09 (`home.htunteza.com` and `https://oslo.tailnet-name.ts.net`; before: orangefi, 2026-10-29 to 2026-11-09).
One widget shows data that only fibrilinux produces: fibrilinux's cron_watch `status.json` (Cron jobs · fibrilinux tab, and ink's `cron_fibri` block). YNAB moved to oslo on 2026-11-09 and writes its Glance file there. This server publishes the fibrilinux data on the old Glance port,
so the widget URLs did not change.

```
ynab glance.py ─────► ~/containers/glance/assets/ynab/
cron_watch.sh ──────► ~/containers/glance/assets/cronwatch/   ──► server.py 127.0.0.1:3080 ──► tailscale serve :3080
                                                                                               ──► oslo Glance
```

## Files

| Path | Role |
|---|---|
| `server.py` | stdlib server. Serves `/assets/<dir>/<file>` for `cronwatch` (and `ynab`, unused since YNAB moved to oslo on 2026-11-09; pocketid left on 2026-10-29), and `/api/healthz` (200). Every other path returns 404 (`.env`, `..`, other asset dirs). Loopback only. |
| `glance-assets.service` | systemd user unit, home read-only, symlinked into `~/.config/systemd/user/`, enabled. |

## Consumers

| Consumer | URL |
|---|---|
| Glance widgets ynab, cronwatch (fibrilinux tab) | `${FIBRILINUX_CHECK}:3080/assets/...` |
| Glance service entry "Glance data" | `${FIBRILINUX_CHECK}:3080/api/healthz` |
| oslo Glance host tab "Services · fibrilinux" → "Glance data" (the orangefi `fibrilinux_up` job was dropped 2026-11-09: fibrilinux is up only at times) | `https://fibrilinux.tailnet-name.ts.net:3080/api/healthz` |

When fibrilinux is down, these widgets show errors on the Pi. That is correct: the data lives here.

To share a new data dir, add its name to `SHARED` in `server.py` and restart the unit.

## Check

```bash
systemctl --user status glance-assets
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3080/api/healthz          # 200
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3080/assets/f1/next.json   # 404 (not shared)
```
