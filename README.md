# Grocery Price Intelligence Platform

An area-based grocery price comparison platform: pick a product and a
Bengaluru locality, and see the prices available for it from different price
sources (online retailers, grocery platforms, curated entries), with the
lowest price highlighted. See `docs/ARCHITECTURE.md` for the full product
model and system design, and `docs/DATABASE.md` for the schema and how to
run things locally.

All price data shipped with this project is **synthetic/curated seed data**
for course purposes — not scraped, and not a claim about any real retailer's
actual prices.

## Technology Stack

- Frontend: React, Vite, Tailwind CSS (auth foundation only so far — see roadmap)
- Backend: Python, FastAPI
- Database: PostgreSQL (SQLAlchemy + Alembic)
- Auth: JWT access tokens (in-memory on the frontend) + httpOnly-cookie
  refresh tokens with rotation and reuse detection — see
  `docs/ARCHITECTURE.md` §5

## Project Status

**Phases 1–2 implemented and verified in production** (database/data
foundation, then authentication). See `docs/ARCHITECTURE.md` §10 for the
full roadmap.

## Backend quickstart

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

See `docs/DATABASE.md` for details.

## Frontend quickstart

```
cd frontend
npm install
cp .env.example .env.local   # defaults to http://localhost:8000, matches the backend above
npm run dev
```

Open `http://localhost:5173`. Register an account, log in, and you should
land on the (placeholder) authenticated home page — the rest of the app UI
is built in later phases. The backend must be running first (previous
section) and its `CORS_ORIGINS` must include `http://localhost:5173`
(the default).

To re-verify the auth flow in a real browser (localStorage stays empty, the
refresh cookie is httpOnly, protected routes redirect correctly, etc.), with
both dev servers running:

```
npx playwright install chromium   # once
node e2e_check.mjs
```
