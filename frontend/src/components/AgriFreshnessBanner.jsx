import { useEffect, useState } from "react";
import { getFreshness } from "../services/agri";
import { formatDate } from "../utils/format";

// Shown on every agricultural page that displays a price. Per the
// Phase 5B/6 source-investigation findings: this data must never be
// called "live" — it's a periodic retrieval from an upstream API, and the
// actual gap between "today" and the latest reported date can be weeks.
// Every number here comes from the backend's own date arithmetic
// (GET /agri/meta/freshness), never computed or guessed in the frontend.
export function AgriFreshnessBanner({ className = "" }) {
  const [freshness, setFreshness] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    getFreshness()
      .then((data) => !cancelled && setFreshness(data))
      .catch((err) => !cancelled && setError(err));
    return () => {
      cancelled = true;
    };
  }, []);

  if (error || !freshness) return null;

  if (!freshness.latest_observation_date) {
    return (
      <div className={`rounded-lg border border-cream-200 bg-cream-100 px-3 py-2 text-xs text-leaf-900/60 ${className}`}>
        No agricultural observations have been loaded into this deployment yet — there is no "latest date" to
        show. This is reported market data retrieved periodically from the upstream source — never real-time.
      </div>
    );
  }

  const days = freshness.days_since_latest_observation;

  return (
    <div
      className={`rounded-lg border px-3 py-2 text-xs ${
        freshness.is_stale
          ? "border-turmeric-200 bg-turmeric-50 text-turmeric-700"
          : "border-cream-200 bg-cream-100 text-leaf-900/60"
      } ${className}`}
    >
      Latest available mandi data: <strong>{formatDate(freshness.latest_observation_date)}</strong>
      {days != null && (
        <>
          {" "}
          ({days} day{days === 1 ? "" : "s"} ago)
        </>
      )}
      . This is reported market data retrieved periodically from the upstream source — never real-time.
    </div>
  );
}
