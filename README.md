# CropValue

![CropValue — Explore crop prices. Compare markets. Track trends.](frontend/public/brand/cropvalue-logo.webp)

**Explore crop prices. Compare markets. Track trends.**

CropValue is the public name of this project (formerly "Karnataka Agricultural Market
Intelligence"; renamed 2026-10-27). The Render hostnames, the repository name and internal package
names predate the rename and are unchanged; the phase handover documents keep the names used at the
time.

**Brand assets.** The supplied logo is `frontend/public/logo.png` (2132×738). The website never
loads it directly. `node scripts/generate-brand-assets.mjs` (run from `frontend/`) derives
everything else from it, locally in a headless Chromium canvas:
- `public/brand/cropvalue-mark.webp`: the round emblem with a transparent background (6 KB), used
  in the navbar, footer and account pages.
- `public/favicon.ico`, `favicon-16.png` and `favicon-32.png`.
- `public/apple-touch-icon.png`.
- `public/brand/cropvalue-logo.webp`: the full logo for this README.

The "CropValue" wordmark on the site is live text in the logo's colours (the `brand` colour group
in `tailwind.config.js`).


A platform for exploring **real** reported wholesale (mandi) prices for
agricultural commodities across Karnataka's APMC markets: browse markets
and commodities, compare prices across markets, view price history, and
(with an account) track specific commodities/markets on a watchlist.

