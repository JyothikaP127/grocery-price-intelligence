import { formatDate, formatPrice } from "../utils/format";

const ARROWS = { up: "▲", down: "▼", flat: "→" };

// Deliberately neutral styling regardless of direction — a price going up
// or down is not inherently good or bad, so color-coding it that way would
// imply a judgment the data doesn't support. The arrow glyph alone conveys
// direction; the two real dates compared are always shown alongside it.
export function TrendIndicator({ trend }) {
  if (!trend) {
    return (
      <p className="rounded-lg border border-cream-200 bg-white px-3 py-2 text-sm text-leaf-900/50">
        Not enough comparable history yet to show a price-movement indicator.
      </p>
    );
  }

  const { direction, absoluteChange, percentChange, latestDate, previousDate, latestIsAnomalous, previousIsAnomalous } = trend;

  return (
    <div className="rounded-lg border border-cream-200 bg-white px-3 py-2 text-sm">
      <span className="font-semibold text-leaf-900">
        {ARROWS[direction]}{" "}
        {percentChange != null
          ? `${percentChange >= 0 ? "+" : ""}${percentChange.toFixed(1)}%`
          : `${absoluteChange >= 0 ? "+" : ""}${formatPrice(absoluteChange)} (percent change unavailable — previous report was ₹0)`}
      </span>
      <span className="ml-2 text-leaf-900/50">
        modal price, {formatDate(previousDate)} → {formatDate(latestDate)}
      </span>
      {(latestIsAnomalous || previousIsAnomalous) && (
        <span className="ml-2 text-turmeric-600">⚠ one of the compared reports is flagged as anomalous</span>
      )}
    </div>
  );
}
