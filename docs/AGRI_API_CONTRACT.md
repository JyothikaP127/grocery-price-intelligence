# Agricultural API Contract (Phase 6M, implemented in Phase 7A)

This document specifies the backend endpoints and response shapes behind
the Phase 7 frontend, derived from the actual database models
(`backend/app/models/agri_*.py`). **All endpoints below are implemented**
as of Phase 7A (verified against `backend/app/api/routers/agri*.py` in
Phase 7F) — this is now a reference for the live contract, not a proposal.
The JSON shapes below reflect the original design; see the router/schema
files for the exact current field set if this doc and the code ever
diverge.

---

## 0. Current state (what actually exists today)

| Endpoint | Status |
|---|---|
| `POST /agri/admin/ingest` | **Implemented.** Admin-only (401 unauthenticated, 403 non-admin). Triggers one checkpoint-aware resumed ingestion run, returns an `IngestionRunOut` summary. Guarded against concurrent runs (409 if one is already in progress; a stale `running` row older than 30 min is auto-failed rather than blocking forever). |
| `GET /agri/districts`, `/markets`, `/commodities`, `/prices/latest`, `/prices/history`, `/compare/markets`, `/compare/commodities`, `/dashboard/summary`, `/meta/freshness` | **Implemented** (Phase 7A). |
| `GET /agri/watchlist`, `POST /agri/watchlist`, `DELETE /agri/watchlist/{id}` | **Implemented** (Phase 7B), auth required. |

Dev-database counts as of Phase 6M/7: 52/80 known Karnataka markets fully
verified complete, 6 partial, 15,600+ real observations, 28 districts, 58
markets with data, 108 commodities, spanning 2026-07-28 to 2026-09-24.
**Production** has zero observations as of Phase 7D/7F — see
`docs/PHASE_7_HANDOVER.md` for why (no production admin account exists to
trigger ingestion).

---

## 1. Read endpoints (proposed)

### `GET /agri/districts`
List districts that have at least one observation.
```json
{ "districts": [{ "id": 12, "name": "Mysuru", "market_count": 3 }] }
```

### `GET /agri/markets`
Query params: `district_id` (optional).
```json
{ "markets": [{ "id": 7, "name": "Hunsur APMC", "district": { "id": 12, "name": "Mysuru" }, "crawl_status": "completed" }] }
```
`crawl_status` (`completed`/`partial`/`pending`/`failed`) should be surfaced in the UI — a `partial` market's data is real but may be incomplete, and the UI must say so (see §4).

### `GET /agri/commodities`
Query params: `search` (optional substring match).
```json
{ "commodities": [{ "id": 3, "name": "Onion", "market_count": 41 }] }
```

### `GET /agri/prices/latest`
The core browse endpoint. Query params: `district_id`, `market_id`, `commodity_id`, `limit` (default 50, max 200), `offset`.
```json
{
  "observations": [
    {
      "id": 48213,
      "market": { "id": 7, "name": "Hunsur APMC" },
      "district": { "id": 12, "name": "Mysuru" },
      "commodity": { "id": 3, "name": "Onion" },
      "variety": "Local", "grade": "Local",
      "arrival_date": "2026-09-24",
      "min_price": "1800.00", "max_price": "2000.00", "modal_price": "2000.00",
      "is_anomalous": false, "anomaly_reason": null,
      "source_name": "mandi-api", "retrieved_at": "2026-09-24T18:44:14.881Z"
    }
  ],
  "total": 617, "limit": 50, "offset": 0
}
```
**This endpoint controls real, server-side pagination** (`limit`/`offset`, with the hard `max 200` and a `total` count) — unlike the upstream Mandi API, which has no working pagination at all. This is the whole point of ingesting into our own database first.

### `GET /agri/prices/history`
Query params (required): `commodity_id`. Optional: `market_id` (if given, per-market raw observations; if omitted, a daily state-average computed from our own stored rows), `from_date`, `to_date`.
```json
{
  "mode": "market_specific",
  "series": [
    { "arrival_date": "2026-09-20", "min_price": "1000.00", "max_price": "1500.00", "modal_price": "1200.00", "is_anomalous": false }
  ]
}
```
`mode` is either `"market_specific"` or `"state_average"` — the frontend must render these differently (a state average is not a real trade price; label it as such).

### `GET /agri/compare/markets`
Query params (required): `commodity_id`. Optional: `arrival_date` (defaults to latest available for that commodity).
```json
{ "commodity": { "id": 3, "name": "Onion" }, "arrival_date": "2026-09-24",
  "markets": [{ "market": { "id": 7, "name": "Hunsur APMC" }, "modal_price": "2000.00", "is_anomalous": false }] }
```

