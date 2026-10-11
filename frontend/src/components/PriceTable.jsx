import { formatDateTime, formatPrice } from "../utils/format";
import { DemoDataBanner } from "./DemoDataBanner";
import { EmptyState } from "./EmptyState";

export function PriceTable({ comparison, areaName }) {
  const entries = comparison?.entries ?? [];

  if (entries.length === 0) {
    return (
      <EmptyState
        title="No price data is available for this product in the selected area."
        description="Try a different area, or check back after more demo data is added."
      />
    );
  }

  const highest = Math.max(...entries.map((e) => Number(e.price)));
  const lowest = Number(comparison.lowest_price);
  const difference = entries.length > 1 ? highest - lowest : 0;

  return (
    <div>
      <div className="overflow-x-auto rounded-xl border border-gray-200">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">Prices for this product in {areaName ?? "the selected area"}</caption>
          <thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500">
            <tr>
              <th scope="col" className="px-4 py-3 font-medium">
                Source
              </th>
              <th scope="col" className="px-4 py-3 font-medium">
                Price
              </th>
              <th scope="col" className="px-4 py-3 font-medium">
                Recorded
              </th>
              <th scope="col" className="px-4 py-3 font-medium">
                <span className="sr-only">Status</span>
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {entries.map((entry) => (
              <tr key={entry.source_id} className={entry.is_lowest ? "bg-emerald-50" : undefined}>
                <td className="px-4 py-3 text-gray-900">{entry.source_name}</td>
                <td className="px-4 py-3 font-semibold text-gray-900">
                  {formatPrice(entry.price, entry.currency)}
                </td>
                <td className="px-4 py-3 text-gray-500">{formatDateTime(entry.recorded_at)}</td>
                <td className="px-4 py-3">
                  {entry.is_lowest && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-800">
                      ✓ Lowest price
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
        <div className="flex gap-8">
          <div>
            <p className="text-xs uppercase tracking-wide text-gray-500">Lowest price</p>
            <p className="text-2xl font-bold text-emerald-700">{formatPrice(comparison.lowest_price)}</p>
          </div>
          {entries.length > 1 && (
            <div>
              <p className="text-xs uppercase tracking-wide text-gray-500">Difference</p>
              <p className="text-2xl font-bold text-gray-900">{formatPrice(difference)}</p>
            </div>
          )}
        </div>
        <DemoDataBanner />
      </div>
    </div>
  );
}
