# Phase 7 Handover — Karnataka Agricultural Market Intelligence

**Status as of 2026-10-12 (Phase 7F closure).** This is the final state
record for Phases 5–7 and the recommended starting point for Phase 8.
Everything below marked **VERIFIED** was checked live in this phase or
Phase 7D; everything marked **NOT VERIFIED** is explicitly unconfirmed —
do not treat it as fact.

---

## 1. What shipped

A second, independent feature area (`/agri/*`) built on real reported
wholesale (mandi) prices from the community
[Mandi Price API](https://github.com/shrinivas-sn/mandi-api) (CC
BY-NC-SA 4.0, ultimately from data.gov.in) — alongside the existing
synthetic-data grocery platform, which is untouched.

- **Backend**: 7 models, 4 migrations (`0004`–`0007`, all with tested
  `downgrade()`), checkpoint-aware rate-limit-respecting ingestion service,
  9 read endpoints + 1 admin ingest endpoint + 3 watchlist endpoints — see
  `docs/AGRI_API_CONTRACT.md` (now corrected to reflect implemented state;
  it previously still read "Not Yet Implemented" after Phase 7A shipped it).
- **Frontend**: dashboard, market/commodity explorers with district filter
  and server-side pagination, market-vs-commodity and commodity-vs-market
  comparisons, price history charts (per-market raw or state-wide average,
  explicitly labeled), an authenticated watchlist separate from grocery
  Favorites, anomaly flags, partial-coverage disclosure, and attribution on
  every page.
