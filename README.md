# Glance Dashboard

Personal Glance dashboard configuration.

This repository is designed to be **cloned and brought up with minimal thought**.

Since 2026-11-09 the dashboard runs on **oslo** (HostHatch VPS, `ssh oslo`; plan `~/Sandbox/vps/CLAUDE.md`).
It ran on orangefi (Orange Pi) from 2026-10-29 to 2026-11-09. **fibrilinux** (the laptop) runs only `glance-agent`
and is up only at times. The `.env` file on each host decides which services start.

```
oslo:       glance (profile "dashboard") + glance-agent   ──► https://oslo.tailnet-name.ts.net (tailnet)
                                                           ──► https://home.htunteza.com (Cloudflare tunnel oslo-vps + Access)
fibrilinux: glance-agent only; widget data that only the laptop makes is served by ~/Sandbox/glance_assets (:3080)
```

---

## Quick Start (copy & paste)

```bash
mkdir -p ~/containers && cd ~/containers
git clone git@github.com:finerbrighterlighter/glance-dashboard.git glance
cd glance
cp .env.example .env
cp agent/agent.example.yml agent/agent.yml   # then set token = AGENT_TOKEN from .env
docker compose up -d
```

`docker compose up -d` starts Glance only when `.env` has `COMPOSE_PROFILES=dashboard` (oslo).
Without that line it starts only `glance-agent` (fibrilinux).

Glance listens on `127.0.0.1:3080` (`server.host` and `server.port` in `config/glance.yml`).
Tailscale Serve publishes it on the tailnet:

```bash
sudo tailscale serve --bg --https=443 http://127.0.0.1:3080
sudo tailscale serve --bg --https=27973 http://127.0.0.1:27973   # glance-agent, on fibrilinux (oslo reads its own agent on loopback)
```

Clone into `~/containers/glance`: the cron lines below use that path.

---

## One time setup

After copying `.env.example` → `.env`, fill in the required values:

| Key | Purpose |
|---|---|
| `COMPOSE_PROFILES` | `dashboard` on oslo, empty on fibrilinux |
| `OSLO_CHECK`, `FIBRILINUX_CHECK` | on oslo: `OSLO_CHECK=http://127.0.0.1` (Glance's own host), `FIBRILINUX_CHECK=https://fibrilinux.tailnet-name.ts.net` |
| `AGENT_TOKEN` | Shared glance-agent token (same on both hosts; also in `agent/agent.yml`) |
| `CF_TUNNEL_ID_OSLO` | Cloudflare tunnel ID of `oslo-vps` for the one Tunnel tab (the tunnels `fibrilinux` and `orangefi` were deleted 2026-11-09) |
| GitHub, Tailscale, Last.fm, NextDNS, WAQI, Cloudflare, GoatCounter keys | Widget APIs |
| `HOSTHATCH_API_KEY` | Read-only HostHatch API key for the HostHatch widget. Set it with `scripts/set_hosthatch_key.sh` (checks that the key is read-only). |

Some widgets read caches written by scripts in `scripts/`. Add them to the crontab **on oslo**
(they need `tailscale` and `uvx` on the host; on oslo `uvx` comes from the venv `/opt/uv` on PATH). The 9 lines
moved from orangefi on 2026-11-09:

```cron
5 * * * *    ~/containers/glance/scripts/youtube_cache.py    # YouTube RSS feeds are down; yt-dlp instead
15 * * * *   ~/containers/glance/scripts/f1_cache.sh         # f1api.dev is slower than Glance's timeout
*/15 * * * * ~/containers/glance/scripts/tailscale_names.sh  # names for devices shared into the tailnet
*/30 * * * * ~/containers/glance/scripts/aurora_cache.py      # Trondheim aurora outlook (NOAA + Open-Meteo)
*/15 * * * * ~/containers/glance/scripts/cloudflare_cache.py  # htunteza.com edge traffic, rolling 24 h (GraphQL)
*/15 * * * * ~/containers/glance/scripts/goatcounter_cache.py # htunteza.com visitors (GoatCounter API, GOATCOUNTER_TOKEN)
*/15 * * * * ~/containers/glance/scripts/pocketid_cache.py    # Pocket ID audit log (admin key ~/containers/pocket-id/secrets/api_key)
*/5 * * * *  ~/containers/glance/scripts/usage_cache.py      # copy of the usage dashboard's /api/now on oslo (OSLO_CHECK)
17 */6 * * * ~/containers/glance/scripts/openalex_cache.py  # research impact (OpenAlex, anonymous; citations by citing year)
*/15 * * * * ~/containers/glance/scripts/hosthatch_cache.py   # oslo VPS at HostHatch: bandwidth, billing, snapshots, actions (read-only HOSTHATCH_API_KEY)
```

Run each once by hand after cloning so the widgets have data immediately.

Videos widget ("Watch", on Fun): count-based, not a date window. `youtube_cache.py` takes the newest
8 uploads per channel (`PER_CHANNEL`), merges them and keeps the newest 25 (`LIMIT`).
Channels that upload often take more of the row. Each card gets an EN patch:
solid = English subtitles from the channel, dashed = YouTube auto captions (English videos only).

Changes to .env require restarting containers:
``` bash
docker compose up -d
```

---

## Two hosts, one config

The same files run on both hosts (oslo and fibrilinux). Only `.env` and `agent/agent.yml` differ.

| Rule | Reason |
|---|---|
| A host checks its own services on `http://127.0.0.1:<port>` and the other host's services on its tailnet name | Tailscale Serve listeners accept tailnet traffic only, not loopback traffic. |
| Every Tailscale Serve port equals its backend port (Glance also keeps `:443`) | `${FIBRILINUX_CHECK}:<port>` and `${OSLO_CHECK}:<port>` then work from both hosts. |
| Host Services tabs link to tailnet ports; public `*.htunteza.com` hosts are on the Services · edge tab | A click opens the service on its host. The exception is Pocket ID, which works only at `id.htunteza.com` (passkey origin). |
| A health check never uses a URL behind Cloudflare Access | Glance cannot log in, and the Access sign-in page answers 200 when the backend is down. Edge entries behind Access only show that Cloudflare and Access answer. |
| Widgets whose data exists only on fibrilinux read it there | `cronwatch` (fibrilinux tab) and WUD (fibrilinux tab) use `${FIBRILINUX_CHECK}`; when the laptop is down they show errors. `ynab` and `ai-usage` read data on oslo (YNAB runs there; usage data is pushed there from fibrilinux). |
| Glance expands `${VAR}` inside YAML comments too | Never write a placeholder such as `${X}` in a comment. A missing variable stops Glance from starting. |

---

## Pages

Layout chosen 2026-10-06 by a debate between agents arguing from semantic, structural and
cognitive perspectives (cited NN/g and Glance docs/source), judged blind. Homelab was rebuilt for two hosts on 2026-10-29
and moved to the hosts oslo + fibrilinux on 2026-11-09.

| Page | Left / main | Right |
|---|---|---|
| **Home** (landing) | search strip on top; YNAB · Thailand and AI usage side by side; Academic / Professional bookmarks; Research impact (OpenAlex); Research tabs (medRxiv, arXiv stat.ME, arXiv stat.AP+q-bio.PE, My papers) | clock (Pyinmana, Tokyo, Trondheim), Bangkok weather, air quality |
| **Homelab** | server stats (Fibrilinux and Oslo cards from glance-agent), NextDNS, Tailscale devices, Cloudflare tabs (Tunnel · oslo-vps, Access logins, Pocket ID audit log, CF Status incidents) | one column per host (`hosts.yml`: Cron jobs and Services tabs; oslo tab: Glance, GoLink, Ink, Pocket ID, Usage Dashboard, What's Up Docker, Wiki, Wiki MCP, YNAB Dashboard), edge tabs (`services-edge.yml`: public hosts and Workers, Edge traffic, Visitors), WUD tabs per host and releases |
| **Fun** | Baseball (MLB scores, r/baseball) and F1 (next race, drivers, teams, r/formula1) side by side; Watch (YouTube); Korean variety subreddits; r/apple and r/ynab | Last.fm, Anime Airing (AniList: my list, popular), xkcd |
| **Norway** | Trondheim clock, NOK rate (THB, MMK, JPY, USD, EUR) / NRK tabs (Trøndelag, Toppsaker, Norge, Urix) | Trondheim weather, Aurora outlook |

Widgets that read other local projects:

| Widget | Source |
|---|---|
| **Cron jobs** (one tab per host) | `assets/cronwatch/status.json`, written every 30 min by `~/Scripts/cron_watch.sh` on each host (the same checks that send the Telegram alerts). Failed jobs show first, with the reason and the start time. The header turns red with "watcher stale" when the file is older than 45 min. |
| **YNAB · Thailand** | `assets/ynab/ynab.json` on oslo (`${OSLO_CHECK}:3080/assets/ynab/ynab.json`), written every 10 min by `~/Sandbox/ynab/glance.py` (YNAB `run.sh` cron on oslo) |
| **AI usage** | `assets/usage/now.json`: a copy of the usage dashboard's `/api/now` on oslo (:8084, data pushed from fibrilinux), refreshed every 5 min on oslo by `scripts/usage_cache.py`; `updated_at` comes from `providers.*.last_ok` (data age, not request time); shows "last updated … ago", red after 15 min; `groups` per provider, drawn one line per limit: provider, limit, bar, % (reset and pace details stay on the usage dashboard) |
| **Server stats** | `glance-agent` on each host (:27973, token `AGENT_TOKEN`) |
| **What's Up Docker** (one tab per host: fibrilinux, oslo) | each host's WUD (:8083). oslo pins WUD to the digest fibrilinux runs (compose copied from orangefi): WUD 9.6.0+ needs an admin login, and the widget calls the API without auth. |

## Look

`assets/user.css` restyles Glance to match the YNAB and usage dashboards: paper/ink palette
with one gold accent, Newsreader + Karla (self-hosted in `assets/fonts/`), hairlines instead of
cards. The palette is the `theme` block in `config/glance.yml` (dark default, `editorial-light`
preset); with the default theme the page follows the system light/dark setting (CSS media
query mirroring the `editorial-light` values — keep both in sync). Widget-specific styles are
prefixed `.ynab-*`, `.usage-*`, `.aurora-*`, `.yt-*`, `.wud-*`, `.cronwatch-*`, `*-tailscale`. Nav logo: the duck from htunteza.com.
Log out (Cloudflare Access logout, all *.htunteza.com apps): `branding.custom-footer` holds the link; a `document.head`
script in `glance.yml` copies it to the header's right end (desktop) and a row under "Change theme" in the mobile menu, then hides the footer.
Glance v0.8.7: some functions in the upstream docs (e.g. `FloatOr`, `toUpper`) are not in this release.
Touch screens: ‹ › buttons sit beside every tab bar of a group widget (Glance only switches on a tap of the tab
title, and a sideways swipe means back/forward in mobile Safari). The script in `glance.yml` clicks the previous or
next `[role="tab"]`, so Glance's own tab logic runs. It depends on the class `widget-group-header` and the ARIA roles
`tablist`/`tab` with `aria-selected`. After a Glance update, check once on a phone: if Glance renamed those, the
buttons do not appear and tapping still works. Styles: `.tab-arrow` in `assets/user.css`.
Phones also get ‹ › at the two ends of Glance's bottom bar. They walk one strip: this page's columns, then the
next/previous page (order of the page list). Forward lands on the next page's first column, back on the previous
page's last column (handoff in `sessionStorage`, key `glanceColumn`). Greyed out only at the very start (Home, first
column) and end (Norway, last column). They depend on `.mobile-navigation-icons`, the column radios
`.mobile-navigation-input` and the page list's `.nav-item` / `.nav-item-current`. Styles: `.page-arrow`.
Glance's column pills are hidden (CSS `:has()` on the column radios), so the phone bar is the same on every page:
‹ | ↑ top | ☰ pages | ›.
Phones also warm the other pages: 1.5 s after a page loads, the script requests each other page's
`/api/pages/<slug>/content/` in turn, so their widget caches on the server are fresh and a page switch renders from
cache (measured 2026-10-29: Norway 5.0 s with expired caches, 43 ms warm). Skipped with Save-Data; ~0.4 MB per visit.
Symbols: iOS draws some of Glance's own pseudo-element symbols (↗ after bookmarks and visited links, ◀ on summaries)
as colour emoji. `assets/user.css` re-sets them with U+FE0E (text presentation) so every device shows the same glyph.
Country flags stay emoji on purpose (no text form). In our own templates use only symbols without an emoji form
(→, ●, ‹ ›), or add U+FE0E after one that has.

---

## Tracked

Tracked in Git:
- `compose.yaml` — deployment definition (`glance` in profile `dashboard`, `glance-agent` always)
- `agent/agent.example.yml` — glance-agent config template (loopback, port 27973, root mountpoint)
- `scripts/` — cache scripts for widgets (see cron above)
- `config/` — Glance configuration:
  - `glance.yml` — server, theme + page list; `home.yml`, `homelab.yml`, `fun.yml`, `norway.yml` — page layout
  - `widgets/<page>/*.yml` — custom-api widgets over ~25 lines, pulled in with `- $include: widgets/<page>/<name>.yml`.
    Glance drops the `- ` of the include line and only indents the file, so each widget file starts with `- type:`.
    A YAML anchor works only inside one file: shared templates (cron, tunnel, WUD) stay in a single file.
    Keep CSS in `assets/user.css`, not in `<style>` blocks inside templates (exception: MLB, whose rules use per-render ids).
- `assets/` — custom CSS (`user.css`), self-hosted fonts and static assets
- `.env.example` — required environment variables (no secrets)

Not tracked:
- `.env` — contains secrets
- `agent/agent.yml` — contains the agent token
- runtime data / Docker state
- widget caches (`assets/f1`, `assets/youtube`, `assets/tailscale`, `assets/aurora`, `assets/cloudflare`,
  `assets/goatcounter`, `assets/openalex`, `assets/pocketid`, `assets/usage`, `assets/cronwatch`, `assets/hosthatch`) and `assets/ynab`

---

## Updating

Edit on fibrilinux (the working copy), commit, then copy the changed files to oslo:
```bash
rsync -a config/ oslo:containers/glance/config/   # Glance reloads config files by itself
ssh oslo 'cd ~/containers/glance && docker compose up -d'   # only after compose.yaml or .env changes
```

---

#### Notes

- `.env` is intentionally ignored by Git
- This repo is meant to be reproducible, not stateful
- If something breaks, delete the folder and redeploy — no data is lost

## Host network (since 2026-10-26)

Glance and glance-agent use `network_mode: host`. Tailscale 1.104 binds the Tailscale Serve listeners to the
`tailscale0` device, so a container on a Docker bridge network cannot reach `https://<host>.tailnet-name.ts.net:<port>`.
On the host network, Glance probes local services on `http://127.0.0.1:<port>` and the other host over the tailnet.
Glance binds `127.0.0.1` only (since 2026-10-29): Tailscale Serve holds `:3080` on the tailnet address, and a bind
on all interfaces failed with "address already in use". Asset subrequests use `http://localhost:3080/assets/...`.
