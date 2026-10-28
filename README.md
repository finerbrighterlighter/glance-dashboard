# Glance Dashboard

Personal Glance dashboard configuration.

This repository is designed to be **cloned and brought up with minimal thought**.

---

## Quick Start (copy & paste)

```bash
mkdir -p ~/containers && cd ~/containers
git clone git@github.com:finerbrighterlighter/glance-dashboard.git glance
cd glance
cp .env.example .env
docker compose up -d
```

Then open Glance in your browser (Glance runs on the host network and listens on port 3080, set by `server.port` in `glance.yml`):
```
http://localhost:3080
```
Clone into `~/containers/glance`: the cron lines below use that path.

---

## One time setup

After copying `.env.example` → `.env`, fill in the required API keys:
- GitHub (releases widget) 
- Tailscale
- Last.fm
- NextDNS
- WAQI (air quality)
- `WUD_URL=127.0.0.1:8083` (Glance uses the host network, so it reaches WUD on its loopback port)

Some widgets read caches written by scripts in `scripts/`. Add them to the host crontab
(they need `tailscale` and `uvx` on the host):
```cron
5 * * * *    ~/containers/glance/scripts/youtube_cache.py    # YouTube RSS feeds are down; yt-dlp instead
15 * * * *   ~/containers/glance/scripts/f1_cache.sh         # f1api.dev is slower than Glance's timeout
*/15 * * * * ~/containers/glance/scripts/tailscale_names.sh  # names for devices shared into the tailnet
*/30 * * * * ~/containers/glance/scripts/aurora_cache.py      # Trondheim aurora outlook (NOAA + Open-Meteo)
*/15 * * * * ~/containers/glance/scripts/cloudflare_cache.py  # htunteza.com edge traffic, rolling 24 h (GraphQL)
*/15 * * * * ~/containers/glance/scripts/goatcounter_cache.py # htunteza.com visitors (GoatCounter API, GOATCOUNTER_TOKEN)
*/15 * * * * ~/containers/glance/scripts/pocketid_cache.py    # Pocket ID audit log (admin key ~/containers/pocket-id/secrets/api_key)
17 */6 * * * ~/containers/glance/scripts/openalex_cache.py  # research impact (OpenAlex, anonymous; citations by citing year)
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

## Pages

Layout chosen 2026-10-06 by a debate between agents arguing from semantic, structural and
cognitive perspectives (cited NN/g and Glance docs/source), judged blind.

| Page | Left / main | Right |
|---|---|---|
| **Home** (landing) | search strip on top; YNAB · Thailand and AI usage side by side; Academic / Professional bookmarks; Research impact (OpenAlex); Research tabs (medRxiv, arXiv stat.ME, arXiv stat.AP+q-bio.PE, My papers) | clock (Pyinmana, Tokyo, Trondheim), Bangkok weather, air quality |
| **Homelab** | server stats, NextDNS, Tailscale devices, Cloudflare tabs (Tunnel, Access logins, Pocket ID audit log, CF Status incidents); Access shows a red line while Pocket ID has non-routine events in the last 7 days | Services (one alphabetical monitor list), Edge traffic and Visitors (htunteza.com), What's Up Docker and releases side by side |
| **Fun** | Baseball (MLB scores, r/baseball) and F1 (next race, drivers, teams, r/formula1) side by side; Watch (YouTube); Korean variety subreddits; r/apple and r/ynab | Last.fm, Anime Airing (AniList: my list, popular), xkcd |
| **Norway** | Trondheim clock, NOK rate (THB, MMK, JPY, USD, EUR) / NRK tabs (Trøndelag, Toppsaker, Norge, Urix) | Trondheim weather, Aurora outlook |

Widgets that read other local projects:
- **Cron jobs** (Homelab, top of the main column) — `assets/cronwatch/status.json`, written every
  30 min by `~/Scripts/cron_watch.sh` (the same checks that send the Telegram alerts). Failed jobs
  show first, with the reason and the start time. A tap opens the list of ok jobs. The header
  turns red with "watcher stale" when the file is older than 45 min.
- **YNAB · Thailand** — `assets/ynab/ynab.json`, written 4x/day by `~/Sandbox/ynab/glance.py`
  (the YNAB dashboard's Now-tab numbers). Title links to the YNAB dashboard (:8086).
- **AI usage** — the usage dashboard's `/api/now` over Tailscale Serve (:8084); the dashboard
  only listens on 127.0.0.1, so Glance cannot use localhost for it.

## Look

`assets/user.css` restyles Glance to match the YNAB and usage dashboards: paper/ink palette
with one gold accent, Newsreader + Karla (self-hosted in `assets/fonts/`), hairlines instead of
cards. The palette is the `theme` block in `config/glance.yml` (dark default, `editorial-light`
preset); with the default theme the page follows the system light/dark setting (CSS media
query mirroring the `editorial-light` values — keep both in sync). Widget-specific styles are
prefixed `.ynab-*`, `.usage-*`, `.aurora-*`, `.yt-*`, `.wud-*`, `*-tailscale`. Nav logo: the duck from htunteza.com.
Log out (Cloudflare Access logout, all *.htunteza.com apps): `branding.custom-footer` holds the link; a `document.head`
script in `glance.yml` copies it to the header's right end (desktop) and a row under "Change theme" in the mobile menu, then hides the footer.
Glance v0.8.7: some functions in the upstream docs (e.g. `FloatOr`, `toUpper`) are not in this release.

---

## Tracked

Tracked in Git:
- `compose.yaml` — deployment definition
- `scripts/` — cache scripts for widgets (see cron above)
- `config/` — Glance configuration:
  - `glance.yml` — theme + page list; `home.yml`, `homelab.yml`, `fun.yml`, `norway.yml` — page layout
  - `widgets/<page>/*.yml` — custom-api widgets over ~25 lines, pulled in with `- $include: widgets/<page>/<name>.yml`.
    Glance drops the `- ` of the include line and only indents the file, so each widget file starts with `- type:`.
    Keep CSS in `assets/user.css`, not in `<style>` blocks inside templates (exception: MLB, whose rules use per-render ids).
- `assets/` — custom CSS (`user.css`), self-hosted fonts and static assets
- `.env.example` — required environment variables (no secrets)

Not tracked:
- `.env` — contains secrets
- runtime data / Docker state
- widget caches (`assets/f1`, `assets/youtube`, `assets/tailscale`, `assets/aurora`, `assets/cronwatch`) and `assets/ynab`

---

## Updating

Pull latest config changes:
```bash
git pull
docker compose up -d
```

---

#### Notes

- `.env` is intentionally ignored by Git
- This repo is meant to be reproducible, not stateful
- If something breaks, delete the folder and redeploy — no data is lost
## Host network (since 2026-10-26)

Glance uses `network_mode: host`. Tailscale 1.104 binds the Tailscale Serve listeners to the `tailscale0` device.
A container on a Docker bridge network cannot reach `https://fibrilinux.tailnet-name.ts.net:<port>`, so its monitor checks failed.
On the host network, the Services monitor probes each Serve-backed service on `http://127.0.0.1:<port>` through `check-url`.
Asset subrequests use `http://localhost:3080/assets/...`.