- **Tests**: `backend/tests/test_agri_ingestion.py`,
  `backend/tests/test_agri_api.py` (pytest, real dev/test Neon DB per the
  project's existing convention — no mocks); `frontend/e2e_check_agri.mjs`
  (Playwright, requires populated dev data); `frontend/e2e_check_production.mjs`
  (Playwright, grocery-only, run against production).

## 2. Production state — VERIFIED (2026-10-12)

| Check | Result |
|---|---|
| Deployed commit | `0488af2` on `origin/main`, matches local `HEAD` exactly — confirmed via `git log`/`git diff origin/main..HEAD` (empty diff) |
| `GET /health` | `{"status":"ok"}` |
| `GET /agri/dashboard/summary` | `total_observations: 0`, `latest_observation_date: null`, `earliest_observation_date: null`, `known_markets_total: 0`, `markets_completed: 0` |
| `GET /agri/markets`, `/agri/commodities`, `/agri/prices/latest` | All return valid empty results (`[]` / `total: 0`), not 500s — confirms migrations `0004`–`0007` applied correctly (tables exist) |
| `GET /agri/admin/ingest` (GET, not POST — endpoint existence check only) | `405 Method Not Allowed` — confirms the route is registered; **POST was not sent**, per this phase's explicit instruction not to trigger ingestion |
| Frontend `/`, `/agri`, `/agri/markets` | All `200` (SPA fallback routing works for direct links) |
| CORS | Frontend origin's exact value echoed in `Access-Control-Allow-Origin`; an arbitrary origin gets no CORS header (not a wildcard) |
| Grocery flow (`e2e_check_production.mjs`) | All 12 checks passed: search, categories, area selection, comparison, history chart, registration/auto-login, session-survives-reload, logout, no tokens in browser storage, mobile nav |
| Agri pages in production's zero-data state | Dashboard/explorers/compare/history/watchlist all load without crashing, show correct empty states, freshness banner never claims "live," attribution renders (verified in Phase 7D with a one-off script, since deleted — not a permanent repo artifact) |

**Conclusion: production has zero agricultural observations. No real
ingestion has ever run against production.** This is a known, explained
state, not a bug.

## 3. Outstanding blocker: no production admin account

`POST /agri/admin/ingest` requires `get_current_admin_user`
(`backend/app/api/deps.py:25`), which checks `current_user.role ==
UserRole.admin`. This role:
- Cannot be self-granted via any API route.
- Is not set by the seed script (`backend/app/seed/seed.py` creates no
  admin user).
- Can only be set with direct database access to **production's**
  database — which is a different Neon instance from the dev database
  this project's local `.env` points to, by design.

**This session has no production database credentials and did not
attempt to acquire or use any in this phase, per instruction.**

To unblock Phase 8 (or to populate production data before then), someone
with access to Render's dashboard/shell for the backend service needs to:
1. Register a normal user through the production site (or use an existing
   one).
2. Run one SQL statement via Render's shell:
   `UPDATE users SET role='admin' WHERE email='<that user's email>';`
3. Log in as that user, get their access token, and call
   `POST /agri/admin/ingest` with it (e.g. via `/docs` Swagger UI or curl).
4. Expect the same checkpoint/rate-limit behavior observed in dev (Phase
   6D–6M reports) — the upstream API allows roughly 100 requests per 15
   minutes, and the ingestion service respects real `Retry-After` headers
   and resumes safely across multiple runs.

## 4. Known limitations (carried over, still true)

- Upstream coverage is partial by design: as of the Phase 6M dev-data
  snapshot, 52/80 known Karnataka markets were fully crawled, 6 partial,
  the rest unattempted. The UI discloses this rather than implying
  complete coverage. (These are **dev-database** numbers — production has
  none of this data yet, per §2–3 above.)
  **NOT VERIFIED**: whether dev-database coverage has changed since the
  Phase 6M snapshot — no further dev ingestion runs occurred during
  Phases 7A–7F.
- No scheduled/automatic ingestion exists anywhere (dev or prod) — every
  run is a deliberate manual trigger, which is intentional (see
  `docs/ARCHITECTURE.md` and the Phase 6A design rationale: automatic
  triggers risk upstream rate-limiting the deployment's IP).
- `district` filtering on the upstream Mandi API is silently ignored, and
  `market=` does substring matching, not exact — both are already handled
  correctly in this project's ingestion code (tracked by the record's own
  `market` field, not the queried name), but would surprise anyone
  extending the ingestion service without reading the Phase 6C report.
- The CC BY-NC-SA 4.0 licence on the upstream data is a project constraint
  (non-commercial, attribution, share-alike) — not a resolved legal
  guarantee for any use beyond this course project.

## 5. Git / deployment state — VERIFIED (2026-10-12)

- `git status --short`: clean, no uncommitted changes.
- Local `main` == `origin/main` == `0488af2`.
- Backend (Render Web Service, Docker): boots via `alembic upgrade head &&
  uvicorn ...` — migrations auto-apply, ingestion never auto-triggers.
- Frontend (Render Static Site): builds via `npm install && npm run
  build`, publishes `dist`, SPA fallback confirmed working for `/agri` and
  `/agri/markets` direct links.
- No `render.yaml` / Render API access was available or used in Phases
  7D/7F — deployment was confirmed by polling the live API/frontend until
  observed behavior changed, not by reading Render's dashboard directly.

## 6. Documentation corrected in this phase

- `docs/AGRI_API_CONTRACT.md`: header and §0/§5 previously still said "Not
  Yet Implemented" / "Migrations 0004–0006... not yet [applied to]
  production" — both stale since Phase 7A/7D. Corrected to reflect the
  implemented, deployed state.
- `README.md`: added a "Current production status" bullet under
  "Production deployment notes" recording the zero-data state and the
  admin-access blocker (previously the doc only described the *mechanism*
  for ingestion, which could read as implying it had been used in
  production).

## 7. Recommended starting point for Phase 8

In priority order:
1. **Resolve the admin-access blocker** (§3) and run one production
   ingestion — this is the single step standing between "feature is live
   but empty" and "feature has real production data." Needs a human with
   Render access; cannot be done by an agent without production DB
   credentials.
2. Decide whether scheduled ingestion (Render Cron Job or GitHub Actions,
   as sketched in the Phase 6A design doc) is in scope — currently every
   run is manual.
3. Re-run `e2e_check_agri.mjs` against production (`E2E_BASE_URL=
   https://grocery-price-intelligence.onrender.com`) once production has
   real data — it currently only runs meaningfully against dev, since it
   asserts on specific real entities (e.g. a market named "APMC Hubballi").
4. Anything from the original Phase 1–4 roadmap not yet built (admin
   dashboard, AI chatbot, price alerts, live retailer integrations, maps,
   user-submitted prices) remains independent of the agri feature and
   can proceed in parallel.

**Do not** start any of the above without explicit instruction — this
document is a handover record, not an authorization to proceed.
