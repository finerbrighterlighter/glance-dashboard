# Operations

Operations notes for this Glance setup: hosts, deploy, widgets, look and gotchas. The public overview is the [README](../README.md).

This repository is designed to be **cloned and brought up with minimal thought**.

Since 2026-11-09 the dashboard runs on **oslo** (HostHatch VPS, `ssh oslo`; plan `~/Sandbox/vps/CLAUDE.md`).
It ran on orangefi (Orange Pi) from 2026-10-29 to 2026-11-09. **fibrilinux** (the laptop) runs only `glance-agent`
and is up only at times. The `.env` file on each host decides which services start.

```
oslo:       glance (profile "dashboard") + glance-agent   ──► https://oslo.<tailnet> (tailnet)
                                                           ──► https://home.htunteza.com (Cloudflare tunnel oslo-vps + Access)
fibrilinux: glance-agent only; widget data that only the laptop makes is served by hosts/fibrilinux/glance-assets (:3080)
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
| `OSLO_CHECK`, `FIBRILINUX_CHECK` | on oslo: `OSLO_CHECK=http://127.0.0.1` (Glance's own host), `FIBRILINUX_CHECK=https://fibrilinux.<tailnet>` |
| `AGENT_TOKEN` | Shared glance-agent token (same on both hosts; also in `agent/agent.yml`) |
| `CF_TUNNEL_ID_OSLO` | Cloudflare tunnel ID of `oslo-vps` for the one Tunnel tab (the tunnels `fibrilinux` and `orangefi` were deleted 2026-11-09) |
| GitHub, Tailscale, Last.fm, NextDNS, WAQI, Cloudflare, GoatCounter keys | Widget APIs |
| `HOSTHATCH_API_KEY` | Read-only HostHatch API key for the HostHatch widget. The HostHatch collector moved to `~/Sandbox/feeds` on 2026-11-11 and reads its own copy from `~/Sandbox/feeds/env` (set it with `~/Sandbox/feeds/collectors/set_hosthatch_key.sh`). |

Some widgets read caches that the collectors of `~/Sandbox/feeds` write to `~/feeds/<name>/` on oslo
(moved out of this repo on 2026-11-11). `compose.yaml` mounts each data folder at its old path
`/app/assets/<name>`, so the widget URLs did not change. The cron lines, the collector list, and the
secrets file are in `~/Sandbox/feeds` (`crontab.txt`, `registry.json`, `env`).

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
| Widgets whose data exists only on fibrilinux read it there | `cronwatch` (fibrilinux tab) and WUD (fibrilinux tab) use `${FIBRILINUX_CHECK}`; when the laptop is down they show errors. `ai-usage` reads data on oslo (usage data is pushed there from fibrilinux). The YNAB widget was retired on 2026-11-30. |
| Glance expands `${VAR}` inside YAML comments too | Never write a placeholder such as `${X}` in a comment. A missing variable stops Glance from starting. |

---

## Pages

Layout chosen 2026-10-06 by a debate between agents arguing from semantic, structural and
cognitive perspectives (cited NN/g and Glance docs/source), judged blind. Homelab was rebuilt for two hosts on 2026-10-29
and moved to the hosts oslo + fibrilinux on 2026-11-09.

| Page | Left / main | Right |
|---|---|---|
| **Home** (landing) | search strip on top; AI usage; Academic / Professional bookmarks; Research impact (OpenAlex); Research tabs (medRxiv, arXiv stat.ME, arXiv stat.AP+q-bio.PE, My papers) | clock (Pyinmana, Tokyo, Trondheim), Bangkok weather, air quality, Wiki · recent |
| **Homelab** | server stats (Fibrilinux and Oslo cards from glance-agent), HostHatch, Calendar relay, NextDNS, Tailscale devices, Cloudflare tabs (Tunnel · oslo-vps, Access logins, Pocket ID audit log, CF Status incidents) | one column per host (`hosts.yml`: Cron jobs and Services tabs; fibrilinux tab: Duck Station · admin, FossFlow, Glance data, Meridian, Mermaid, OmniTools, OpenCode, Shelfmark, Stirling PDF, What's Up Docker; oslo tab: Audiobookshelf, Calibre-Web, Debrid Media Manager, Duck Station · now.json, Glance, GoLink, Ink, Koito, Koito Admin, Multi-Scrobbler, Pocket ID, Usage Dashboard, What's Up Docker, Wiki, Wiki MCP), edge tabs (`services-edge.yml`: public hosts and Workers incl. the Duck Station beta, admin and now.json; `now-feed.yml`: Now feed; Edge traffic; Visitors), WUD tabs per host and releases |
| **Fun** | Baseball (MLB scores, r/baseball) and F1 (next race, drivers, teams, r/formula1) side by side; Watch (YouTube); Korean variety subreddits; r/apple and r/ynab | Last.fm, Anime Airing (AniList: my list, popular), xkcd |
| **Norway** | Trondheim clock, NOK rate (THB, MMK, JPY, USD, EUR) / NRK tabs (Trøndelag, Toppsaker, Norge, Urix) | Trondheim weather, Aurora outlook |

