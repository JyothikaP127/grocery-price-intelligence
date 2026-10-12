# Phase 8 Handover — Agriculture-Only Launch

**Status as of 2026-10-12 (Phase 8 closure).** This is the final state
record for Phase 8 (the agriculture-only pivot) and supersedes
`docs/PHASE_7_HANDOVER.md` for anything that changed. Everything below
marked **VERIFIED** was checked live in this phase; everything marked
**NOT VERIFIED** is explicitly unconfirmed.

**2026-10-13 follow-up (commit `7cbeede`):** production's genuinely empty
dataset was exposing two honesty bugs, now fixed:
1. The dashboard's coverage panel always said "X of 0 known Karnataka
   markets... due to the upstream source's rate limit" even though no
   ingestion had ever run in production — rate limiting was never the
   actual cause. Added a real `ingestion_state` field
   (`not_initialized`/`running`/`succeeded`/`partial`/`failed`), derived
   from the latest `AgriIngestionRun` row (never guessed), and a
   `rate_limited_during_last_run` flag that only attributes partial
   coverage to rate limiting when a run actually recorded upstream 429s.
2. Searching "onion" (or anything) on the commodities page returned "no
   commodities matched" — not a search bug (case-insensitive `ilike` was
   already correct, confirmed by a new regression test), but because the
   commodity catalog only contains commodities with at least one stored
   observation, and production has none. The empty state now says so
   honestly instead of implying the search term specifically had no match.

Both fixes, 7 new backend tests (8 pure unit tests for the state-derivation
logic + 6 new API-level integration tests + 1 case-insensitivity test),
and production browser verification are detailed inline below where
relevant. **The admin-access ingestion blocker (§3/§4) is unchanged** —
nothing in this follow-up touched authentication or ingestion triggering.

---

## 1. What changed in Phase 8

The public website changed from "grocery platform with an agri feature
area at `/agri/*`" to **agriculture-only**: the agricultural dashboard is
now the homepage (`/`), navigation and branding are agriculture-only, and
every grocery-specific route redirects to the homepage. This was a
**frontend-routing-and-copy change only** — no backend code, no database
schema, no grocery data was touched or deleted.

### Frontend changes
- `frontend/src/App.jsx`: homepage (`/`) now renders `AgriDashboardPage`.
  `/agri` redirects to `/`. All agri sub-routes (`/agri/markets`,
  `/agri/commodities`, `/agri/compare`, `/agri/history`,
  `/agri/watchlist`) are unchanged in URL shape — only the dashboard
  itself moved to `/`. Legacy grocery routes (`/products`,
  `/products/:id`, `/categories/:id`, `/compare`, `/price-history/:id`,
  `/favorites`, `/shopping-lists`, `/shopping-lists/:id`) now redirect to
  `/` instead of rendering grocery pages. `AreaProvider`/`FavoritesProvider`
  removed from the component tree (nothing mounted uses them any more).
- `frontend/src/components/Navbar.jsx`: rebranded to "Agri Market
  Intelligence"; nav links are now Dashboard/Markets/Commodities/Compare/
  Watchlist (if authenticated); removed `SearchBar`, `AreaSelector`,
  Favorites/Lists links, and the grocery brand name.
  `frontend/src/layouts/MainLayout.jsx`: footer copy no longer mentions
  grocery demo data.
- `frontend/index.html`: title changed to "Karnataka Agricultural Market
  Intelligence", added a description meta tag.
- `frontend/e2e_check_agri.mjs`: updated for the new homepage/nav and
  extended with explicit checks that no grocery branding/UI is reachable
  from the public site and that legacy URLs redirect correctly.

**Not deleted** (per instruction): `HomePage.jsx`, `ProductsPage.jsx`,
`ProductDetailsPage.jsx`, `CategoryPage.jsx`, `ComparePage.jsx`,
`PriceHistoryPage.jsx`, `FavoritesPage.jsx`, `ShoppingListsPage.jsx`,
`ShoppingListDetailPage.jsx`, and their supporting components
(`SearchBar`, `AreaSelector`, `ProductCard`, `ProductGrid`,
`CategoryPills`, `PriceTable`, `PriceHistoryChart`, `EstimateSummary`,
`BasketCompareView`, `FavoriteButton`, `AddToListMenu`,
`DemoDataBanner`), nor `AreaContext.jsx`/`FavoritesContext.jsx`, nor the
grocery-flow e2e scripts (`e2e_check.mjs`, `e2e_check_browse.mjs`,
`e2e_check_lists.mjs`, `e2e_check_lists_part2.mjs`,
`e2e_check_production.mjs`). They simply have no route pointing to them
any more, so they're unreachable from the public site but still in the
repo, per "preserve existing work."