### `GET /agri/compare/commodities`
Query params (required): `market_id`. Optional: `arrival_date`.
```json
{ "market": { "id": 7, "name": "Hunsur APMC" }, "arrival_date": "2026-09-24",
  "commodities": [{ "commodity": { "id": 3, "name": "Onion" }, "modal_price": "2000.00" }] }
```

### `GET /agri/dashboard/summary`
```json
{
  "total_observations": 15600, "districts_covered": 28, "markets_with_data": 58,
  "commodities_tracked": 108, "anomalous_observations": 85,
  "latest_observation_date": "2026-09-24", "earliest_observation_date": "2026-07-28",
  "full_coverage_achieved": false, "known_markets_total": 80, "markets_completed": 52
}
```
Every field here is a direct DB query — **never hardcode these numbers in the frontend.**

### `GET /agri/meta/freshness`
```json
{
  "latest_observation_date": "2026-09-24",
  "last_ingestion_completed_at": "2026-10-12T12:09:46Z",
  "days_since_latest_observation": 18,
  "source_name": "Mandi Price API (community, data ultimately from data.gov.in)",
  "is_stale": true
}
```
`days_since_latest_observation` must be computed server-side from the real current date minus the real stored max date — **never approximate this in a frontend string** (this exact mistake was made and caught in the Phase 6B/6C reports: "~2.5 months old" was wrong for an 18-day-old figure).

---

## 2. Watchlist endpoints (proposed, auth required)

Favorites exist today only for grocery `products` (`/favorites`). A separate agricultural watchlist is needed since the entities differ (commodity, market, or a specific pair) — do not try to reuse the grocery `Favorite` model/table.

### `GET /agri/watchlist`
```json
{ "items": [{ "id": 5, "watch_type": "commodity", "commodity": { "id": 3, "name": "Onion" }, "market": null }] }
```

### `POST /agri/watchlist`
Body: `{ "watch_type": "commodity" | "market" | "commodity_market_pair", "commodity_id": 3, "market_id": null }` — exactly one of `commodity_id`/`market_id` required depending on `watch_type`; both required for `commodity_market_pair`.

### `DELETE /agri/watchlist/{id}`
204 on success, 404 if not found or not owned by the current user.

---

## 3. Error responses (consistent with existing conventions)
All endpoints use the existing exception → status mapping already registered in `main.py`: `NotFoundError`→404, `ValidationError`→400, `ConflictError`→409, `AuthenticationError`→401, `AuthorizationError`→403. A `commodity_id`/`market_id` that doesn't exist → 404, not an empty 200 list.

---

## 4. Non-negotiable UI requirements (from the source-investigation phases)
- **Never label this data "live."** Every price view must show the actual `arrival_date`/`retrieved_at`, and the dashboard's freshness banner (§1, `/agri/meta/freshness`) must be visible wherever prices are shown.
- **Never hide `is_anomalous` rows silently.** Show them, flagged (e.g. a small warning badge), not corrected and not dropped.
- **Label `partial`-checkpoint markets' data as possibly incomplete**, not as a confirmed full picture for that market.
- **These are wholesale mandi prices, not retail/consumer prices.** Copy must say so explicitly near every price display — do not reuse any grocery-phase copy that implies "buy at this price."
- **Attribution (always visible, e.g. footer + a dedicated About/Data Source page):** "Price data retrieved via the community Mandi Price API (github.com/shrinivas-sn/mandi-api), used under its CC BY-NC-SA 4.0 licence — non-commercial, academic use. That API's underlying data originates from the Government of India's data.gov.in open data portal." The CC BY-NC-SA 4.0 licence terms (attribution, non-commercial, share-alike) are a project constraint, not a resolved legal guarantee — do not claim otherwise in UI copy.

---

## 5. Deployment/ops notes for whoever builds Phase 7's backend endpoints
- `MANDI_API_BASE_URL` setting already exists (`backend/app/core/config.py`, defaults to the real upstream, no key needed).
- Migrations `0004`–`0007` are additive-only and applied to dev, test, and (as of Phase 7D) production via the backend's automatic `alembic upgrade head` boot step.
- No scheduled ingestion exists. Coverage only grows via manual `POST /agri/admin/ingest` calls, each bounded by the upstream's real rate limit (see the Phase 6D–6M reports for the observed behavior). **Production has never had this endpoint called** — see `docs/PHASE_7_HANDOVER.md` for the outstanding admin-access blocker.
- **Rollback:** every migration in this range has a tested `downgrade()`. Any future schema change should be a new additive migration — do not edit 0004–0007 in place, and never drop `agri_price_observations`/`agri_market_crawl_status` without an explicit, separate decision (they hold real, slowly-and-expensively-collected data, not reconstructible on demand given the rate limit).
