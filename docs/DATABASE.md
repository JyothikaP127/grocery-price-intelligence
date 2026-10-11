# Database Reference — Phases 1–2

This document covers the schema, the seed-data policy, and how to actually
run everything locally and in production. For the *why* behind the schema
shape, see `docs/ARCHITECTURE.md` §0/§2 (data model) and §5 (auth) — this
file is the hands-on companion.

---

## 1. Entity-relationship overview

```
                     ┌───────────┐
                     │ categories│◄──┐ (self-ref: parent_category_id)
                     └─────┬─────┘   │
                           │ 1:N      │
                     ┌─────▼─────┐   │
                     │  products │───┘
                     └─────┬─────┘
                           │ 1:N
                     ┌─────▼─────┐        ┌──────────────┐
                     │   prices  │◄──1:N──│ price_sources│
                     └─────┬─────┘        └──────────────┘
                           │ N:1
                     ┌─────▼─────┐
                     │   areas   │
                     └───────────┘

users ──1:N──► favorites ──N:1──► products
users ──1:N──► shopping_lists ──1:N──► shopping_list_items ──N:1──► products
users ──1:N──► price_submissions ──N:1──► products, areas, (optional) price_sources
users ──1:N──► refresh_tokens (self-ref via replaced_by_id, for rotation chains)
```

The chain that matters for every price feature is:

**`products` → `prices` → `price_sources` + `areas` (+ `recorded_at`)**

Every comparison, history, or "lowest price" question is answered by
filtering/grouping `prices` along this chain — nothing else in the schema
is on that hot path.

---

## 2. Table purposes

| Table | Purpose |
|---|---|
| `users` | Accounts. `role` distinguishes `user`/`admin` (no RBAC system built on it yet). `password_hash` is bcrypt, never plaintext. `updated_at` added in Phase 2. |
| `refresh_tokens` | One row per issued refresh token (Phase 2). Stores only a SHA-256 `token_hash`, never the raw token. `revoked_at` + `replaced_by_id` track rotation; see §3.1. |
| `categories` | Grocery categories (Grains, Dairy, ...). Self-referential `parent_category_id` allows subcategories later without a schema change. |
| `areas` | Curated Bengaluru localities. Flat — no city/region hierarchy yet; `(name, city)` is unique. |
| `price_sources` | Where a price observation came from — an online retailer, platform, chain, manually curated entry, or (later) an API integration. **Not** assumed to be a physical branch. |
| `products` | A specific name **+ package size**. "Rice 1kg" and "Rice 5kg" are different rows because their prices aren't directly comparable. `normalized_quantity`/`normalized_unit` (grams/ml) enable price-per-kg or price-per-litre math. |
| `prices` | **Append-only** price observations. The single source of truth for both "current price" and "price history" — see §3. |
| `favorites` | User ↔ product bookmarks. Schema only; no endpoint until a later phase. |
| `shopping_lists` / `shopping_list_items` | A user's named list and its line items. Schema only; no endpoint until a later phase. |
| `price_submissions` | Staging table for future user-submitted prices, pending admin review. Schema only; no endpoint until a later phase. |

---

## 3. Price-record strategy (append-only)

`prices` is **never updated in place**. Every observation is a new row. There
is no `current_price` column anywhere in the schema.

- **"Current price"** for a `(product_id, source_id, area_id)` triple = the
  row with the maximum `recorded_at` for that triple.
- **History/trend** for a product = every row for that `product_id`
  (optionally filtered to one source/area), ordered by `recorded_at`.

This is a deliberate tradeoff: it costs one extra `GROUP BY`/window query to
get "the current price," but it makes update-anomaly bugs structurally
impossible and means the history/trend feature (a later phase) requires zero
schema change — the data it needs already exists from day one.

`data_source_type` records **how** a price row entered the system:
`seed_synthetic` (this phase), `admin_manual`, `user_submission`, or
`api_integration` (both later phases). `source_reference` is an optional
pointer to an external record once a real integration exists — it is always
`NULL` for seed data, by design (see §4).

### 3.1 Refresh-token storage (Phase 2)

`refresh_tokens` follows the same "never store the sensitive thing raw"
instinct as the rest of this schema:

- The column is `token_hash` (SHA-256 hex, 64 chars), **not** the token
  itself. The raw token exists only in the httpOnly cookie on the client and
  briefly in server memory while handling the request. A full database dump
  does not hand out usable sessions.
- **Rotation**: every `/auth/refresh` call revokes the presented row
  (`revoked_at = now()`) and creates a new one, linking them via
  `replaced_by_id`. A full session's history is a linked chain of rows, not
  a single mutated row — useful for audit, same append-only instinct as `prices`.