### Backend
**No changes.** The agricultural read/write API (9 read endpoints + admin
ingest + 3 watchlist endpoints, all shipped in Phase 7A/7B) already
implemented every feature this phase needed — min/max/modal prices,
market comparisons, history with labeled aggregation mode, freshness,
attribution data. The grocery backend (products/categories/areas/
favorites/shopping-lists/prices) is fully intact: same models, same
migrations, same tables, same data. See §5 for the exact regression
result.

## 2. The four core features — VERIFIED against real dev data

| Feature | Verification |
|---|---|
| **A. Mandi min/max/modal prices** | `AgriPriceTable` renders commodity, market, variety/grade, reporting date, min/max/modal price, and an anomaly badge for flagged rows (`frontend/src/components/AgriPriceTable.jsx`). Confirmed live: a real market detail page rendered 25 real priced rows with these exact columns. |
| **B. Market-wise comparisons** | `/agri/compare?commodity_id=...` renders a per-market modal-price comparison table (8 real rows for the tested commodity) with explicit "not a recommendation of where to buy" framing, and each row carries its own reporting date rather than assuming dates match. |
| **C. Commodity price history** | `/agri/history?commodity_id=...` renders a real Recharts chart from actual stored observations, with the aggregation mode (`market_specific` vs `state_average`) explicitly labeled in the page copy. No interpolation/fabrication — the chart only plots rows the API returns. |
| **D. Reporting dates & freshness** | Every price table shows `arrival_date` per row; the dashboard's freshness banner shows a real formatted date and never says "live" (checked by regex against the literal rendered text); attribution (`AgriAttribution`) renders on every agri page. |

All four were re-verified end-to-end via `node e2e_check_agri.mjs`
against the real dev database (15,600+ real observations) after the
routing/nav changes — **12/12 checks passed**, including the new
no-grocery-content and legacy-redirect checks.

## 3. Real-data-only behavior — VERIFIED

- No synthetic/mocked/grocery data appears anywhere in the public UI —
  checked by asserting the homepage/legacy-redirect-destination body text
  contains none of "GroceryPrices", "Shopping list", "Favorites", "Add to
  list" (`e2e_check_agri.mjs` steps 1 and 10).
- Empty-state behavior for zero observations was already verified in
  Phase 7D/7F against production (which has zero observations) — the
  dashboard, explorers, compare, and history pages all render a correct
  "no data yet" state rather than crashing or fabricating placeholder
  rows. Not re-verified again in this phase since nothing in the
  empty-state code path changed.
- Anomaly flags, partial-coverage disclosure, wholesale-vs-retail
  framing, and CC BY-NC-SA 4.0 attribution are all unchanged from Phase 7
  and still render (confirmed in the same e2e run).
- The project does not and will not claim full Karnataka coverage — the
  dashboard's coverage copy is sourced directly from
  `GET /agri/dashboard/summary`, never hardcoded.

## 4. Production data ingestion — BLOCKED, left untouched

**Dev database**: unchanged from Phase 7, still ~15,600 real observations,
58 markets with data, 108 commodities, 28 districts, spanning
2026-07-28 to 2026-09-24. Production remains **zero observations** — see
below for why.

Per instruction, before considering any ingestion trigger I inspected:
- **Admin authorization flow**: `get_current_admin_user`
  (`backend/app/api/deps.py:25`) requires `current_user.role ==
  UserRole.admin`. Confirmed by reading the code, not assumed.
- **User role schema**: `UserRole` is a DB-level enum column on `users`
  (`backend/app/models/user.py`). There is no API route that grants it —
  confirmed by grepping the entire `backend/app/api` tree for any
  self-promotion path. None exists.
- **Production database access**: this session has none. The local
  `.env`'s `DATABASE_URL` points at a separate dev Neon database — this
  is independently confirmed by behavior, not just claimed: dev has
  15,600+ observations while production consistently reports zero across
  every check this session and the prior one.
- **Environment variables**: no `RENDER_API_KEY` or equivalent is set in
  this shell's environment, and no Render CLI is installed
  (`which render` → not found). There is no other sanctioned path from
  this session to Render's dashboard/shell.
- **Migration status**: `0004`–`0007` confirmed applied to production
  (verified in Phase 7D/7F, unaffected by this phase's frontend-only
  changes, re-confirmed health check in §6).
- **Ingestion checkpoints / rate limits**: the checkpoint-aware,
  rate-limit-respecting ingestion service is unchanged and already
  deployed; production has never called the upstream API, so its rate
  limit window is clear by default.

**Conclusion: I could not establish authorized production admin access.**
There is no safe, approved method available to this session — not Render
CLI, not an API key, not direct database credentials — and the
instruction explicitly forbids weakening authentication, adding an
unauthenticated ingestion route, or guessing role values to work around
this. **I did not attempt any of those.** Per instruction, I left
ingestion untouched and completed all other safe work instead.

### The exact manual action required
Someone with access to Render's dashboard/shell for the backend service
must:
1. Register a normal user through the production site (or use an
   existing one).
2. Run one SQL statement via Render's shell:
   `UPDATE users SET role='admin' WHERE email='<that user''s email>';`
