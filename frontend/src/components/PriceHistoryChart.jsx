import { useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { buildPriceHistoryChartData, CHART_COLORS } from "../utils/chartData";
import { formatPrice } from "../utils/format";
import { EmptyState } from "./EmptyState";

export function PriceHistoryChart({ rows, sourceNameById }) {
  const { data, sourceLabels } = useMemo(() => buildPriceHistoryChartData(rows, sourceNameById), [rows, sourceNameById]);
  const [hidden, setHidden] = useState(() => new Set());

  if (data.length === 0) {
    return (
      <EmptyState
        title="No historical price data is available for this product in the selected area."
        description="Historical demo data may not have been generated for every product/area/source combination."
      />
    );
  }

  function toggleSource(label) {
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(label)) next.delete(label);
      else next.add(label);
      return next;
    });
  }

  return (
    <div className="h-80 w-full" role="img" aria-label="Line chart of historical prices by source over time">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
          <XAxis dataKey="date" tick={{ fontSize: 12 }} stroke="#9ca3af" />
          <YAxis
            tick={{ fontSize: 12 }}
            stroke="#9ca3af"
            tickFormatter={(v) => formatPrice(v)}
            width={70}
          />
          <Tooltip formatter={(value) => formatPrice(value)} />
          <Legend
            onClick={(e) => toggleSource(e.value)}
            wrapperStyle={{ cursor: "pointer", fontSize: 13 }}
          />
          {sourceLabels.map((label, i) => (
            <Line
              key={label}
              type="monotone"
              dataKey={label}
              stroke={CHART_COLORS[i % CHART_COLORS.length]}
              strokeWidth={2}
              dot={{ r: 3 }}
              connectNulls
              hide={hidden.has(label)}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
