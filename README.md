# GlobalTrotter — Odoo 19 Travel Planner

A multi-stop travel planning web application built as an Odoo 19.0 addon (`gt_travel`), designed with a warm editorial UI, automatic day-by-day itinerary generation, live FX/weather caching, adventure events, community stories, and an admin analytics dashboard.

## Features

- **Editorial Auth (`auth.py`, `auth_templates.xml`)** — Split-screen Login, Registration (with profile photo upload validation & password strength meter), and Reset Password pages. Post-login lands directly on `/trips/dashboard`. Optional quick-login flags controlled via `ir.config_parameter` (`gt_travel.enable_demo_quick_login`, `gt_travel.enable_admin_quick_login`, admin defaults to `False`).
- **Dashboard & Trip Management** — Personalized welcome, upcoming/previous trips, full trip creation & editing (with stop-date validation and cover image uploads), and curated 5 India + 5 World destinations that auto-generate 3-section itineraries.
- **Itinerary Builder & Views** — Multi-stop builder (`/trips/<id>`), clean list/itinerary view (`/trips/<id>/itinerary`), expandable calendar timeline with inline item editing & drag-to-reorder (`/trips/<id>/calendar`), and global multi-trip calendar (`/calendar`).
- **Budget & Cost Breakdown** — Category breakdowns (`transport`, `stay`, `activities`, `meals`), offline Chart.js visualizations, daily cost averages, and strict overbudget-day alerts (`/trips/<id>/budget`).
- **Discovery & Catalog** — City search with Country & Region filters, cost index, and popularity score (`/explore/cities`); activity search with thumbnails, inline Add-to-Trip / Remove, and custom activity creation (`/explore/activities`).
- **Adventure Events** — 19 curated treks, camps, and expeditions with multi-facet filtering, price slider, sorting, and 1-click trip planning (`/adventures`).
- **Public Sharing & Community** — Read-only share links with social share actions and deep-copy cloning (`/trips/shared/<token>`), plus traveler community stories with likes and sharing (`/community`).
- **Profile & Admin Analytics** — Profile/preferences/saved cities & soft account deactivation (`/my/profile`), role-aware site analytics (`/analytics`), and an admin-only console with trips table, engagement KPIs, Chart.js charts, and user management (`/admin`).

## Tech Stack

- **Platform:** Odoo 19.0 (QWeb, ORM, Controllers, Website, Auth Signup)
- **Database:** PostgreSQL 16
- **Runtime:** Docker Compose
- **Frontend:** SCSS, Vanilla JS, Bootstrap, Chart.js (bundled)
- **External APIs (cached):** Frankfurter FX rates, Open-Meteo weather, OpenStreetMap Nominatim city search

## Project Structure

```text
.
├── compose.yml                  # Odoo 19.0 + PostgreSQL 16 stack
├── .env.example                 # Environment variable template
├── config/
│   └── odoo.conf.example        # Odoo config template (copy to odoo.conf)
└── custom_addons/
    └── gt_travel/
        ├── controllers/         # Web, auth, feature, extra routes & seed data
        ├── data/                # Auth signup & default config data
        ├── models/              # 8 custom ORM models + res.users extension
        ├── security/            # Groups, record rules, ACLs
        ├── static/src/          # Editorial SCSS, JS, and curated photography
        └── views/               # QWeb templates & backend views
```

## Quick Start (Docker)

1. **Copy environment & config templates:**
   ```bash
   cp .env.example .env
   cp config/odoo.conf.example config/odoo.conf
   ```
   Update `POSTGRES_PASSWORD` in `.env` and `admin_passwd` in `config/odoo.conf`.

2. **Start services:**
   ```bash
   docker compose up -d
   ```

3. **Install or upgrade `gt_travel`:**
   ```bash
   docker exec odoohackathon-odoo-1 odoo -d globetrotter -i gt_travel -w <YOUR_POSTGRES_PASSWORD> --stop-after-init --no-http
   ```
   *(Replace `-i` with `-u` when upgrading an existing database.)*

4. **Open in browser:**
   `http://localhost:8069`

## Security Notes

- `.env` and `config/odoo.conf` are excluded via `.gitignore` — never commit real credentials.
- Admin quick-login (`gt_travel.enable_admin_quick_login`) defaults to `False`.
- Password reset emails require an outgoing SMTP server configured in Odoo (**Settings → Technical → Outgoing Mail Servers**).
