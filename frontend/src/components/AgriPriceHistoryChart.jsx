import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatPrice } from "../utils/format";
import { EmptyState } from "./EmptyState";

// Deliberately simpler than the grocery PriceHistoryChart (one series, not
// per-source) — an agri history point is either one market's raw modal
// price or a state-wide average, never several comparable sources at once.
export function AgriPriceHistoryChart({ series, mode }) {
  if (!series || series.length === 0) {
    return (
      <EmptyState
        title="No historical data available for this selection."
        description="Try a different date range, or omit the market filter to see the state average."
      />
    );
  }

  const data = series.map((point) => ({
    date: point.arrival_date,
    modal: point.modal_price != null ? Number(point.modal_price) : null,
    min: point.min_price != null ? Number(point.min_price) : null,
    max: point.max_price != null ? Number(point.max_price) : null,
    isAnomalous: point.is_anomalous,
  }));

  return (
    <div>
      <p className="mb-2 text-xs font-medium text-gray-500">
        {mode === "state_average"
          ? "State-wide daily average across all markets — not a single real trade price."
          : "Raw reported observations for this market."}
      </p>
      <div className="h-72 w-full" role="img" aria-label="Line chart of modal price over time">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis dataKey="date" tick={{ fontSize: 12 }} stroke="#9ca3af" />
            <YAxis tick={{ fontSize: 12 }} stroke="#9ca3af" tickFormatter={(v) => formatPrice(v)} width={70} />
            <Tooltip formatter={(value) => formatPrice(value)} />
            <Line type="monotone" dataKey="min" stroke="#cbd5e1" strokeWidth={1} dot={false} connectNulls name="Min" />
            <Line type="monotone" dataKey="max" stroke="#cbd5e1" strokeWidth={1} dot={false} connectNulls name="Max" />
            <Line
              type="monotone"
              dataKey="modal"
              stroke="#059669"
              strokeWidth={2}
              dot={{ r: 3 }}
              connectNulls
              name="Modal"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
