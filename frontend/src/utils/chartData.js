import { formatDate } from "./format";

// Pivots raw price rows (one row per observation) into one row per date
// with a column per source, which is what Recharts' <LineChart> wants.
// Rows from different sources that land on the same calendar day are
// merged into the same point even if their exact timestamps differ by a
// few seconds (an artifact of how the seed script generated them).
export function buildPriceHistoryChartData(rows, sourceNameById) {
  const byDate = new Map();
  const sourceLabels = new Set();

  for (const row of rows) {
    const dateLabel = formatDate(row.recorded_at);
    const sourceLabel = sourceNameById.get(row.source_id) ?? `Source ${row.source_id}`;
    sourceLabels.add(sourceLabel);

    if (!byDate.has(dateLabel)) {
      byDate.set(dateLabel, { date: dateLabel, _sortKey: row.recorded_at });
    }
    byDate.get(dateLabel)[sourceLabel] = Number(row.price);
  }

  const data = Array.from(byDate.values()).sort((a, b) => new Date(a._sortKey) - new Date(b._sortKey));
  return { data, sourceLabels: Array.from(sourceLabels) };
}

export const CHART_COLORS = ["#059669", "#2563eb", "#d97706", "#dc2626", "#7c3aed", "#0891b2"];
