"""Karnataka mandi-data ingestion from the community Mandi Price API
(https://mandi-api.onrender.com).

Upstream behavior this module is built around — verified live, re-verified
across Phase 5B/6B/6C (see those phase reports, not re-derived here):
  - /v1/prices returns at most 200 records per call, with NO working
    pagination (page/limit/offset are all accepted and silently ignored).
  - `market`, `commodity`, `variety`, and `date` query filters all genuinely
    restrict the response. The `district` filter does NOT — it is silently
    ignored.
  - CRITICAL (Phase 6C root cause): the `market=` filter does SUBSTRING
    matching, not exact matching. Querying market="Bengaluru APMC" also
    returns rows whose own `market` field is "Binny Mill (FF&V) Bengaluru
    APMC", because the former is a literal substring of the latter —
    confirmed with a live request. Each record's own `market` field is
    still self-reported correctly, so storage/attribution is NOT corrupted
    by this, but a market's crawl *completeness* cannot be judged by "did
    we query its name" alone — see _absorb_fetch_result.
  - /v1/markets?state=Karnataka is an incomplete catalog (confirmed across
    three phases, with a different number of missing markets discovered
    each time — treat it as unreliable, not just "missing a fixed few").
  - Rate limit is ~100 requests / 15 minutes per IP (documented upstream).

Because of this, "ingest all of Karnataka" means: fetch every known market
by name, detect the 200-record cap, subdivide by commodity and (if a
commodity itself is still capped) by variety, and track completeness per
the EXACT market name appearing in each response rather than per the name
queried. A run records exactly what it could and couldn't verify — it never
silently claims a market or the whole crawl is complete when it isn't.
"""
from __future__ import annotations

import random
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.agri_ingestion_run import AgriIngestionRun, IngestionStatus
from app.models.agri_market_crawl_status import CrawlStatus
from app.repositories import agri_repo
from app.services.exceptions import ConflictError

# Phase 6M: a 'running' row older than this is assumed abandoned by a
# crashed process (e.g. killed mid-run), not a genuinely in-flight
# ingestion — it's marked failed instead of blocking all future runs
# forever. A real run finishes in minutes; this is a generous margin.
STALE_RUNNING_AFTER_MINUTES = 30

KARNATAKA = "Karnataka"
PAGE_CAP = 200
REQUEST_TIMEOUT_SECONDS = 20.0
REQUEST_PACING_SECONDS = 1.0
MAX_ATTEMPTS = 3
RETRY_BACKOFF_SECONDS = (1.0, 2.0, 4.0)
RETRY_JITTER_MAX_SECONDS = 0.5
# A single synchronous admin request shouldn't block arbitrarily long on a
# Retry-After value — if upstream asks for more than this, we stop the run
# cleanly (checkpointed, resumable) rather than sleep through it.
MAX_RATE_LIMIT_WAIT_SECONDS = 20.0

# Upstream's documented limit is ~100 requests per 15 minutes per IP. A
# single run staying well under this — rather than spending the whole
# window — leaves headroom for retries and for another run shortly after.
# If a crawl would need more requests than this budget, it stops and
# reports exactly what was and wasn't covered; it never silently exceeds
# the limit to "finish" a crawl.
REQUEST_BUDGET_PER_RUN = 90

COMMIT_BATCH_SIZE = 200


class FetchOutcome(str, Enum):
    ok = "ok"  # 200, well-formed, success=true, data present
    ok_empty = "ok_empty"  # 200, well-formed, success=true, data=[]
    rate_limited = "rate_limited"  # 429
    server_error = "server_error"  # 5xx
    client_error = "client_error"  # other 4xx (not 429)
    timeout = "timeout"  # request timed out
    network_error = "network_error"  # connection refused/reset/DNS/etc
    invalid_response = "invalid_response"  # 200 but unparseable JSON or missing expected keys
    budget_exhausted = "budget_exhausted"  # never sent — our own per-run cap


@dataclass
class FetchResult:
    outcome: FetchOutcome
    data: dict | None = None
    status_code: int | None = None
    retry_after: float | None = None
    error: str | None = None

    @property
    def records(self) -> list[dict]:
        if self.outcome in (FetchOutcome.ok,) and self.data:
            return self.data.get("data", [])
        return []


