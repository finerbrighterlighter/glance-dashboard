<div align="center">

<img src="assets/brand/duck_mascot.svg" width="88" alt="Duck mascot">

# Glance Dashboard

A self-hosted start page for research, a small homelab and free time.
It runs on [Glance](https://github.com/glanceapp/glance) with a custom flat-tile look.

[![Glance](https://img.shields.io/badge/glance-v0.8.8-001f5b?style=flat-square)](https://github.com/glanceapp/glance)
[![Docker Compose](https://img.shields.io/badge/docker-compose-2496ed?style=flat-square&logo=docker&logoColor=white)](compose.yaml)
[![Design: Metro](https://img.shields.io/badge/design-Metro-ffdc00?style=flat-square)](#look)
[![Tailscale](https://img.shields.io/badge/network-Tailscale-242424?style=flat-square&logo=tailscale&logoColor=white)](https://tailscale.com/kb/1312/serve)
[![License: MIT](https://img.shields.io/badge/license-MIT-001f5b?style=flat-square)](LICENSE)

<img src="docs/screenshots/home.webp" alt="Home page: AI usage, bookmarks, research impact, research feeds, clock, weather, air quality" width="100%">

</div>

## Contents

- [Pages](#pages)
- [Look](#look)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Repository layout](#repository-layout)
- [Credits and licenses](#credits-and-licenses)

## Pages

The dashboard has four pages. Each page answers one question.

| Page | Question | Main widgets |
|---|---|---|
| **Home** | What needs my attention today? | Search strip, AI usage limits, bookmarks, research impact (OpenAlex), medRxiv and arXiv feeds, clocks, weather, air quality, recent wiki edits |
| **Homelab** | Do my servers and services work? | Server stats, cron job health per host, service checks, What's Up Docker, Cloudflare tunnel and edge traffic, NextDNS, GitHub releases |
| **Fun** | What happened in my hobbies? | MLB scores, the next F1 race, YouTube uploads, ListenBrainz, AniList airing list, xkcd |
| **Norway** | What happens in Trondheim? | Trondheim clock and weather, NOK exchange rates, NRK news, aurora outlook |

<table>
<tr>
<td width="50%"><img src="docs/screenshots/homelab.webp" alt="Homelab page"><br><sub><b>Homelab</b>: server stats, cron jobs and service checks per host. The billing tile is blurred.</sub></td>
<td width="50%"><img src="docs/screenshots/fun.webp" alt="Fun page"><br><sub><b>Fun</b>: MLB, F1, YouTube, ListenBrainz, AniList and xkcd.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshots/norway.webp" alt="Norway page"><br><sub><b>Norway</b>: NRK news, NOK rates, Trondheim weather and the aurora outlook.</sub></td>
<td width="50%" align="center"><img src="docs/screenshots/phone-home.webp" alt="Home page on a phone" width="45%"><br><sub><b>Phone</b>: one column, with page arrows in the bottom bar.</sub></td>
</tr>
</table>

## Look

The look follows the Metro design system. `assets/user.css` holds all of it.

| Rule | Detail |
|---|---|
| Tiles | Every widget is a flat colour tile: navy, yellow, light or white. Tiles touch, with no gaps, rounding or shadows. |
| Colour | No tile touches two or more tiles of its own colour. Red shows only the current page, errors and failures. |
| Type | [Atkinson Hyperlegible](https://www.brailleinstitute.org/freefont/) Next for text and Mono for numbers. The fonts are self-hosted variable files. Text is 16 px, small text is 14 px or more, and titles use weight 700 at most (Calm type). |
| Controls | The search field, Show more, the cron job toggle and the MLB games toggle are raised: 4 px corners and a hard shadow 4 px below and to the left. Buttons have a page colour fill and a navy border. A pressed control moves into its shadow. Controls are 40 px high or more (44 px on touch screens). |
| Schemes | The page follows the light or dark setting of the operating system. There is no switch, and the theme picker is off. |
| States | A thing that is off, old or not available is grey and says so in words. It is never see-through. |
| Charts | Each chart has its main finding in words. No key value shows only on hover. |
| Phones | Arrow buttons step through tabs and columns, because a sideways swipe means back in mobile Safari. |

To give a widget a colour, set `css-class: tile-navy`, `tile-yellow`, `tile-light` or `tile-white` in its YAML.

## Architecture

One repository holds the config for two hosts. The `.env` file on each host decides which services start.

```mermaid
flowchart LR
    subgraph VPS["VPS (dashboard host)"]
        G["Glance :3080"]
        A1["glance-agent"]
        F["Feed collectors (cron)"] -->|JSON files| G
    end
    subgraph Laptop["Laptop (sometimes off)"]
        A2["glance-agent"]
        S["glance-assets :3080"]
    end
    A1 -->|server stats| G
    A2 -->|server stats, over Tailscale| G
    S -->|cron health JSON| G
    G -->|Tailscale Serve| T["Tailnet"]
    G -->|Cloudflare Tunnel + Access| W["Public hostname"]
```

| Part | Role |
|---|---|
| [Glance](https://github.com/glanceapp/glance) | Renders the pages. It runs only on the VPS (compose profile `dashboard`). |
| [glance-agent](https://github.com/glanceapp/agent) | Reports CPU, RAM and disk. It runs on both hosts. |
| Feed collectors | Scripts in a separate repository. They write JSON files that the widgets read. |
| `hosts/fibrilinux/glance-assets` | A small read-only file server for data that only the laptop makes. |

Host names, the tailnet name and all keys come from `.env`. The repository holds no secrets.

## Quick start

1. Clone the repository.

   ```bash
   git clone https://github.com/finerbrighterlighter/glance-dashboard.git glance && cd glance
   ```

2. Copy the example files.

   ```bash
   cp .env.example .env
   cp agent/agent.example.yml agent/agent.yml
   ```

3. Fill in `.env`. Set `COMPOSE_PROFILES=dashboard` on the host that runs Glance. Set the same `AGENT_TOKEN` in `agent/agent.yml`.
4. Start the stack.

   ```bash
   docker compose up -d
   ```

5. Open `http://127.0.0.1:3080`.

Widgets without their API key or data file show an error tile. The rest of the page still works.
[docs/OPERATIONS.md](docs/OPERATIONS.md) covers each key, the deploy flow and known problems.

## Repository layout

```
.
├── compose.yaml                 # glance (profile "dashboard") + glance-agent
├── .env.example                 # every variable the config uses, no values
├── config/
│   ├── glance.yml               # server, theme, page list, head scripts
│   ├── home.yml  homelab.yml  fun.yml  norway.yml
│   └── widgets/<page>/*.yml     # large custom-api widgets, pulled in with $include
├── assets/
│   ├── user.css                 # Metro look
│   ├── fonts/                   # Atkinson Hyperlegible (OFL)
│   └── brand/duck_mascot.svg
├── agent/agent.example.yml      # glance-agent config template
├── hosts/fibrilinux/glance-assets/   # laptop-only data server + systemd unit
└── docs/
    ├── OPERATIONS.md            # hosts, deploy, widget sources, gotchas
    └── screenshots/
```

## Credits and licenses

| Item | License |
|---|---|
| Config, CSS, scripts | [MIT](LICENSE) |
| Atkinson Hyperlegible fonts | SIL Open Font License, see `assets/fonts/*-OFL.txt` |
| Duck mascot | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), from the [duck-mascot](https://github.com/finerbrighterlighter/duck-mascot) kit |
| Glance and glance-agent | Upstream projects by [glanceapp](https://github.com/glanceapp/glance) |
