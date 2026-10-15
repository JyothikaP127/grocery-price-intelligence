// Computes an honest "latest vs. previous report" price-movement
// indicator from a /agri/prices/history series (already sorted ascending
// by arrival_date, per the backend). Deliberately minimal: compares only
// the two most recent comparable points, states the real dates compared,
// and never predicts or implies a trend will continue — a thin factual
// delta, not a forecast.
//
// Returns null whenever a safe, meaningful comparison isn't possible:
// fewer than two points (insufficient history), a null modal price on
// either side (missing data for that report), or a non-finite number.
// percentChange is separately null when the previous price is exactly
// zero (division by zero guarded) — callers must fall back to the
// absolute change in that case, never show "Infinity%" or "NaN%".
export function computeTrend(series) {
  if (!Array.isArray(series) || series.length < 2) return null;

  const latest = series[series.length - 1];
  const previous = series[series.length - 2];

  const latestPrice = latest?.modal_price != null ? Number(latest.modal_price) : null;
  const previousPrice = previous?.modal_price != null ? Number(previous.modal_price) : null;

  if (latestPrice == null || previousPrice == null) return null;
  if (!Number.isFinite(latestPrice) || !Number.isFinite(previousPrice)) return null;

  const absoluteChange = latestPrice - previousPrice;
  const direction = absoluteChange > 0 ? "up" : absoluteChange < 0 ? "down" : "flat";
  const percentChange = previousPrice !== 0 ? (absoluteChange / previousPrice) * 100 : null;

  return {
    direction,
    absoluteChange,
    percentChange,
    latestDate: latest.arrival_date ?? null,
    previousDate: previous.arrival_date ?? null,
    latestIsAnomalous: Boolean(latest.is_anomalous),
    previousIsAnomalous: Boolean(previous.is_anomalous),
  };
}