Widgets that read other local projects:

| Widget | Source |
|---|---|
| **Cron jobs** (one tab per host) | `assets/cronwatch/status.json`, written every 30 min by `~/Scripts/cron_watch.sh` on each host (the same checks that send the Telegram alerts). Failed jobs show first, with the reason and the start time. The header turns red with "watcher stale" when the file is older than 45 min. |
| **Now feed** (edge group, Homelab) | duck_station's `now.json` from Caddy `duck-now` on oslo (`${OSLO_CHECK}:8100/now.json`, public at `now.htunteza.com`), written by the oslo timers `htb-now-listening` (5 min) and `htb-now-hourly`. One line per section with its `fetched_at` age. A line turns red when the last try failed (`ok` false) or the data is old (Listening over 15 min, the hourly sections over 2 h 10 min). Since 2026-12-04 also Top artist (with its source, koito or listenbrainz). Audiobooks are part of Reading (no separate Audiobook line); Reading also turns red when one source fails ("AniList failing", "books failing", "audiobooks failing"). Alarms: oslo cron_watch `duck_now` and `cf_now`. |
| **Calendar relay** (Homelab, left column, under HostHatch) | `assets/calendar_relay/status.json` (bind mount of `~/feeds/calendar_relay` on oslo), written by `~/Sandbox/calendar_relay/run.sh` (oslo cron `:07` hourly). One line per account: short name (the domain label after `@`), OK or FAIL, last good pull, event count. A failed pull also shows its error text. One line per written feed. A line turns red when the pull failed, the last good pull is older than 2 h, or a feed was not written. The header turns red with "stale" when the file is older than 2 h. The file holds no secrets. The tile never shows the feed URL or token. |
| **AI usage** | `assets/usage/now.json`: a copy of the usage dashboard's `/api/now` on oslo (:8084, data pushed from fibrilinux), refreshed every 5 min on oslo by `~/Sandbox/feeds/collectors/usage_cache.py`; `updated_at` comes from `providers.*.last_ok` (data age, not request time); shows "last updated … ago", red after 15 min; `groups` per provider, drawn one line per limit: provider, limit, bar, % (reset and pace details stay on the usage dashboard) |
| **Wiki · recent** | `static/recent.json` of the wiki reader on oslo (`${OSLO_CHECK}:3003`), written on every wiki build by `~/Sandbox/wiki_web/recent.py`: the 5 pages edited last (same mtime sorts by title A-Z). Each row links to `https://wiki.htunteza.com/<slug>`. |
| **Server stats** | `glance-agent` on each host (:27973, token `AGENT_TOKEN`) |
| **What's Up Docker** (one tab per host: fibrilinux, oslo) | each host's WUD (:8083). oslo pins WUD to the digest fibrilinux runs (compose copied from orangefi): WUD 9.6.0+ needs an admin login, and the widget calls the API without auth. |

## Look

`assets/user.css` restyles Glance in the Metro system (since 2026-12-04; rules in `~/Sandbox/metro/METRO.md`, colours from `~/Sandbox/metro/tokens.css`).
Every widget is a flat colour tile. Tiles touch each other, with no gaps, no rounding and no shadows.
The board runs full bleed under a yellow top bar. Red is a signal only (current page, errors, failures, over-limit values).
Fonts: Atkinson Hyperlegible Next for text and Atkinson Hyperlegible Mono for numbers (self-hosted in `assets/fonts/`).

| Item | Where |
|---|---|
| Tile colour of a widget | `css-class: tile-navy \| tile-yellow \| tile-light \| tile-white` in the page or widget YAML. A widget without a class is light. Widgets inside a group take the group's colour. |
| Colour rule | No tile touches 2 or more tiles of its own colour. Check each page at desktop and phone width after a change. |
| Light and dark | `user.css` follows the OS (`prefers-color-scheme`). Glance has one theme and `disable-picker: true`, so it ignores an old `theme` cookie. Print stays light. |
| Browser bar | Two `theme-color` tags. Glance writes the light one from `background-color`; the `document.head` script limits it to light and adds the dark one. |
| Tile variables | `--t-*` per tile class in `user.css`, mapped onto Glance's `--color-*` variables |

