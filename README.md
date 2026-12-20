<div align="center">

# GlobalTrotter

### A Multi-Stop Travel Planner Built with Odoo 19

*Warm editorial travel UI meets full-stack Odoo ORM, QWeb templating, live API caching, and Dockerized PostgreSQL — built as a hands-on Odoo practice & hackathon-prep project.*

![Odoo 19.0](https://img.shields.io/badge/Odoo-19.0-714B67?style=for-the-badge&logo=odoo&logoColor=white)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Chart.js](https://img.shields.io/badge/Chart.js-Bundled-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)
![License LGPL-3](https://img.shields.io/badge/License-LGPL--3-0F766E?style=for-the-badge)

[About](#-about-this-practice-project) •
[Features](#-key-features) •
[UI & Design](#-ui--design-philosophy) •
[Routes](#-application-routes) •
[Tech Stack](#-tech-stack) •
[Architecture](#-architecture) •
[Quick Start](#-quick-start-docker)

</div>

---

## About This Practice Project

**GlobalTrotter (`gt_travel`)** is an **Odoo 19.0 practice project** built to explore how far Odoo can go as a custom consumer-facing web application—not just a classic back-office ERP. It exercises core Odoo framework engineering end-to-end inside a single Docker Compose stack:

- Custom **ORM modeling** (8 custom models plus a `res.users` extension) with record rules, security groups, and ACLs.
- Custom **HTTP controllers** overriding authentication flows (`auth_signup`, login redirects) and serving public/authenticated pages.
- **QWeb templates**, custom **SCSS**, and **Vanilla JS** layered over Bootstrap—styled from scratch with a warm editorial interface rather than default website blocks.
- **Resilient external API caching** in PostgreSQL so currency rates, weather, and city metadata keep working offline after syncing.
- **Backend + Frontend duality**: travelers use a bespoke web workspace while administrators get both a custom `/admin` console and standard Odoo backend views.

> **Status:** Practice & learning build (not hardened for public production deployment).

---

## User Journey

```text
  Sign In / Register ──► Dashboard ──► Explore Cities, Activities & Adventures
                                                │
                                                ▼
      Analytics & Admin ◄── Share & Community ◄── Build Itinerary, Timeline & Budget
```

---

## Key Features

### 1. Editorial Authentication & Smart Redirects
Implemented in `auth.py` and `auth_templates.xml`:
- **Split-screen Login, Registration, and Reset Password** pages styled consistently with the app.
- **Registration validation**: profile photo upload validation and a live password-strength meter.
- **Direct post-login flow**: signs users straight into `/trips/dashboard` instead of Odoo's generic website landing page.
- **Configurable quick-login flags** via `ir.config_parameter`:
  - `gt_travel.enable_demo_quick_login`
  - `gt_travel.enable_admin_quick_login` (defaults to `False`)

### 2. Dashboard & Trip Management
- Personalized welcome screen featuring **upcoming** and **previous** trips.
- Full trip **creation and editing** with stop-date validation and custom **cover image uploads**.
- **Curated starter destinations** (5 India + 5 World) that automatically generate structured **3-section itineraries** in one click.

### 3. Multi-Stop Itinerary Builder & Timeline Views
- **Stop-by-stop builder** (`/trips/<id>`) for planning cities, dates, and activities across multi-city routes.
- **Clean read/print itinerary view** (`/trips/<id>/itinerary`) for distraction-free reviewing.
- **Expandable trip calendar timeline** (`/trips/<id>/calendar`) featuring **inline item editing** and **drag-to-reorder**.
- **Global multi-trip calendar** (`/calendar`) aggregating every planned journey in one view.

### 4. Budget & Cost Breakdown
- Cost tracking split across four core categories: `transport`, `stay`, `activities`, and `meals`.
- **Offline Chart.js visualizations** bundled directly in static assets (no CDN dependency).
- Automatic **daily cost averages** and **strict overbudget-day alerts** (`/trips/<id>/budget`).

### 5. Discovery, Catalog & Adventure Events
- **City Explorer (`/explore/cities`)**: search and filter by **Country** and **Region**, complete with cost index and popularity score.
- **Activity Explorer (`/explore/activities`)**: thumbnail-rich search with inline **Add-to-Trip / Remove** actions and **custom activity creation**.
- **Curated Adventures (`/adventures`)**: **19 treks, camps, and expeditions** with multi-facet filtering, interactive price slider, sorting, and **1-click trip planning**.

### 6. Public Sharing & Traveler Community
- **Shareable read-only trip links** (`/trips/shared/<token>`) with social share actions and **deep-copy cloning** into a visitor's own account.
- **Community feed** (`/community`) showcasing traveler stories with likes and sharing.

### 7. Profile, Analytics & Admin Console
- **Traveler Profile (`/my/profile`)**: manage profile details, preferences, saved cities, and **soft account deactivation**.
- **Role-aware Analytics (`/analytics`)**: insights scoped to the active user's permissions.
- **Admin Console (`/admin`)**: admin-only hub with a full trips table, engagement KPIs, Chart.js charts, and user management—alongside Odoo's native backend views.

---

## UI & Design Philosophy

Rather than relying on Odoo's drag-and-drop Website Builder themes (which write database overrides and limit dynamic logic), the entire frontend is authored directly inside `custom_addons/gt_travel/`:

- **Warm Editorial Aesthetic** — Curated photography, clean editorial typography, soft neutral surfaces, and structured card hierarchies built in custom **SCSS** on top of **Bootstrap**.
- **Split-Screen Auth Experience** — Dedicated authentication layouts stripped of default website header/footer chrome.
- **Purpose-Built Interactive Views** — Drag-to-reorder timelines, inline activity actions, multi-facet filters, and price sliders powered by lightweight **Vanilla JS** (no heavy SPA build step required).
- **Offline-Ready Visuals** — Bundled **Chart.js** and local curated photography inside `static/src/` ensure dashboards, budgets, and adventure cards render smoothly even without internet access.
- **Clean Separation of Concerns** — Travelers interact solely with the editorial web interface while admins retain full access to `/admin` and Odoo's native backend (`/odoo`).

---

## Application Routes

| Area | Route | Access | Description |
| :--- | :--- | :--- | :--- |
| **Auth** | `/web/login` | Public | Split-screen Login (optional quick-login via config) |
| **Auth** | `/web/signup` | Public | Registration with photo validation & strength meter |
| **Auth** | `/web/reset_password` | Public | Password reset request (requires SMTP) |
| **Home** | `/trips/dashboard` | Auth | Welcome view, upcoming/past trips & curated destinations |
| **Trips** | `/trips/<id>` | Owner / Admin | Multi-stop trip & itinerary builder |
| **Trips** | `/trips/<id>/itinerary` | Owner / Admin | Clean structured itinerary list view |
| **Trips** | `/trips/<id>/calendar` | Owner / Admin | Expandable timeline with inline edit & drag-to-reorder |
| **Trips** | `/trips/<id>/budget` | Owner / Admin | Category breakdown, Chart.js visuals & overbudget alerts |
| **Calendar** | `/calendar` | Auth | Global multi-trip calendar |
| **Discovery** | `/explore/cities` | Auth / Public* | City search by Country, Region, cost index & popularity |
| **Discovery** | `/explore/activities` | Auth / Public* | Activity catalog with Add-to-Trip & custom creation |
| **Adventures** | `/adventures` | Auth / Public* | 19 treks, camps & expeditions with 1-click planning |
| **Social** | `/trips/shared/<token>` | Public (token) | Read-only shared itinerary with clone & social share |
| **Social** | `/community` | Auth / Public* | Traveler stories with likes and sharing |
| **Account** | `/my/profile` | Auth | Preferences, saved cities & soft deactivation |
| **Insights** | `/analytics` | Role-aware | Site and trip analytics scoped by user role |
| **Admin** | `/admin` | Admin | Custom console: trips table, KPIs, charts & users |
| **Backend** | `/odoo` | Admin / Internal | Native Odoo 19 backend views |

*\*Exact public vs. signed-in visibility is governed by `gt_travel` controller auth decorators and `security/` record rules.*

---

## Tech Stack

| Layer | Technology | Role in GlobalTrotter |
| :--- | :--- | :--- |
| **Application Framework** | **Odoo 19.0** | QWeb templates, ORM, HTTP Controllers, `website`, `auth_signup` |
| **Database** | **PostgreSQL 16** | Primary relational store & offline cache for external API payloads |
| **Runtime & Containerization** | **Docker Compose** | Reproducible local stack (`odoo` + `db`) |
| **Styling & Layout** | **SCSS + Bootstrap** | Warm editorial design system & responsive layouts |
| **Client Interactivity** | **Vanilla JavaScript** | Password meter, drag-to-reorder timeline, filters, sliders, inline actions |
| **Data Visualization** | **Chart.js (bundled)** | Budget category charts & admin analytics KPIs (works offline) |
| **FX Rates API (cached)** | **Frankfurter** | Multi-currency exchange rate fetching with DB caching |
| **Weather API (cached)** | **Open-Meteo** | Live city forecasts cached locally in PostgreSQL |
| **Geocoding / Cities (cached)** | **OpenStreetMap Nominatim** | City search & geographic metadata enrichment |

---

## Architecture

```mermaid
flowchart LR
    Browser["Browser<br/>(Editorial SCSS + Vanilla JS + Chart.js)"] -->|HTTP / QWeb| Odoo["Odoo 19.0 Addon (gt_travel)<br/>Controllers & Security Rules"]
    Odoo -->|ORM| PG[("PostgreSQL 16<br/>8 Custom Models + res.users<br/>+ Cached API Data")]
    Odoo -.->|On Sync| FX["Frankfurter FX API"]
    Odoo -.->|On Sync| Weather["Open-Meteo Weather API"]
    Odoo -.->|On Search| Geo["OSM Nominatim API"]
```

---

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

---

## Quick Start (Docker)

### 1. Create local environment and config files

**Bash (Linux / macOS / Git Bash):**
```bash
cp .env.example .env
cp config/odoo.conf.example config/odoo.conf
```

**PowerShell (Windows):**
```powershell
Copy-Item .env.example .env
Copy-Item config/odoo.conf.example config/odoo.conf
```

Open both files and set your own `POSTGRES_PASSWORD` (in `.env`) and `admin_passwd` (in `config/odoo.conf`).

### 2. Start the stack

```bash
docker compose up -d
```

### 3. Install `gt_travel`

```bash
docker exec odoohackathon-odoo-1 odoo -d globetrotter -i gt_travel -w <YOUR_POSTGRES_PASSWORD> --stop-after-init --no-http
```

> **Note:** Replace `-i` with `-u` when upgrading an existing `globetrotter` database. If your project folder has a different name, check the container name with `docker ps` first.

### 4. Launch in your browser

- **Web App / Login:** `http://localhost:8069` *(post-login lands on `/trips/dashboard`)*
- **Admin Console:** `http://localhost:8069/admin` *(admin accounts)*
- **Odoo Backend:** `http://localhost:8069/odoo` *(admin/internal accounts)*

---

## Configuration & System Parameters

Control optional login helpers inside Odoo (**Settings → Technical → Parameters → System Parameters**):

| Key (`ir.config_parameter`) | Default | Purpose |
| :--- | :--- | :--- |
| `gt_travel.enable_demo_quick_login` | Optional | Toggles the Demo account quick-login option on `/web/login` |
| `gt_travel.enable_admin_quick_login` | `False` | Keeps Admin quick-login disabled unless explicitly enabled for local practice |

### Useful Development Commands

```bash
# Restart Odoo after Python-only (.py) changes
docker compose restart odoo

# Upgrade module after XML / SCSS / JS / model changes
docker exec odoohackathon-odoo-1 odoo -d globetrotter -u gt_travel -w <YOUR_POSTGRES_PASSWORD> --stop-after-init --no-http
docker compose restart odoo

# Follow live Odoo logs
docker compose logs -f odoo

# Stop containers (keeps PostgreSQL volume intact)
docker compose down
```

---

## Security Notes

- **Secrets stay local:** `.env` and `config/odoo.conf` are excluded via `.gitignore` — never commit real database or admin passwords.
- **Admin quick-login is off by default:** `gt_travel.enable_admin_quick_login` defaults to `False` so admin shortcuts are not exposed unintentionally.
- **Password resets require SMTP:** Configure an outgoing mail server under **Settings → Technical → Outgoing Mail Servers** before testing `/web/reset_password` email delivery.
- **Practice scope:** If exposing port `8069` externally for demos (via tunneling or reverse proxy), configure `proxy_mode = True` and `list_db = False` in `config/odoo.conf` and use strong passwords on all seeded/demo accounts.

---

## License & Author

- **License:** [LGPL-3](https://www.gnu.org/licenses/lgpl-3.0.html) (standard Odoo addon license)
- **Author:** Parth Athu