@dataclass
class RunCounters:
    # Raw/legacy counters retained for backward compatibility with anything
    # still reading them (e.g. existing reports) — not the source of truth
    # for new accounting below.
    records_fetched: int = 0
    records_inserted: int = 0
    records_updated: int = 0
    records_skipped: int = 0
    anomalous_records: int = 0
    failed_requests: int = 0
    markets_attempted: int = 0
    markets_failed: int = 0

    # Phase 6C granular accounting — each derived from an actual request or
    # DB outcome, not inferred from another counter.
    markets_discovered: int = 0
    markets_completed: int = 0
    markets_partial: int = 0
    markets_skipped_budget: int = 0
    unique_records_fetched: int = 0
    records_unchanged: int = 0
    records_rejected: int = 0
    failed_requests_timeout: int = 0
    failed_requests_5xx: int = 0
    failed_requests_429: int = 0
    failed_requests_other: int = 0

    total_requests: int = 0
    budget_exhausted: bool = False
    rate_limit_stop: bool = False
    source_latest_observation_date: date | None = None
    notes: list[str] = field(default_factory=list)
    incomplete_markets: list[str] = field(default_factory=list)


@dataclass
class NormalizedObservation:
    market_name: str
    district_name: str | None
    commodity_name: str
    variety: str
    grade: str
    arrival_date: date | None
    min_price: Decimal | None
    max_price: Decimal | None
    modal_price: Decimal | None
    upstream_record_id: int | None
    retrieved_at: datetime
    is_anomalous: bool
    anomaly_reason: str | None


def classify_anomaly(
    min_price: Decimal | None, max_price: Decimal | None, modal_price: Decimal | None
) -> tuple[bool, str | None]:
    """Pure classification rule — never mutates the inputs, never corrects
    them. Order matters: missing/non-positive checks take priority over the
    ordering checks they'd otherwise make meaningless."""
    if min_price is None or max_price is None or modal_price is None:
        return True, "missing_price_field"
    if min_price <= 0 or max_price <= 0 or modal_price <= 0:
        return True, "non_positive_price"
    if min_price > max_price:
        return True, "min_price_gt_max_price"
    if modal_price < min_price or modal_price > max_price:
        return True, "modal_outside_min_max"
    return False, None


def _to_decimal(value) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _parse_datetime(value: str | None) -> datetime:
    if value:
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            pass
    return datetime.now(timezone.utc)


def normalize_record(raw: dict) -> NormalizedObservation:
    """Parse one upstream /v1/prices record into our shape. Never raises on
    malformed input — missing/unparseable fields become None/"" and are
    caught by classify_anomaly or by the caller's required-field check."""
    min_price = _to_decimal(raw.get("min_price"))
    max_price = _to_decimal(raw.get("max_price"))
    modal_price = _to_decimal(raw.get("modal_price"))
    is_anomalous, reason = classify_anomaly(min_price, max_price, modal_price)

    return NormalizedObservation(
        market_name=(raw.get("market") or "").strip(),
        district_name=(raw.get("district") or "").strip() or None,
        commodity_name=(raw.get("commodity") or "").strip(),
        variety=(raw.get("variety") or "").strip(),
        grade=(raw.get("grade") or "").strip(),
        arrival_date=_parse_date(raw.get("arrival_date")),
        min_price=min_price,
        max_price=max_price,
        modal_price=modal_price,
        upstream_record_id=raw.get("id"),
        retrieved_at=_parse_datetime(raw.get("fetched_at")),
        is_anomalous=is_anomalous,
        anomaly_reason=reason,
    )


# ---------------------------------------------------------------------------
# HTTP layer: every outcome is explicitly classified. An error is NEVER
# treated as "zero records" — a fetch that failed returns a FetchResult
# whose .records is empty but whose .outcome says why, and callers branch on
# .outcome, not on "is the list empty".
# ---------------------------------------------------------------------------

