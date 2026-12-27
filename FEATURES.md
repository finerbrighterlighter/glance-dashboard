# Feature map: Glance dashboard

As of 2026-12-19. Live at: `https://home.htunteza.com` (Cloudflare Access, then Pocket ID) and `https://oslo.<tailnet>/` (tailnet only). Runs on: oslo (Docker, `127.0.0.1:3080`). One helper runs on fibrilinux: `hosts/fibrilinux/glance-assets`.

## How to check

```bash
# Public hostname: 302 to the Cloudflare Access login when you have no session
curl -s -o /dev/null -w '%{http_code}\n' https://home.htunteza.com/
# Glance itself, and each page: 200
ssh oslo 'curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:3080/api/healthz'
ssh oslo 'for p in home homelab fun norway; do curl -s -o /dev/null -w "$p %{http_code}\n" http://127.0.0.1:3080/$p; done'
# Error tiles per page: 0 is good. A tile with an error shows "ERROR" and the failed request.
ssh oslo 'for p in home homelab fun norway; do echo "$p $(curl -s http://127.0.0.1:3080/api/pages/$p/content/ | grep -c widget-error-header)"; done'
# fibrilinux helper for the "Cron jobs · fibrilinux" tab: 200 (fibrilinux must be on)
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3080/api/healthz
```

The "Works when" column names the tile title that the page shows. Data files come from the feeds project (`~/Sandbox/feeds`, its `FEATURES.md`). Checked on 2026-12-19 with the commands above.

## Features

### All pages

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F01 | Open the dashboard from the internet after sign-in | `https://home.htunteza.com` | Without a session: 302 to the Access login. After sign-in: the Home page. | `compose.yaml`, `config/glance.yml` |
| F02 | Open the dashboard on the tailnet without a login | `https://oslo.<tailnet>/` | HTTP 200 and the Home page. | `compose.yaml` (Tailscale Serve, outside this repo) |
| F03 | Light or dark scheme from the operating system, no switch | every page | With a dark OS setting the page is dark blue-black, the navy tiles are lighter and the yellow tiles are darker. An old `theme` cookie has no effect. | `config/glance.yml` (`theme`), `assets/user.css` |
| F04 | Flat Metro tiles in navy, yellow, light and white, with self-hosted fonts | every widget (`css-class: tile-*`) | No rounding, gaps or shadows on tiles. Text uses Atkinson Hyperlegible. | `assets/user.css`, `assets/fonts/` |
| F05 | Log out ends the Access session and then the Pocket ID session | header (desktop), mobile menu | A click goes to the Access logout, then to the Pocket ID sign-out page. | `config/glance.yml` (`custom-footer`, `document.head`) |
| F06 | Phone: ‹ › buttons in the bottom bar step through columns, then pages | phone bottom bar | The next column shows. At the last column, the next page opens on its first column. | `config/glance.yml` (`document.head`) |
| F07 | Touch screen: ‹ › buttons beside the tabs of each group tile | every group tile with two or more tabs | A tap shows the next or previous tab. With a mouse there are no buttons: the tabs wrap to a second line, so all names show. | `config/glance.yml` (`document.head`) |
| F08 | Phone: other pages load in the background, so a page switch is fast | after page load, on touch screens | The next page shows its tiles at once. | `config/glance.yml` (`document.head`) |
| F52 | Show more says how many rows it opens | every list with "Show more" | "Show more (7)" shows. After a click, "Show less" shows. | `config/glance.yml` (`document.head`) |
| F53 | Keyboard use: skip link, tabs with the Left and Right keys, page menu with Enter | every page | The first Tab key press shows "Skip to the tiles". | `config/glance.yml` (`document.head`), `assets/user.css` |