Widget-specific styles are
prefixed `.usage-*`, `.aurora-*`, `.yt-*`, `.wud-*`, `.cronwatch-*`. Nav logo: the duck from htunteza.com.
Log out (Cloudflare Access logout, all *.htunteza.com apps): `branding.custom-footer` holds the link; a `document.head`
script in `glance.yml` copies it to the header's right end (desktop) and a row under the page links in the mobile menu, then hides the footer.
Glance v0.8.7: some functions in the upstream docs (e.g. `FloatOr`, `toUpper`) are not in this release.
Touch screens: ‹ › buttons sit beside every tab bar of a group widget (Glance only switches on a tap of the tab
title, and a sideways swipe means back/forward in mobile Safari). The script in `glance.yml` clicks the previous or
next `[role="tab"]`, so Glance's own tab logic runs. It depends on the class `widget-group-header` and the ARIA roles
`tablist`/`tab` with `aria-selected`. After a Glance update, check once on a phone: if Glance renamed those, the
buttons do not appear and tapping still works. Styles: `.tab-arrow` in `assets/user.css`.

The same script gives names and states to parts that Glance leaves without them: the search field, the count and the
open state of Show more (`.expand-toggle-button`), the keys of the tab bars, the marks of the phone bar, and the skip
link. After a Glance update, check that "Show more" still has its number.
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
- `hosts/fibrilinux/glance-assets/` — the fibrilinux data server (`server.py`, systemd unit, `CLAUDE.md`). It serves the widget data that only the laptop makes on `:3080`. The unit is symlinked into `~/.config/systemd/user/`
- `config/` — Glance configuration:
  - `glance.yml` — server, theme + page list; `home.yml`, `homelab.yml`, `fun.yml`, `norway.yml` — page layout
  - `widgets/<page>/*.yml` — custom-api widgets over ~25 lines, pulled in with `- $include: widgets/<page>/<name>.yml`.
    Glance drops the `- ` of the include line and only indents the file, so each widget file starts with `- type:`.
    A YAML anchor works only inside one file: shared templates (cron, tunnel, WUD) stay in a single file.
    Keep CSS in `assets/user.css`, not in `<style>` blocks inside templates (exception: MLB, whose rules use per-render ids).
- `assets/` — custom CSS (`user.css`), self-hosted fonts and static assets
- `.env.example` — required environment variables (no secrets)

Not tracked:
- `.env` and its backups (`.env.*`) — contain secrets
- `agent/agent.yml` — contains the agent token
- runtime data / Docker state
- widget caches (`assets/f1`, `assets/youtube`, `assets/tailscale`, `assets/aurora`, `assets/cloudflare`,
  `assets/goatcounter`, `assets/openalex`, `assets/pocketid`, `assets/usage`, `assets/cronwatch`, `assets/hosthatch`, `assets/research`) and `assets/ynab`

---

## Updating

The fibrilinux copy is the source of truth. The oslo copy is a git checkout that accepts pushes (`receive.denyCurrentBranch updateInstead`, since 2026-12-06).

```
fibrilinux ~/containers/glance (edit + commit)
   ├── git push origin main ──► GitHub glance-dashboard (offsite history)
   └── git push oslo main   ──► oslo ~/containers/glance (working tree updates in place)
```

1. Edit and commit on fibrilinux.
2. Run `git push oslo main`. Glance reloads changed config files by itself.
3. Run `git push origin main`.
4. After a change to `compose.yaml` or `.env`, run `ssh oslo 'cd ~/containers/glance && docker compose up -d'`.

The push to oslo fails when a tracked file on oslo has local edits. Do not edit on oslo. If an oslo edit exists, copy it to fibrilinux with `scp`, commit it there, then run `ssh oslo 'cd ~/containers/glance && git checkout -- .'` and push again.

If a push adds a new `$include` widget file and Glance logs "Error watching config files", run `ssh oslo docker restart glance`.

The cache scripts are not in this repo. They live in `~/Sandbox/feeds` and run from cron on oslo.

---

#### Notes

- `.env` is intentionally ignored by Git
- This repo is meant to be reproducible, not stateful
- If something breaks, delete the folder and redeploy — no data is lost

## Host network (since 2026-10-26)

Glance and glance-agent use `network_mode: host`. Tailscale 1.104 binds the Tailscale Serve listeners to the
`tailscale0` device, so a container on a Docker bridge network cannot reach `https://<host>.<tailnet>:<port>`.
On the host network, Glance probes local services on `http://127.0.0.1:<port>` and the other host over the tailnet.
Glance binds `127.0.0.1` only (since 2026-10-29): Tailscale Serve holds `:3080` on the tailnet address, and a bind
on all interfaces failed with "address already in use". Asset subrequests use `http://localhost:3080/assets/...`.