def _classify_http_response(resp: httpx.Response) -> FetchResult:
    if resp.status_code == 429:
        retry_after = _parse_retry_after(resp.headers.get("Retry-After"))
        return FetchResult(FetchOutcome.rate_limited, status_code=429, retry_after=retry_after)
    if resp.status_code >= 500:
        return FetchResult(FetchOutcome.server_error, status_code=resp.status_code, error=f"HTTP {resp.status_code}")
    if resp.status_code >= 400:
        return FetchResult(FetchOutcome.client_error, status_code=resp.status_code, error=f"HTTP {resp.status_code}")

    try:
        body = resp.json()
    except ValueError as exc:
        return FetchResult(FetchOutcome.invalid_response, status_code=resp.status_code, error=f"unparseable JSON: {exc}")

    if not isinstance(body, dict) or "success" not in body:
        return FetchResult(FetchOutcome.invalid_response, status_code=resp.status_code, error="missing 'success' key")
    if not body.get("success"):
        return FetchResult(FetchOutcome.invalid_response, status_code=resp.status_code, data=body, error=str(body.get("error")))

    records = body.get("data")
    if not isinstance(records, list):
        return FetchResult(FetchOutcome.invalid_response, status_code=resp.status_code, error="'data' is not a list")
    if len(records) == 0:
        return FetchResult(FetchOutcome.ok_empty, status_code=resp.status_code, data=body)
    return FetchResult(FetchOutcome.ok, status_code=resp.status_code, data=body)


def _parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _record_failure_category(counters: RunCounters, outcome: FetchOutcome) -> None:
    counters.failed_requests += 1
    if outcome == FetchOutcome.timeout:
        counters.failed_requests_timeout += 1
    elif outcome == FetchOutcome.server_error:
        counters.failed_requests_5xx += 1
    elif outcome == FetchOutcome.rate_limited:
        counters.failed_requests_429 += 1
    else:
        counters.failed_requests_other += 1