### Home page (`/home`)

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F09 | Search box that searches the wiki, with shortcuts (`!yt`, `!gh`, `!rd`, `!g`, `!so`, `!chat`, `!chattemp`, `!cl`, `!cc`, `!oc`) | top strip | The title "Search the wiki" shows above the field. Enter opens the wiki search, or the site of the shortcut, in a new tab. | `config/home.yml` |
| F10 | AI usage limits per provider | "AI usage" | Bars show. The mark on a bar shows how much of the time window is gone. "old" beside a name means that its numbers are old. The title opens the usage dashboard. | `config/widgets/home/ai-usage.yml` (feeds `usage/now.json`) |
| F11 | Links to my academic profiles | "Academic Presence" | Google Scholar, ORCID, Scopus and PubMed links show. | `config/home.yml` |
| F12 | Links to my work sites | "Professional/Work" | Portfolio, GitHub, RAMA-CEB and Data Warehouse links show. | `config/home.yml` |
| F13 | Research impact of my works | "Research impact · OpenAlex" | Counts and the year with the most citations show. The title opens `htunteza.com/cited-by`. | `config/widgets/home/research-impact.yml` (feeds `openalex/impact.json`) |
| F14 | New papers in my field and my own papers, one tab each | "Research" group: medRxiv · Epi, arXiv · stat.ME, arXiv · stat.AP + q-bio.PE, My papers | Each tab shows a paper list. | `config/home.yml` (built-in `rss`) |
| F15 | Clocks for Pyinmana, Tokyo and Trondheim | "Clock" | Three times show. | `config/home.yml` |
| F16 | Weather in Bangkok | "Weather" | Today and the next hours show. | `config/home.yml` (built-in `weather`) |
| F17 | Air quality where I live | "Air Quality" | AQI, band and the age of the reading show. Without a reading, the tile says so. | `config/widgets/home/air-quality.yml` (WAQI, direct) |
| F18 | Recent wiki edits | "Wiki · recent" | A list of pages shows. The title opens the wiki recent view. | `config/widgets/home/wiki-recent.yml` (oslo wiki `:3003/static/recent.json`) |

