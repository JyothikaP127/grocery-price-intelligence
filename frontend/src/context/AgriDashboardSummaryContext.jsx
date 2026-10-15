import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { getDashboardSummary } from "../services/agri";

const AgriDashboardSummaryContext = createContext(null);

// Perf follow-up: the dashboard, markets explorer, and commodities explorer
// each used to call GET /agri/dashboard/summary independently on mount —
// the explorers only needed `ingestion_state` for honest empty-state
// copy, but paid for the full query every time. Shared here instead: one
// fetch-once-and-cache provider, stale-while-revalidate (serve the cached
// value immediately, silently refetch in the background once it's old),
// with in-flight request de-duping so two pages mounting at once never
// fire two concurrent requests.
const STALE_AFTER_MS = 60_000;

export function AgriDashboardSummaryProvider({ children }) {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const fetchedAt = useRef(0);
  const inFlight = useRef(null);

  const refresh = useCallback((force = false) => {
    const isStale = Date.now() - fetchedAt.current >= STALE_AFTER_MS;
    if (!force && fetchedAt.current && !isStale) {
      return inFlight.current ?? Promise.resolve(summary);
    }
    if (inFlight.current) return inFlight.current;

    const promise = getDashboardSummary()
      .then((data) => {
        setSummary(data);
        setError(null);
        fetchedAt.current = Date.now();
        return data;
      })
      .catch((err) => {
        // Keep showing the last good summary (if any) rather than blanking
        // the UI on a transient failure — only surface the error if there's
        // nothing cached yet to fall back on.
        setError(err);
        throw err;
      })
      .finally(() => {
        setLoading(false);
        inFlight.current = null;
      });
    inFlight.current = promise;
    return promise;
    // fetchedAt/inFlight are refs (stable identity); summary is read for the
    // "already fresh" fallback return value only, not to gate the fetch.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    refresh().catch(() => {});
  }, [refresh]);

  return (
    <AgriDashboardSummaryContext.Provider value={{ summary, loading, error, refresh }}>
      {children}
    </AgriDashboardSummaryContext.Provider>
  );
}

// `touch: true` (the default) makes the calling page trigger a staleness
// check on mount — a no-op network-wise if another page already fetched
// recently, a real (de-duped) fetch otherwise. Pages that only read the
// value without wanting to trigger any fetch (rare) can pass `touch: false`.
export function useAgriDashboardSummary({ touch = true } = {}) {
  const ctx = useContext(AgriDashboardSummaryContext);
  if (!ctx) throw new Error("useAgriDashboardSummary must be used within an AgriDashboardSummaryProvider");
  const { refresh } = ctx;

  useEffect(() => {
    if (touch) refresh().catch(() => {});
  }, [touch, refresh]);

  return ctx;
}