def _http_get(client: httpx.Client, path: str, params: dict, counters: RunCounters) -> FetchResult:
    """Issues one logical GET, retrying transient outcomes (timeout,
    network error, 5xx) up to MAX_ATTEMPTS times with exponential backoff
    plus jitter. A 429 is handled specially: if Retry-After is small enough
    to wait out, we wait and retry once; if not (or we're still rate
    limited after waiting), we stop making requests for the rest of this
    run — counters.rate_limit_stop signals the crawl loop to end cleanly
    rather than keep going and misreport remaining markets as empty.
    client_error (other 4xx) is NOT retried — it's not transient."""
    if counters.total_requests >= REQUEST_BUDGET_PER_RUN:
        if not counters.budget_exhausted:
            counters.budget_exhausted = True
            counters.notes.append(
                f"request budget ({REQUEST_BUDGET_PER_RUN}/run) exhausted — remaining crawl work was "
                "skipped, not silently treated as complete"
            )
        return FetchResult(FetchOutcome.budget_exhausted)

    if counters.rate_limit_stop:
        return FetchResult(FetchOutcome.budget_exhausted)  # same "don't attempt" semantics

    last_result: FetchResult | None = None
    for attempt in range(MAX_ATTEMPTS):
        counters.total_requests += 1
        try:
            resp = client.get(path, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        except httpx.TimeoutException as exc:
            last_result = FetchResult(FetchOutcome.timeout, error=str(exc))
            _record_failure_category(counters, FetchOutcome.timeout)
            if attempt < MAX_ATTEMPTS - 1:
                _sleep_backoff(attempt)
            continue
        except httpx.HTTPError as exc:
            last_result = FetchResult(FetchOutcome.network_error, error=str(exc))
            _record_failure_category(counters, FetchOutcome.network_error)
            if attempt < MAX_ATTEMPTS - 1:
                _sleep_backoff(attempt)
            continue

        result = _classify_http_response(resp)
        last_result = result

        if result.outcome in (FetchOutcome.ok, FetchOutcome.ok_empty):
            return result

        if result.outcome == FetchOutcome.rate_limited:
            _record_failure_category(counters, FetchOutcome.rate_limited)
            wait = result.retry_after if result.retry_after is not None else RETRY_BACKOFF_SECONDS[min(attempt, 2)]
            if wait <= MAX_RATE_LIMIT_WAIT_SECONDS and attempt < MAX_ATTEMPTS - 1:
                time.sleep(wait)
                continue
            counters.rate_limit_stop = True
            counters.notes.append(
                f"rate-limited (HTTP 429) with Retry-After={result.retry_after} — stopping this run "
                "cleanly rather than waiting indefinitely or guessing at empty data"
            )
            return result

        if result.outcome == FetchOutcome.server_error:
            _record_failure_category(counters, FetchOutcome.server_error)
            if attempt < MAX_ATTEMPTS - 1:
                _sleep_backoff(attempt)
            continue

        if result.outcome in (FetchOutcome.client_error, FetchOutcome.invalid_response):
            _record_failure_category(counters, result.outcome)
            return result  # not retryable

    counters.notes.append(f"GET {path} {params} failed after {MAX_ATTEMPTS} attempts: {last_result}")
    return last_result if last_result is not None else FetchResult(FetchOutcome.network_error, error="exhausted retries")


def _sleep_backoff(attempt: int) -> None:
    base = RETRY_BACKOFF_SECONDS[min(attempt, len(RETRY_BACKOFF_SECONDS) - 1)]
    time.sleep(base + random.uniform(0, RETRY_JITTER_MAX_SECONDS))


# ---------------------------------------------------------------------------
# Crawl
# ---------------------------------------------------------------------------

def _list_catalog_markets(client: httpx.Client, counters: RunCounters) -> dict[str, str | None]:
    """Returns {market_name: district_name}. The catalog endpoint returns
    dicts with both fields — using it directly is more reliable than only
    inferring district from price records."""
    result = _http_get(client, "/v1/markets", {"state": KARNATAKA, "limit": 1000}, counters)
    time.sleep(REQUEST_PACING_SECONDS)
    if result.outcome != FetchOutcome.ok:
        return {}
    out: dict[str, str | None] = {}
    for item in result.data.get("data", []):
        if isinstance(item, dict):
            name = item.get("market")
            if name:
                out[name] = item.get("district")
        elif item:
            out[item] = None
    return out


def _sample_markets_from_broad_query(client: httpx.Client, counters: RunCounters) -> set[str]:
    """One unfiltered call surfaces up to 200 records across many markets —
    used only to discover market names missing from the (known-incomplete)
    catalog. Does not claim to find every missing market."""
    result = _http_get(client, "/v1/prices", {"state": KARNATAKA}, counters)
    time.sleep(REQUEST_PACING_SECONDS)
    if result.outcome not in (FetchOutcome.ok, FetchOutcome.ok_empty):
        return set()
    return {r.get("market") for r in result.records if r.get("market")}


def _fetch(client: httpx.Client, params: dict, counters: RunCounters) -> FetchResult:
    result = _http_get(client, "/v1/prices", params, counters)
    time.sleep(REQUEST_PACING_SECONDS)
    return result


def _exact_market_counts(records: list[dict]) -> Counter:
    """Phase 6C: the upstream market filter substring-matches, so a
    response to market="X" can contain records whose OWN market field is
    some other name Y (if X is a substring of Y). This counts records by
    their self-reported exact market name, which is what completeness and
    storage attribution are actually based on — never by the name queried."""
    return Counter(r.get("market") for r in records if r.get("market"))


def _subdivide_by_commodity(
    client: httpx.Client, db: Session, market_name: str, commodities: list[str], counters: RunCounters
) -> tuple[list[dict], bool]:
    """Returns (extra_records, fully_subdivided). fully_subdivided is True
    only if EVERY commodity in `commodities` is now covered — either
    already checkpointed done from a prior run, or freshly fetched this
    call. Root cause fix (Phase 6F): commodities already checkpointed as
    done (agri_repo.get_subdivided_commodities) are skipped entirely, and
    each newly-fetched commodity is checkpointed immediately
    (mark_commodity_subdivided) — not just at the end — so a run stopped
    partway by a 429 leaves real, resumable progress instead of forcing
    the next run to restart this market's subdivision from the first
    (alphabetically-sorted) commodity again."""
    already_done = agri_repo.get_subdivided_commodities(db, market_name)
    remaining = [c for c in commodities if c not in already_done]
    if already_done:
        counters.notes.append(
            f"market '{market_name}': resuming subdivision — {len(already_done)}/{len(commodities)} "
            f"commodities already checkpointed from a prior run, {len(remaining)} remaining"
        )

    extra: list[dict] = []
    fully = True  # if `remaining` is empty, this market's commodities are already fully covered
    for i, commodity in enumerate(remaining):
        if counters.budget_exhausted or counters.rate_limit_stop:
            counters.notes.append(
                f"market '{market_name}': only subdivided {i}/{len(remaining)} remaining commodities "
                "this run before stopping — checkpointed progress preserved for the next run"
            )
            fully = False
            break
        result = _fetch(client, {"state": KARNATAKA, "market": market_name, "commodity": commodity}, counters)
        if result.outcome not in (FetchOutcome.ok, FetchOutcome.ok_empty):
            fully = False
            continue
        records = result.records
        extra.extend(records)
        if len(records) == PAGE_CAP:
            # This commodity alone is still capped — try subdividing it
            # further by variety (confirmed live to be a genuine filter).
            varieties = sorted({r.get("variety") for r in records if r.get("variety")})
            variety_records, variety_complete = _subdivide_by_variety(
                client, market_name, commodity, varieties, counters
            )
            extra.extend(variety_records)
            if not variety_complete:
                fully = False
        # Checkpoint this commodity as done regardless of the above — even
        # if it stayed capped-unresolved after variety subdivision,
        # re-fetching it again next run would reproduce the same result,
        # so there's nothing to gain by leaving it off the done-list.
        agri_repo.mark_commodity_subdivided(db, market_name, commodity)
    return extra, fully


def _subdivide_by_variety(
    client: httpx.Client, market_name: str, commodity: str, varieties: list[str], counters: RunCounters
) -> tuple[list[dict], bool]:
    extra: list[dict] = []
    for i, variety in enumerate(varieties):
        if counters.budget_exhausted or counters.rate_limit_stop:
            counters.notes.append(
                f"market '{market_name}' / commodity '{commodity}': only subdivided {i}/{len(varieties)} "
                "observed varieties before stopping"
            )
            return extra, False
        result = _fetch(
            client,
            {"state": KARNATAKA, "market": market_name, "commodity": commodity, "variety": variety},
            counters,
        )
        if result.outcome not in (FetchOutcome.ok, FetchOutcome.ok_empty):
            return extra, False
        records = result.records
        extra.extend(records)
        if len(records) == PAGE_CAP:
            # Still capped even subdivided by variety — no further filter
            # axis is known to work. Honestly unresolved, not fabricated.
            counters.notes.append(
                f"market '{market_name}' / commodity '{commodity}' / variety '{variety}' is STILL at the "
                f"{PAGE_CAP}-record cap after subdividing by variety — no further safe subdivision axis is "
                "known; this slice's true total is unverified"
            )
            return extra, False
    return extra, True


def crawl_karnataka(client: httpx.Client, counters: RunCounters, db: Session, run_id: int) -> list[dict]:
    """Checkpoint-aware: markets already marked 'completed' in a prior run
    are skipped entirely (saving budget for incomplete work), unless this
    is the first time we've ever seen them. Returns the raw record list;
    deduplication/validation happen in ingest_records."""
    catalog = _list_catalog_markets(client, counters)
    catalog_markets = sorted(catalog.keys())

    sampled = _sample_markets_from_broad_query(client, counters)
    discovered = sorted(sampled - set(catalog_markets))
    if discovered:
        counters.notes.append(
            f"{len(discovered)} market(s) found in price data but missing from /v1/markets catalog: "
            + ", ".join(discovered)
        )
        counters.notes.append(
            "Market discovery is sample-based (one broad query) and cannot guarantee finding every "
            "market missing from the catalog — this crawl is best-effort, not proven-complete."
        )

    all_known_markets = catalog_markets + discovered
    counters.markets_discovered = len(all_known_markets)

    existing_checkpoints = {c.market_name: c for c in agri_repo.list_crawl_statuses(db)}
    already_completed = {
        name for name, cp in existing_checkpoints.items() if cp.status == CrawlStatus.completed
    }
    skipped_as_already_complete = [m for m in all_known_markets if m in already_completed]
    if skipped_as_already_complete:
        counters.notes.append(
            f"{len(skipped_as_already_complete)} market(s) already checkpointed 'completed' from a prior "
            "run were skipped to save budget: " + ", ".join(skipped_as_already_complete)
        )

    # Root cause fix (Phase 6F): a 'partial' market that already has
    # commodity-subdivision progress invested (e.g. one that hit the
    # 200-cap and is being worked through) is expensive to continue —
    # process it LAST, after every untouched/bycatch-only/failed market
    # has had a chance. Without this, an expensive in-progress market
    # positioned early in alphabetical order starves every market after
    # it of budget, run after run, exactly as observed in Phase 6E.
    def _has_subdivision_progress(name: str) -> bool:
        cp = existing_checkpoints.get(name)
        return bool(cp and cp.status == CrawlStatus.partial and cp.subdivided_commodities)

    pending_markets = [m for m in all_known_markets if m not in already_completed and not _has_subdivision_progress(m)]
    in_progress_markets = [m for m in all_known_markets if m not in already_completed and _has_subdivision_progress(m)]
    to_crawl = pending_markets + in_progress_markets
    if in_progress_markets:
        counters.notes.append(
            f"{len(in_progress_markets)} market(s) with existing commodity-subdivision progress "
            "deprioritized behind untouched markets this run: " + ", ".join(in_progress_markets)
        )

    all_records: list[dict] = []
    now = datetime.now(timezone.utc)

    for i, market_name in enumerate(to_crawl):
        if counters.budget_exhausted or counters.rate_limit_stop:
            remaining = to_crawl[i:]
            counters.markets_skipped_budget += len(remaining)
            counters.incomplete_markets.extend(remaining)
            counters.notes.append(
                f"{len(remaining)} market(s) never attempted this run — "
                + ("rate limit" if counters.rate_limit_stop else "request budget") + " stopped the crawl: "
                + ", ".join(remaining)
            )
            break

        counters.markets_attempted += 1
        try:
            result = _fetch(client, {"state": KARNATAKA, "market": market_name}, counters)
            if result.outcome == FetchOutcome.budget_exhausted:
                counters.markets_skipped_budget += 1
                counters.incomplete_markets.append(market_name)
                continue
            if result.outcome not in (FetchOutcome.ok, FetchOutcome.ok_empty):
                counters.markets_failed += 1
                counters.incomplete_markets.append(market_name)
                agri_repo.update_crawl_status(
                    db, market_name, status=CrawlStatus.failed, attempted_at=now, run_id=run_id,
                    notes=f"{result.outcome.value}: {result.error}",
                )
                continue

            records = result.records
            all_records.extend(records)
            exact_counts = _exact_market_counts(records)
            capped = len(records) == PAGE_CAP

            if not capped:
                # Under the cap: every exact market name in this response
                # (the target, and any substring "bycatch") is genuinely
                # complete — nothing was truncated.
                for exact_name, count in exact_counts.items():
                    agri_repo.update_crawl_status(
                        db, exact_name, status=CrawlStatus.completed, completed_at=now, run_id=run_id,
                        records_last_seen=count,
                    )
                    if exact_name != market_name:
                        counters.notes.append(
                            f"'{exact_name}' received bycatch data from substring-matching market "
                            f"'{market_name}' and was marked completed (response was under the cap)"
                        )
                counters.markets_completed += 1
            else:
                seen_commodities = sorted({r.get("commodity") for r in records if r.get("commodity")})
                counters.notes.append(
                    f"market '{market_name}' hit the {PAGE_CAP}-record cap "
                    f"({len(exact_counts)} distinct exact market name(s) in the response: "
                    f"{dict(exact_counts)}); subdividing by {len(seen_commodities)} commodities"
                )
                extra, fully = _subdivide_by_commodity(client, db, market_name, seen_commodities, counters)
                all_records.extend(extra)
                combined_exact_counts = _exact_market_counts(records + extra)

                if fully and len(exact_counts) == 1:
                    # Only the target market appeared even in the capped
                    # response, and we fully subdivided it — complete.
                    agri_repo.update_crawl_status(
                        db, market_name, status=CrawlStatus.completed, completed_at=now, run_id=run_id,
                        records_last_seen=combined_exact_counts.get(market_name, 0),
                    )
                    counters.markets_completed += 1
                else:
                    # Either subdivision didn't finish, or bycatch markets
                    # shared the capped response with the target — in that
                    # case we cannot be sure the target's own count wasn't
                    # crowded out by the bycatch market's records, so both
                    # stay 'partial', not 'completed'.
                    for exact_name, count in combined_exact_counts.items():
                        agri_repo.update_crawl_status(
                            db, exact_name, status=CrawlStatus.partial, attempted_at=now, run_id=run_id,
                            records_last_seen=count,
                            notes="capped response shared with another market and/or subdivision incomplete",
                        )
                    counters.markets_partial += 1
                    counters.incomplete_markets.append(market_name)
        except Exception as exc:  # one market failing must not abort the run
            counters.markets_failed += 1
            counters.incomplete_markets.append(market_name)
            counters.notes.append(f"market '{market_name}' raised an unexpected error: {exc}")
            agri_repo.update_crawl_status(
                db, market_name, status=CrawlStatus.failed, attempted_at=now, run_id=run_id, notes=str(exc)
            )

    return all_records


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------

def _flush_pending_batch(db: Session, pending: list[dict], counters: RunCounters) -> None:
    try:
        inserted, updated, unchanged = agri_repo.upsert_observations_batch(db, pending)
        db.commit()
        counters.records_inserted += inserted
        counters.records_updated += updated
        counters.records_unchanged += unchanged
        counters.records_skipped += unchanged
    except Exception as exc:  # one bad batch must not abort the whole run
        db.rollback()
        counters.records_rejected += len(pending)
        counters.records_skipped += len(pending)
        counters.notes.append(f"a batch of {len(pending)} record(s) failed to store and was rejected: {exc}")


def ingest_records(db: Session, run_id: int | None, raw_records: list[dict], counters: RunCounters) -> None:
    """Resolves each raw record's district/market/commodity (small, cached
    lookups) and batches rows into agri_repo.upsert_observations_batch — a
    single native INSERT ... ON CONFLICT statement per COMMIT_BATCH_SIZE
    rows, not one SELECT+INSERT/UPDATE+COMMIT per record (measured in
    Phase 6B to take hours for a real Karnataka-sized crawl)."""
    district_cache: dict[str, int] = {}
    market_cache: dict[str, int] = {}
    commodity_cache: dict[str, int] = {}
    seen_natural_keys: set[tuple] = set()
    pending: list[dict] = []

    for raw in raw_records:
        counters.records_fetched += 1
        try:
            norm = normalize_record(raw)

            if not norm.market_name or not norm.commodity_name or norm.arrival_date is None:
                counters.records_rejected += 1
                counters.records_skipped += 1
                counters.notes.append(f"rejected record with missing market/commodity/date: {raw!r}")
                continue

            natural_key = (norm.market_name, norm.commodity_name, norm.variety, norm.grade, norm.arrival_date)
            if natural_key in seen_natural_keys:
                counters.records_skipped += 1
                continue
            seen_natural_keys.add(natural_key)

            district_id = None
            if norm.district_name:
                district_id = district_cache.get(norm.district_name)
                if district_id is None:
                    district_id = agri_repo.get_or_create_district(db, norm.district_name).id
                    district_cache[norm.district_name] = district_id

            market_id = market_cache.get(norm.market_name)
            if market_id is None:
                market_id = agri_repo.get_or_create_market(db, norm.market_name, district_id).id
                market_cache[norm.market_name] = market_id

            commodity_id = commodity_cache.get(norm.commodity_name)
            if commodity_id is None:
                commodity_id = agri_repo.get_or_create_commodity(db, norm.commodity_name).id
                commodity_cache[norm.commodity_name] = commodity_id

            pending.append(dict(
                market_id=market_id,
                commodity_id=commodity_id,
                district_id=district_id,
                variety=norm.variety,
                grade=norm.grade,
                arrival_date=norm.arrival_date,
                min_price=norm.min_price,
                max_price=norm.max_price,
                modal_price=norm.modal_price,
                is_anomalous=norm.is_anomalous,
                anomaly_reason=norm.anomaly_reason,
                upstream_record_id=norm.upstream_record_id,
                retrieved_at=norm.retrieved_at,
                ingestion_run_id=run_id,
            ))
            if norm.is_anomalous:
                counters.anomalous_records += 1
            if counters.source_latest_observation_date is None or (
                norm.arrival_date and norm.arrival_date > counters.source_latest_observation_date
            ):
                counters.source_latest_observation_date = norm.arrival_date

            if len(pending) >= COMMIT_BATCH_SIZE:
                _flush_pending_batch(db, pending, counters)
                pending = []
        except Exception as exc:  # one bad record must not abort the whole run
            counters.records_rejected += 1
            counters.records_skipped += 1
            counters.notes.append(f"error preparing record {raw!r}: {exc}")

    _flush_pending_batch(db, pending, counters)
    counters.unique_records_fetched = len(seen_natural_keys)


def _build_error_summary(counters: RunCounters) -> str | None:
    parts = []
    if counters.markets_failed:
        parts.append(f"{counters.markets_failed} market(s) failed")
    if counters.failed_requests:
        parts.append(
            f"{counters.failed_requests} failed request attempt(s) "
            f"(timeout={counters.failed_requests_timeout}, 5xx={counters.failed_requests_5xx}, "
            f"429={counters.failed_requests_429}, other={counters.failed_requests_other})"
        )
    parts.extend(counters.notes)
    return " | ".join(parts) if parts else None


def _remaining_incomplete_work(db: Session) -> str | None:
    statuses = agri_repo.list_crawl_statuses(db)
    incomplete = [c.market_name for c in statuses if c.status != CrawlStatus.completed]
    if not incomplete:
        return None
    return f"{len(incomplete)} market(s) not yet checkpointed complete: " + ", ".join(sorted(incomplete))


def _full_coverage_achieved(db: Session) -> bool:
    statuses = agri_repo.list_crawl_statuses(db)
    if not statuses:
        return False
    return all(c.status == CrawlStatus.completed for c in statuses)


def run_ingestion(
    db: Session,
    *,
    base_url: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> AgriIngestionRun:
    """Entry point used by the admin endpoint (and by scripts/tests). Always
    records a run row — even on a crash — so ingestion history is never
    silently lost. Checkpoint-aware and resumable: markets already marked
    'completed' from a prior run are skipped to save budget. `transport` is
    exposed purely so tests can inject an httpx.MockTransport instead of
    hitting the real network.

    Raises ConflictError if another run is already genuinely in progress —
    this prevents two overlapping crawls (e.g. the admin endpoint triggered
    twice concurrently) from racing against the same shared upstream rate
    limit. A 'running' row older than STALE_RUNNING_AFTER_MINUTES is treated
    as abandoned by a crashed process, marked failed, and does not block a
    new run."""
    existing = agri_repo.get_active_running_run(db)
    if existing is not None:
        age = datetime.now(timezone.utc) - existing.started_at
        if age < timedelta(minutes=STALE_RUNNING_AFTER_MINUTES):
            raise ConflictError(
                f"Ingestion run {existing.id} is already in progress (started {age} ago) — "
                "wait for it to finish before starting another."
            )
        agri_repo.finalize_ingestion_run(
            db, existing,
            completed_at=datetime.now(timezone.utc),
            status=IngestionStatus.failed,
            error_summary=(
                (existing.error_summary + " | " if existing.error_summary else "")
                + "marked failed: 'running' row abandoned by a crashed process, superseded by a new run"
            ),
        )

    settings = get_settings()
    run = agri_repo.create_ingestion_run(db, started_at=datetime.now(timezone.utc))
    counters = RunCounters()

    try:
        with httpx.Client(base_url=base_url or settings.mandi_api_base_url, transport=transport) as client:
            raw_records = crawl_karnataka(client, counters, db, run.id)
        ingest_records(db, run.id, raw_records, counters)
        status = _determine_status(counters)
    except Exception as exc:
        status = IngestionStatus.failed
        counters.notes.append(f"ingestion crashed: {exc}")

    full_coverage = _full_coverage_achieved(db)
    remaining = _remaining_incomplete_work(db)

    return agri_repo.finalize_ingestion_run(
        db,
        run,
        completed_at=datetime.now(timezone.utc),
        status=status,
        records_fetched=counters.records_fetched,
        records_inserted=counters.records_inserted,
        records_updated=counters.records_updated,
        records_skipped=counters.records_skipped,
        anomalous_records=counters.anomalous_records,
        failed_requests=counters.failed_requests,
        markets_attempted=counters.markets_attempted,
        markets_failed=counters.markets_failed,
        markets_discovered=counters.markets_discovered,
        markets_completed=counters.markets_completed,
        markets_partial=counters.markets_partial,
        markets_skipped_budget=counters.markets_skipped_budget,
        unique_records_fetched=counters.unique_records_fetched,
        records_unchanged=counters.records_unchanged,
        records_rejected=counters.records_rejected,
        failed_requests_timeout=counters.failed_requests_timeout,
        failed_requests_5xx=counters.failed_requests_5xx,
        failed_requests_429=counters.failed_requests_429,
        failed_requests_other=counters.failed_requests_other,
        full_coverage_achieved=full_coverage,
        remaining_incomplete_work=remaining,
        source_latest_observation_date=counters.source_latest_observation_date,
        error_summary=_build_error_summary(counters),
    )


def _determine_status(counters: RunCounters) -> IngestionStatus:
    """A run is `succeeded` only if every market attempted this run
    completed cleanly with no failures, no rate-limit stop, and no budget
    exhaustion. Any of those makes it `partial` (real data was still
    ingested, just not proven complete) unless EVERY attempted market
    failed, in which case nothing usable was obtained and it's `failed`."""
    if counters.markets_attempted > 0 and counters.markets_failed == counters.markets_attempted:
        return IngestionStatus.failed
    if (
        counters.markets_failed > 0
        or counters.markets_partial > 0
        or counters.markets_skipped_budget > 0
        or counters.budget_exhausted
        or counters.rate_limit_stop
    ):
        return IngestionStatus.partial
    return IngestionStatus.succeeded