All price data on this site is **real**, sourced from the community
[Mandi Price API](https://github.com/shrinivas-sn/mandi-api) (CC
BY-NC-SA 4.0), which in turn sources it from the Government of India's
[data.gov.in](https://data.gov.in) open data portal — not synthetic, not
scraped by this project directly, and not retail/consumer prices (these
are wholesale trade prices reported at APMC markets). See
`docs/AGRI_API_CONTRACT.md` for the full endpoint reference and
`docs/PHASE_7_HANDOVER.md` / `docs/PHASE_8_HANDOVER.md` for the project's
phase-by-phase history.

## Production

- **Website**: https://grocery-price-intelligence.onrender.com
- **API**: https://grocery-price-intelligence-api.onrender.com (Swagger UI at `/docs`)

(Hostnames predate the Phase 8 rename to an agriculture-only product and
were kept as-is to avoid an unnecessary Render service migration — see
`docs/PHASE_8_HANDOVER.md`.) Both are deployed on Render (frontend as a
Static Site, backend as a Web Service) with a Neon-managed PostgreSQL
database. Render's free tier can cold-start a sleeping service on the
first request after inactivity — if the site seems slow to load the very
first time, give it ~20-30 seconds.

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

Full design detail lives in `docs/ARCHITECTURE.md` (system design),
`docs/DATABASE.md` (schema, migrations, seed data), and
`docs/AGRI_API_CONTRACT.md` (the agricultural API contract).

## Features

- **Dashboard** (the site's homepage): live observation counts,
  district/market coverage, and an honest freshness banner (never claims
  the data is "live" — shows the actual latest reported date and how many
  days old it is)
- **Market and commodity explorers** — district filter, search, real
  server-side pagination on price listings, discovery sorting (by name,
  crawl status, district, or market-count), and *combined* filters on the
  detail pages — a market's prices can be narrowed by commodity, and a
  commodity's prices by district and/or market, all backed by the same
  `/agri/prices/latest` endpoint's existing (not invented) query params
- **Mandi minimum/maximum/modal prices** — every observation shows
  `min_price`/`max_price`/`modal_price` alongside market, district,
  commodity, variety, grade, and the actual reporting date, exactly as
  reported by the source (never silently corrected)
- **Market-wise comparisons** — pick a commodity, compare modal prices
  across every market that reported it, with the reporting date shown
  per row so differing dates are disclosed, not hidden
- **Commodity price history** — charts support market-specific raw
  observations or a state-wide daily average when no market is selected,
  clearly labeled either way; only real stored observations are plotted,
  never interpolated or invented points
- **Reporting dates and freshness** — every price view shows its
  `arrival_date`, the dashboard's freshness banner shows
  `days_since_latest_observation` computed server-side, and attribution
  (source + licence) appears on every page
- **Anomaly flags** — observations where the modal price falls outside
  the reported min/max are flagged visibly (e.g. `AnomalyBadge`), never
  hidden or corrected
- **Price-movement trend indicator** — on the history chart, a plain
  "latest vs. previous report" percentage/direction with the two real
  dates compared; shown only when both points exist, never divides by a
  zero previous price, and never implies prediction or causation
- **CSV export** — client-side only (no new backend endpoint): export a
  market's or commodity's filtered price table, or a history chart's
  series, as a real CSV of exactly the observations already fetched
- **Partial-coverage disclosure** — the dashboard shows exactly how many
  of the known Karnataka markets are fully crawled vs. not yet attempted;
  the UI never claims full coverage unless the backend confirms it
- **Authenticated watchlist** — track specific commodities, markets, or
  commodity-at-market pairs; requires an account (register/login), same
  JWT-access-token + rotating-httpOnly-refresh-cookie auth as the rest of
  the site

Data is ingested by an **admin-only, manually-triggered** endpoint
(`POST /agri/admin/ingest`) — there is no scheduled/automatic ingestion,
and triggering it repeatedly is rate-limited by the upstream source, not
just this app (see the Phase 6C–6M reports for the observed behavior and
the checkpoint/resume mechanism that makes repeated runs safe).

### Legacy grocery backend (not on the public site)

Phases 1–4 built an unrelated synthetic-data grocery price comparison
feature (products, categories, areas, favorites, shopping lists, basket
comparisons). As of Phase 8 **the public website no longer exposes any
grocery UI** — the product is agriculture-only. The grocery backend
code, database tables, and all previously-seeded data remain intact and
untouched (nothing was deleted), since the agricultural feature shares
the same auth system, deployment, and several infrastructure pieces. All
legacy grocery frontend URLs (`/products`, `/categories/:id`, `/compare`,
`/favorites`, `/shopping-lists`, etc.) redirect to the homepage. The
grocery-specific frontend pages/components also remain in the repo
(unrouted, not deleted) and the grocery backend API/tests are unaffected
and still pass — see `docs/PHASE_8_HANDOVER.md` for the exact rationale.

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

To re-verify the full flow in a real browser, with both dev servers running:

```
npx playwright install chromium   # once
node e2e_check_agri.mjs            # agri dashboard/explorers/compare/history/watchlist,
                                    # legacy grocery URL redirects, no-grocery-content checks
node e2e_check_agri_phase3.mjs     # combined filters + pagination reset, trend indicator
                                    # (happy path + edge cases via route interception),
                                    # CSV export (real triggered download + RFC 4180
                                    # escaping), market/commodity discovery sorting
```

Both require the dev database to already have real agri data in it,
including a market literally named "APMC Hubballi" and a commodity
matching "Onion" (both present after any real ingestion run — see the
feature section above) — neither generates or mocks the underlying data
itself (though `e2e_check_agri_phase3.mjs` does use Playwright route
interception for a few specific, hard-to-naturally-reproduce trend edge
cases — see the comment at the top of that file), and both fail outright
rather than skip if the database is empty.

The same checks against the live production deployment:

```
E2E_BASE_URL=https://grocery-price-intelligence.onrender.com node e2e_check_agri.mjs
```

`e2e_check_agri_phase3.mjs` also respects `E2E_BASE_URL` and makes no
mutating request against the real backend (its route-interception steps
only ever stub the GET responses on freshly-opened pages), so it's safe
to point at production too once production has matching real data.

`e2e_check.mjs`, `e2e_check_browse.mjs`, `e2e_check_lists.mjs`,
`e2e_check_lists_part2.mjs`, and `e2e_check_production.mjs` are retained
in the repo but **test the removed grocery UI** (Phases 2–4) — they are
no longer part of the regression suite for the public site and will fail
if run, since that UI is intentionally no longer reachable. They're kept
only as a historical record of the grocery frontend's own verification;
the grocery *backend* API itself is still verified by `backend/tests/`.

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
| `MANDI_API_BASE_URL` | Optional. Base URL for the agricultural data source — the upstream API is keyless, so this is a plain config value, not a secret. Defaults to the real public instance. |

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
  link or page refresh on a client-side route 404s, since Render's static
  file server only knows about files that actually exist in the build
  output.
- CORS: the backend's `CORS_ORIGINS` is set to the frontend's exact Render
  origin — verified via `curl` that the allowed origin gets its exact value
  echoed back in `Access-Control-Allow-Origin`, and an arbitrary origin gets
  no CORS header at all (not a wildcard).
- Agricultural data migrations (`0004`–`0007`) run automatically via the
  same `alembic upgrade head` step as everything else — no separate
  migration process. Actually populating real price data is a deliberate,
  separate, **manual** step (an admin user calling
  `POST /agri/admin/ingest`, one run at a time — see the feature section
  above); it must never be wired into deploy/boot, both because it's
  rate-limited by the upstream source and because an automatic call on
  every restart would be wasteful and could get the deployment's IP
  rate-limited.
- **Rollback**: every agri migration has a tested `downgrade()`. If one is
  ever rolled back, `agri_price_observations` and
  `agri_market_crawl_status` hold real, slowly-and-expensively-collected
  data that is not reconstructible on demand, so don't drop those tables
  without a deliberate, separate decision. If a Phase 8 frontend deploy
  causes a critical regression, the rollback is a plain `git revert` of
  the Phase 8 frontend commit (routing/nav/copy only — no schema change)
  followed by a redeploy; it does not touch any database.
- **Current production status (as of Phase 8):** migrations `0004`–`0007`
  are applied and all agricultural endpoints are live and verified
  working, but production has **zero** agricultural observations — no
  ingestion run has ever been triggered there. This is because no
  production user has the `admin` role: that role can only be set directly
  in the database (there is no self-service promotion endpoint, and
  creating one would weaken authentication, which this project explicitly
  avoids), and this project's `.env`-configured `DATABASE_URL` always
  points at a separate dev database, never production's — confirmed
  behaviorally, since dev has 15,600+ real observations while production
  consistently reports zero. To populate real production data, someone
  with access to Render's shell for the backend service must promote a
  registered user to `admin` directly in the database (e.g.
  `UPDATE users SET role='admin' WHERE email='...'`), then call
  `POST /agri/admin/ingest` as that user. See `docs/PHASE_8_HANDOVER.md`
  for the full writeup and exact status.