### Homelab page (`/homelab`)

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F19 | CPU, RAM and disk of fibrilinux and oslo | "Server Stats" | Two cards show. The fibrilinux card is red when fibrilinux is off. | `config/homelab.yml`, `agent/` (glance-agent) |
| F20 | VPS account: status, bandwidth, billing, snapshots | "HostHatch · oslo" | The server state shows. | `config/widgets/homelab/hosthatch.yml` (feeds `hosthatch/oslo.json`) |
| F21 | Calendar relay pull state per account | "Calendar relay" | Each account shows its last pull. | `config/widgets/homelab/calendar-relay.yml` (feeds `calendar_relay/status.json`) |
| F22 | DNS queries and block rate | "NextDNS Analytics" | Queries, blocked and block rate show. | `config/widgets/homelab/nextdns.yml` (NextDNS API, direct) |
| F23 | My Tailscale devices and if they are online | "Tailscale Devices" | A device list with names and IP addresses shows. "offline for …" or "update available" shows beside a name. | `config/widgets/homelab/tailscale.yml` (Tailscale API + feeds `tailscale/names.json`) |
| F24 | Cloudflare tunnel state and its routes | "Tunnel · oslo-vps" tab | Tunnel status and routes show. | `config/widgets/homelab/cloudflare-tunnel.yml` (Cloudflare API, direct) |
| F25 | Who signed in through Cloudflare Access | "Access" tab | The last sign-ins show. A Pocket ID alert shows as a red line. | `config/widgets/homelab/cloudflare-access.yml` (Cloudflare API + feeds `pocketid/stats.json`) |
| F26 | Pocket ID sign-ins and alerts | "Pocket ID" tab | Events show. The title opens the Pocket ID audit log. | `config/widgets/homelab/pocket-id.yml` (feeds `pocketid/stats.json`) |
| F27 | Open Cloudflare incidents | "CF Status" tab | "No open incidents", or a list of incidents. | `config/homelab.yml` (Cloudflare status API, direct) |
| F28 | Cron job health on fibrilinux, failures first | "Cron jobs · fibrilinux" tab | Job counts show and "watcher stale" does not show. | `config/widgets/homelab/hosts.yml`, `hosts/fibrilinux/glance-assets/` |
| F29 | Is each fibrilinux service up, and a link to open it | "Services · fibrilinux" tab | Each service shows a green status. | `config/widgets/homelab/hosts.yml` (built-in `monitor`) |
| F30 | Cron job health on oslo, failures first | "Cron jobs · oslo" tab | Job counts show and "watcher stale" does not show. | `config/widgets/homelab/hosts.yml` (feeds `cronwatch/status.json`) |
| F31 | Is each oslo service up, and a link to open it | "Services · oslo" tab | Each service shows a green status. | `config/widgets/homelab/hosts.yml` (built-in `monitor`) |
| F32 | Are the public htunteza.com hosts up | "Services · edge" tab | Each host shows a green status. | `config/widgets/homelab/services-edge.yml` (built-in `monitor`) |
| F33 | The site now feed and its age | "Now feed" tab | Feed fields and their age show. The title opens `now.htunteza.com/now.json`. | `config/widgets/homelab/now-feed.yml` (oslo `:8100/now.json`) |
| F34 | Edge traffic of htunteza.com | "Edge · htunteza.com" tab | Visits, cache, bandwidth, blocked and status codes show. | `config/widgets/homelab/cloudflare-edge.yml` (feeds `cloudflare/edge.json`) |
| F35 | Site visitors | "Visitors · htunteza.com" tab | Visitor counts, the busiest day, top pages and referrers show. | `config/widgets/homelab/goatcounter.yml` (feeds `goatcounter/stats.json`) |
| F36 | Container updates on fibrilinux and oslo | "WUD · fibrilinux", "WUD · oslo" tabs | A list of containers with update state shows. | `config/widgets/homelab/wud.yml` (What's Up Docker API) |
| F37 | New releases of the apps I follow | "Releases" | A release list shows. | `config/homelab.yml` (built-in `releases`) |

### Fun page (`/fun`)

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F38 | Today's MLB games and scores | "Baseball" group, "MLB Today" | Games or "no games" show. "Show all … games" opens the rest when there are more than 6. | `config/widgets/fun/mlb-today.yml` (MLB API, direct) |
| F39 | The next F1 race | "F1" group, "Next Race" tab | Race name and the date and time of each session show. | `config/widgets/fun/f1-next-race.yml` (feeds `f1/next.json`) |
| F40 | F1 driver standings | "F1" group, "Drivers" tab | The table shows. | `config/fun.yml` (feeds `f1/drivers.json`) |
| F41 | F1 team standings | "F1" group, "Teams" tab | The table shows. | `config/fun.yml` (feeds `f1/constructors.json`) |
| F42 | New YouTube uploads from my channels, with a caption badge | "Watch" | Videos show. | `config/widgets/fun/watch.yml` (feeds `youtube/videos.json`) |
| F43 | What I play now and my last listens | "ListenBrainz" | The now-playing line and a list show. | `config/widgets/fun/listenbrainz.yml` (ListenBrainz API, direct) |
| F44 | Next episodes of anime on my list | "Anime Airing" group, "My list" tab | Titles with episode and air time show. | `config/fun.yml` (AniList API, direct) |
| F45 | Next episodes of popular airing anime | "Anime Airing" group, "Popular" tab | Titles with episode and air time show. | `config/fun.yml` (AniList API, direct) |
| F46 | Today's xkcd comic | "xkcd" | The title and the image show. | `config/fun.yml` (xkcd API, direct) |

### Norway page (`/norway`)

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F47 | Trondheim time | "Clock" | One time shows. | `config/norway.yml` |
| F48 | NOK exchange rates to THB, MMK, JPY, USD and EUR | "NOK rate" | Five rates and the update time show. | `config/norway.yml` (open.er-api.com, direct) |
| F49 | NRK news, one tab per feed | "NRK" group: Trøndelag, Toppsaker, Norge, Urix | Each tab shows a news list. | `config/norway.yml` (built-in `rss`) |
| F50 | Trondheim weather | "Trondheim" | Today and the next hours show. | `config/norway.yml` (built-in `weather`) |
| F51 | Aurora outlook for my current place, and the site duck verdict | "Aurora" | Verdict, Kp and clouds show. "What the numbers mean" opens the explanation. | `config/widgets/norway/aurora.yml` (feeds `aurora/aurora.json`, site `now.json`) |

## Status on 2026-12-19

| Row | State |
|---|---|
| F01 | 302 to the Access login (checked). The view after sign-in is `unverified`: it needs a login. |
| F02 to F51 | Each tile title shows on its page (checked through `/api/pages/<page>/content/` on oslo). The look and touch rows (F03 to F08) are `unverified`: no screenshot. |
| F28 | Broken. The "Cron jobs · fibrilinux" tab says "watcher stale". The `glance-assets` user unit on fibrilinux is inactive since 2026-12-06. |
| F29 | "Glance data" shows Server Error for the same reason as F28. |
| F43 | One error at check time: the now-playing request timed out. The ListenBrainz API answered 200 a few seconds later. |

## Not in scope

| Item | Why |
|---|---|
| YNAB budget tile | Removed. Budget data goes to ink (feeds `budget`). `assets/ynab/` is an unused leftover. |
| Research "Overview" tab | Not on the Home page now. feeds still writes `research/overview.json` for the site. |
| Built-in `videos` widget | YouTube feeds return 404 since 2026-10-04. F42 replaced it. |
| `docker-containers` widget | The `monitor` tabs (F29, F31, F32) replaced it, because it showed unreachable containers as green. |
| Glance on fibrilinux or orangefi | Glance runs only on oslo since 2026-11-09. fibrilinux runs glance-agent and the `glance-assets` helper. |
| Data collectors | They are in the feeds project, not in this repository. |
