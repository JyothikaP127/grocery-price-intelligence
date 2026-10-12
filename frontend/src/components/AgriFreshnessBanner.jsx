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

  const days = freshness.days_since_latest_observation;

  return (
    <div
      className={`rounded-lg border px-3 py-2 text-xs ${
        freshness.is_stale ? "border-amber-200 bg-amber-50 text-amber-800" : "border-gray-200 bg-gray-50 text-gray-600"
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
