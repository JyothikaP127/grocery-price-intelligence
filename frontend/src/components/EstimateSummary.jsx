import { formatPrice } from "../utils/format";
import { DemoDataBanner } from "./DemoDataBanner";
import { EmptyState } from "./EmptyState";

export function EstimateSummary({ estimate }) {
  if (!estimate) return null;

  if (estimate.lines.length === 0) {
    return <EmptyState title="Add products to this list to see an estimated total." />;
  }

  return (
    <div>
      <div className="overflow-x-auto rounded-xl border border-gray-200">
        <table className="w-full text-left text-sm">
          <thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500">
            <tr>
              <th scope="col" className="px-4 py-3 font-medium">Product</th>
              <th scope="col" className="px-4 py-3 font-medium">Quantity</th>
              <th scope="col" className="px-4 py-3 font-medium">Unit Price</th>
              <th scope="col" className="px-4 py-3 font-medium">Estimated Subtotal</th>
              <th scope="col" className="px-4 py-3 font-medium">Availability</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {estimate.lines.map((line) => (
              <tr key={line.item_id} className={line.is_available ? undefined : "bg-amber-50"}>
                <td className="px-4 py-3 text-gray-900">{line.product_name}</td>
                <td className="px-4 py-3 text-gray-500">
                  {line.quantity} package{Number(line.quantity) === 1 ? "" : "s"}
                </td>
                <td className="px-4 py-3 text-gray-900">
                  {line.is_available ? formatPrice(line.unit_price) : "—"}
                  {line.source_name && <span className="ml-1 text-xs text-gray-400">({line.source_name})</span>}
                </td>
                <td className="px-4 py-3 font-semibold text-gray-900">
                  {line.is_available ? formatPrice(line.subtotal) : "—"}
                </td>
                <td className="px-4 py-3">
                  {line.is_available ? (
                    <span className="text-xs font-medium text-emerald-700">Available</span>
                  ) : (
                    <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800">
                      Unavailable in this area
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-wide text-gray-500">Estimated Total</p>
          <p className="text-2xl font-bold text-emerald-700">
            {estimate.estimated_total !== null ? formatPrice(estimate.estimated_total, estimate.currency) : "—"}
          </p>
          {estimate.unavailable_item_count > 0 && (
            <p className="mt-1 text-xs text-amber-700">
              {estimate.unavailable_item_count} item{estimate.unavailable_item_count === 1 ? "" : "s"} not
              included — unavailable in this area.
            </p>
          )}
        </div>
        <DemoDataBanner />
      </div>
    </div>
  );
}
