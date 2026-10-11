# Grocery Price Intelligence Platform

An area-based grocery price comparison platform: pick a product and a
Bengaluru locality, and see the prices available for it from different price
sources (online retailers, grocery platforms, curated entries), with the
lowest price highlighted. Users can also register, log in, and track price
history over time.

All price data shipped with this project is **synthetic/curated seed data**
for course purposes — not scraped, and not a claim about any real retailer's
actual prices. This is labeled in the product itself (homepage, every price
table, the footer).

## Production

- **Website**: https://grocery-price-intelligence.onrender.com
- **API**: https://grocery-price-intelligence-api.onrender.com (Swagger UI at `/docs`)

Both are deployed on Render (frontend as a Static Site, backend as a Web
Service) with a Neon-managed PostgreSQL database. Render's free tier can
cold-start a sleeping service on the first request after inactivity — if the
site seems slow to load the very first time, give it ~20-30 seconds.

## Architecture overview

```
React (Vite + Tailwind, Render Static Site)
        │  REST, credentials: "include"
        ▼
FastAPI (Render Web Service, Docker)
        │  routers → services → repositories
        ▼
PostgreSQL (Neon, managed)
```

Full design detail — product model, database schema, authentication
architecture, and the roadmap — lives in `docs/ARCHITECTURE.md` (system
design) and `docs/DATABASE.md` (schema, migrations, seed data).

## Available features (Phases 1–4)

- Search groceries by name, browse by category, select a Bengaluru area
- Product detail pages: package size, brand, normalized quantity
- Price comparison across sources for a product in an area, lowest price
  clearly flagged (text + highlight, not color alone)
- Historical price charts per source (Recharts), with a per-source toggle
- Register / log in / log out / profile, with a short-lived JWT access
  token kept in memory on the frontend and a rotating httpOnly-cookie
  refresh token on the backend
- Guest browsing: search, categories, comparison, and history work without
  an account; only the profile page requires one
- **Favorites** — save/remove products from a product card or detail page
- **Shopping lists** — create/rename/delete lists; add/remove products; set
  a quantity (number of packages — "Rice 1kg × 5" means 5 packages of the
  1kg product, not 5kg of loose rice)
- **Estimated basket total** for a list in a chosen area, using the latest
  available, non-future-dated price per item — unavailable items are shown,
  never silently dropped
- **Cross-source basket comparison** — "Buy Everything From One Source"
  (per-source totals + coverage) and "Cheapest Among Available Demo Prices"
  (per-item cheapest source + mixed total) — explicitly not described as a
  real-world price guarantee, only an estimate from this project's curated data
- A synthetic/demo-data disclaimer near every price display

Not yet built (later phases): admin dashboard, AI chatbot, price
alerts/prediction, live retailer integrations, maps, user-submitted prices.

## Local development

### Backend

```
cd backend
pip install -r requirements.txt
cp .env.example .env
# fill in DATABASE_URL, TEST_DATABASE_URL, and JWT_SECRET_KEY —
# see docs/DATABASE.md §5.1 for how to generate the last one
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
pytest
```

See `docs/DATABASE.md` for the full schema/migration/seed reference.

### Frontend

```
cd frontend
npm install
cp .env.example .env.local   # defaults to http://localhost:8000, matches the backend above
npm run dev
```

Open `http://localhost:5173`. The backend must be running first, and its
`CORS_ORIGINS` must include `http://localhost:5173` (the default).

To re-verify the full flow in a real browser (no tokens in
localStorage/sessionStorage, the refresh cookie is httpOnly, protected
routes redirect correctly, search/category/area/comparison/history all
work, mobile layout works), with both dev servers running:

```
npx playwright install chromium   # once
node e2e_check.mjs             # Phase 2: auth flow
node e2e_check_browse.mjs      # Phase 3: search/browse/compare/history
node e2e_check_lists.mjs       # Phase 4 part 1: favorites, list items, estimate, compare
node e2e_check_lists_part2.mjs # Phase 4 part 2: rename/delete/persistence/logout/mobile
```

(Phase 4 is split into two shorter independent sessions rather than one long
script — a single long Playwright session against the remote dev database
proved less reliable than two short ones; see the comment at the top of
`e2e_check_lists.mjs`.)

The same checks against the live production deployment:

```
node e2e_check_production.mjs
```

## Environment variables

**Backend** (`backend/.env`, gitignored — see `backend/.env.example`)

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Postgres connection string (dev) |
| `TEST_DATABASE_URL` | A **separate** Postgres database, wiped/reseeded on every `pytest` run |
| `JWT_SECRET_KEY` | Signs access tokens. Required — the app refuses to start without it. Generate with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Use a different value in production than in dev. |
| `APP_ENV` | `local` or `production` — controls refresh-cookie `Secure`/`SameSite` flags (see `docs/ARCHITECTURE.md` §5.4) |
| `CORS_ORIGINS` | Comma-separated allow-list of frontend origins. Never `*` — the refresh cookie requires `credentials: include`, which browsers refuse to pair with a wildcard origin. |
| `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS` | Optional, have sensible defaults (15 / 30) |

**Frontend** (`frontend/.env.local` for dev, a Render env var for prod — see `frontend/.env.example`)

| Variable | Purpose |
|---|---|
| `VITE_API_BASE_URL` | Backend origin. Baked in at **build time** by Vite — set it in Render's Static Site environment, not just locally. Never put backend secrets in a `VITE_*` variable; everything prefixed `VITE_` ships to the browser. |

## Production deployment notes

- Backend (Render Web Service, Docker): runs `alembic upgrade head` on every
  boot, then Uvicorn. Seeding the database is a deliberate one-time manual
  step (`python -m app.seed`, run once via Render's shell) — it must never
  run automatically, since `--reset` would wipe real data on every restart.
- Frontend (Render Static Site): build command `npm install && npm run
  build`, publish directory `dist`. Needs a SPA fallback rewrite
  (`/*` → `/index.html`, configured both via `frontend/public/_redirects`
  and Render's dashboard Redirects/Rewrites rule) — without it, any direct
  link or page refresh on a client-side route like `/products/5` 404s,
  since Render's static file server only knows about files that actually
  exist in the build output.
- CORS: the backend's `CORS_ORIGINS` is set to the frontend's exact Render
  origin — verified via `curl` that the allowed origin gets its exact value
  echoed back in `Access-Control-Allow-Origin`, and an arbitrary origin gets
  no CORS header at all (not a wildcard).
