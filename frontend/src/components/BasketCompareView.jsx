import { formatPrice } from "../utils/format";
import { DemoDataBanner } from "./DemoDataBanner";

export function BasketCompareView({ compare }) {
  if (!compare) return null;

  return (
    <div className="space-y-8">
      <section>
        <h3 className="font-semibold text-gray-900">Buy Everything From One Source</h3>
        <p className="mt-1 text-sm text-gray-500">
          For each source, the total covers only the items that source actually carries in this area.
        </p>
        <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {compare.by_source.map((source) => (
            <div key={source.source_id} className="rounded-xl border border-gray-200 bg-white p-4">
              <p className="font-medium text-gray-900">{source.source_name}</p>
              <p className="mt-2 text-xl font-bold text-gray-900">
                {source.total !== null ? formatPrice(source.total, source.currency) : "—"}
              </p>
              <p className="mt-1 text-xs text-gray-500">Estimated Total</p>
              <p className="mt-3 text-sm text-gray-600">
                Items covered: <span className="font-medium">{source.items_covered}</span> / {source.items_total}
              </p>
              {source.items_covered < source.items_total && (
                <ul className="mt-1 list-inside list-disc text-xs text-amber-700">
                  {source.lines
                    .filter((l) => !l.is_available)
                    .map((l) => (
                      <li key={l.item_id}>{l.product_name} unavailable</li>
                    ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      </section>

      <section>
        <h3 className="font-semibold text-gray-900">Cheapest Among Available Demo Prices</h3>
        <p className="mt-1 text-sm text-gray-500">
          The lowest price found for each item individually, which may come from different sources — this is
          not a guarantee of the real-world cheapest price, only the lowest among this project's curated price
          records.
        </p>
        <div className="mt-3 overflow-x-auto rounded-xl border border-gray-200">
          <table className="w-full text-left text-sm">
            <thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500">
              <tr>
                <th scope="col" className="px-4 py-3 font-medium">Product</th>
                <th scope="col" className="px-4 py-3 font-medium">Selected Source</th>
                <th scope="col" className="px-4 py-3 font-medium">Price</th>
                <th scope="col" className="px-4 py-3 font-medium">Quantity</th>
                <th scope="col" className="px-4 py-3 font-medium">Subtotal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {compare.cheapest_per_item.lines.map((line) => (
                <tr key={line.item_id} className={line.is_available ? undefined : "bg-amber-50"}>
                  <td className="px-4 py-3 text-gray-900">{line.product_name}</td>
                  <td className="px-4 py-3 text-gray-500">{line.source_name ?? "—"}</td>
                  <td className="px-4 py-3 text-gray-900">
                    {line.is_available ? formatPrice(line.unit_price) : "unavailable"}
                  </td>
                  <td className="px-4 py-3 text-gray-500">{line.quantity}</td>
                  <td className="px-4 py-3 font-semibold text-gray-900">
                    {line.is_available ? formatPrice(line.subtotal) : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
          <div className="flex gap-8">
            <div>
              <p className="text-xs uppercase tracking-wide text-gray-500">Mixed-Source Estimated Total</p>
              <p className="text-2xl font-bold text-emerald-700">
                {compare.cheapest_per_item.mixed_total !== null
                  ? formatPrice(compare.cheapest_per_item.mixed_total, compare.cheapest_per_item.currency)
                  : "—"}
              </p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-wide text-gray-500">Sources Required</p>
              <p className="text-2xl font-bold text-gray-900">{compare.cheapest_per_item.distinct_sources_used}</p>
            </div>
          </div>
          <DemoDataBanner />
        </div>
      </section>
    </div>
  );
}