- **Reuse detection**: if a request ever presents a token whose row already
  has `revoked_at` set, that's treated as a replay of a stolen/rotated-out
  token — the service revokes every active (`revoked_at IS NULL`) row for
  that `user_id`, not just the one reused, forcing re-login everywhere.
- `users.password_hash` is bcrypt (library: `bcrypt`, not a hand-rolled
  scheme) — never logged, never returned by any endpoint, never stored
  plaintext even transiently (hashing happens before the first `db.add`).

---

## 4. Seed-data policy

- **Everything in the database at the end of Phase 1 is synthetic/curated.**
  Generated by `app/seed/data.py` + `app/seed/seed.py`. Nothing is scraped;
  nothing is a claim about a real company's real prices.
- Every seeded `prices` row has `data_source_type = 'seed_synthetic'`. A UI
  built in a later phase can filter/badge on this field to make sure demo
  data is never shown as if it were a real, current price.
- `price_sources` are named generically (e.g. "GreenCart Grocers (Demo)")
  and carry `website_url = NULL` — no invented URLs, no real company names.
- The seed is **deterministic**: `random.Random(42)` drives every random
  choice (which sources cover which areas, the price random-walk), so
  re-running `python -m app.seed --reset` reproduces the same dataset, not a
  fresh random one each time.
- Coverage is deliberately **not uniform** — each price source only covers a
  defined subset of categories, and even within a covered category only
  ~85% of products get a price from that source, and only a random subset of
  areas. This models a more realistic "sources don't all carry everything
  everywhere" situation instead of a flat cross-product.
- The dataset currently has: 12 categories, 14 Bengaluru areas, 6 price
  sources, ~82 products (distinct name+package-size rows), and 8 historical
  price points (roughly biweekly over ~14 weeks) for every
  (product, source, area) combination the seed decides to include.
- The seed script never touches `users` or `refresh_tokens` — those are
  real accounts, not demo data, and `--reset` must never be able to delete
  a real user.

---

## 5. Running it

All commands assume `cd backend` first, and a Python 3.11 virtualenv with
`pip install -r requirements.txt` already run.

### 5.1 One-time setup

1. Copy `.env.example` to `.env`.
2. Set `DATABASE_URL` to a Postgres connection string (a Neon dev database
   is the natural choice — same provider as production, free tier).
3. Set `TEST_DATABASE_URL` to a **different** Postgres database/branch used
   only by pytest (it gets wiped and reseeded every test run).
4. Set `JWT_SECRET_KEY` — generate one with
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`. The app
   refuses to start without it. Unlike `DATABASE_URL`, this isn't tied to an
   external account, so there's no dashboard to visit — just generate and
   paste it into `.env`. Use a **different** secret in production than in dev.
5. Never commit `.env` — it's gitignored.

### 5.2 Initialize the database from empty

```
alembic upgrade head
python -m app.seed
```

Re-running `python -m app.seed` without `--reset` is a no-op if data already
exists (it just prints a message). To wipe and reseed deterministically:

```
python -m app.seed --reset
```

### 5.3 Run the API locally

```
uvicorn app.main:app --reload
```

Swagger UI: `http://localhost:8000/docs`.

### 5.4 Run migrations

- New migration after a model change: `alembic revision --autogenerate -m "describe the change"`, then **read the generated file** before applying it — autogenerate is a starting point, not gospel.
- Apply: `alembic upgrade head`
- Roll back one step: `alembic downgrade -1`

### 5.5 Run tests

```
pytest
```

This runs real Alembic migrations against `TEST_DATABASE_URL`, seeds it,
runs the full suite, then downgrades (drops) everything — so it's safe to
run repeatedly and never touches your dev database.

---

## 6. Production (Render + Neon)

1. In Neon, create the production database (separate from any dev/test
   database) and copy its connection string.
2. In the Render backend service's environment variables, set
   `DATABASE_URL` to that string, `JWT_SECRET_KEY` to a production-only
   secret (never reuse the dev one), `APP_ENV=production` (this flips the
   refresh cookie to `Secure=true; SameSite=None`, required cross-domain —
   see `docs/ARCHITECTURE.md` §5.4), and `CORS_ORIGINS` to the deployed
   frontend origin once it exists. Never put real credentials in
   `.env.example`, code, or chat/transcripts.
3. The Docker image's start command runs `alembic upgrade head` automatically
   on every boot — safe, since Alembic only applies migrations that haven't
   run yet (this is how the Phase 2 `refresh_tokens` table / `users.updated_at`
   migration reaches production too, with no manual DDL).
4. Seeding production is a **manual, one-time** step — it must *not* run on
   every deploy (that would mean `--reset` wiping real data on every
   restart). Run it once via Render's shell/one-off job:
   ```
   python -m app.seed
   ```
5. Verify: hit the deployed `/health`, `/products`, `/areas`, and
   `/prices/compare?product_id=...&area_id=...` endpoints and confirm real
   seeded data comes back.
