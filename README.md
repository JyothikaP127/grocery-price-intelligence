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

- Frontend: React, Vite, Tailwind CSS (not built yet — see roadmap)
- Backend: Python, FastAPI
- Database: PostgreSQL (SQLAlchemy + Alembic)

## Project Status

**Phase 1 (database & data foundation) implemented.** See
`docs/ARCHITECTURE.md` §10 for the full roadmap.

## Backend quickstart

```
cd backend
pip install -r requirements.txt
cp .env.example .env   # then fill in DATABASE_URL and TEST_DATABASE_URL
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
pytest
```

See `docs/DATABASE.md` for details.