3. Log in as that user, obtain their access token, and call
   `POST /agri/admin/ingest` with it (e.g. via the `/docs` Swagger UI or
   curl with an `Authorization: Bearer <token>` header).
4. Expect the same checkpoint/rate-limit behavior observed in dev — the
   upstream API allows roughly 100 requests per 15 minutes; the ingestion
   service resumes safely across multiple runs if interrupted.

This is identical to the blocker already documented in
`docs/PHASE_7_HANDOVER.md` §3 — it has not changed, because nothing in
this session changed the available access.

## 5. Testing — VERIFIED

| Check | Result |
|---|---|
| Frontend production build (`npm run build`) | Succeeds, 655 modules, no errors |
| `e2e_check_agri.mjs` (dev data, updated for Phase 8) | **12/12 passed** |
| Backend full pytest suite (`pytest -q`) | **179 passed, 0 failed** (1 unrelated `starlette`/`anyio` deprecation warning), 20m41s against the real dev/test Neon DB, no mocks |
| Grocery database integrity | Unaffected — no migration, model, or data change in this phase; confirmed no grocery table/row was touched (only frontend route/copy files changed, per the git diff in §7) |

## 6. Production verification — VERIFIED (2026-10-12, post-deploy)

Deployed commit `ca2d5d2` (pushed to `origin/main`, Render's static site
rebuilt and went live ~80s after push; backend redeployed too — same
code, no functional change, confirmed via one transient cold-start blip
on `/health` that resolved on retry).

| Check | Result |
|---|---|
| `/health` | `{"status":"ok"}` |
| Homepage title | `Karnataka Agricultural Market Intelligence` |
| Homepage content | Agri dashboard hero renders directly at `/`; no grocery branding/text anywhere on the page |
| Navbar | Markets/Commodities/Compare/Watchlist only; no Categories/Favorites/Lists links, desktop or mobile |
| Legacy grocery URLs | `/products`, `/products/1`, `/categories/1`, `/compare`, `/favorites`, `/shopping-lists` all redirect to `/` in a real browser |
| Agri explorers | Markets/commodities pages load without crashing (correct empty state — prod has 0 observations) |
| Login/token refresh | Register → auto-login → profile shows the registered email → session survives a full page reload → logout redirects to `/login` |
| Watchlist | Unauthenticated access redirects to `/login`; authenticated access renders the page and shows the correct empty state |
| Token storage | No tokens in `localStorage` or `sessionStorage` |
| Grocery backend isolation | `GET /products` and `GET /areas` both still return `200` — the grocery API is fully intact and unaffected by the frontend-only pivot |
| CORS | Frontend origin's exact value echoed in `Access-Control-Allow-Origin`; an arbitrary origin gets no CORS header |
| `/agri/dashboard/summary` | Still `total_observations: 0` — confirms no regression, and confirms this phase did not touch ingestion/data |

All 10 checks passed (verified with a one-off Playwright script, deleted
after the run — not a permanent repo artifact, consistent with the
Phase 7D/7F verification pattern).

## 7. Files changed (Phase 8)

- `README.md` — rewritten for the agriculture-only scope
- `docs/ARCHITECTURE.md` — added a Phase 8 pivot note at the top (body
  otherwise unchanged — remains the historical record for Phases 0–4)
- `docs/AGRI_API_CONTRACT.md`, `docs/PHASE_7_HANDOVER.md` — carried
  forward from Phase 7F (previously uncommitted, preserved as instructed)
- `docs/PHASE_8_HANDOVER.md` — this document
- `frontend/src/App.jsx`, `frontend/src/components/Navbar.jsx`,
  `frontend/src/layouts/MainLayout.jsx`, `frontend/index.html`,
  `frontend/e2e_check_agri.mjs` — the agriculture-only pivot

No backend file, migration, or grocery frontend page/component file was
modified or deleted.

## 8. Known limitations (carried over from Phase 7, still true)

- Upstream coverage is partial by design (dev-database snapshot: 52/80
  Karnataka markets fully crawled). The UI discloses this.
- No scheduled/automatic ingestion exists anywhere — every run is a
  deliberate manual trigger.
- `district` filtering on the upstream Mandi API is silently ignored, and
  `market=` does substring matching, not exact — already handled
  correctly in the ingestion code (see Phase 6C report).
- CC BY-NC-SA 4.0 licence terms are a project constraint, not a resolved
  legal guarantee for any use beyond this course project.
- The production hostnames (`grocery-price-intelligence*.onrender.com`)
  still reflect the pre-Phase-8 name. Renaming the Render services
  themselves was out of scope for this phase (not requested, and would
  require dashboard access plus a DNS-equivalent cutover) — the site
  content is agriculture-only, but the URL still says "grocery."

## 9. Unresolved manual action

**Same as Phase 7**: establishing production admin access and running
one real ingestion. See §4 for the exact steps. Nothing else is
outstanding from Phase 8's own scope.
