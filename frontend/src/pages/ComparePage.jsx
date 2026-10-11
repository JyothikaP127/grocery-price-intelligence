import { Link, useSearchParams } from "react-router-dom";
import { useProduct } from "../hooks/useProduct";
import { usePriceComparison } from "../hooks/usePriceComparison";
import { useArea } from "../context/AreaContext";
import { AreaSelector } from "../components/AreaSelector";
import { SearchBar } from "../components/SearchBar";
import { PriceTable } from "../components/PriceTable";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { toUserMessage } from "../utils/errorMessage";

// A lighter, shareable entry point into the same comparison view that
// /products/:id shows — reuses usePriceComparison + PriceTable rather than
// re-implementing the comparison logic.
export function ComparePage() {
  const [searchParams] = useSearchParams();
  const productId = searchParams.get("product_id") ? Number(searchParams.get("product_id")) : null;
  const { areaId: contextAreaId, area } = useArea();
  const areaId = searchParams.get("area_id") ? Number(searchParams.get("area_id")) : contextAreaId;

  const { product, loading: productLoading } = useProduct(productId);
  const { comparison, loading, error } = usePriceComparison(productId, areaId);

  if (!productId) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center">
        <h1 className="text-xl font-semibold text-gray-900">Compare prices</h1>
        <p className="mt-2 text-sm text-gray-500">Search for a product to compare its prices across sources.</p>
        <div className="mt-4">
          <SearchBar />
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      {productLoading ? (
        <Spinner label="Loading..." />
      ) : (
        <>
          <h1 className="text-xl font-semibold text-gray-900">{product ? `Compare: ${product.name}` : "Compare"}</h1>
          <div className="mt-4 flex items-center justify-between gap-3">
            <p className="text-sm text-gray-500">in {area?.name ?? "your area"}</p>
            <div className="w-48">
              <AreaSelector />
            </div>
          </div>
          <div className="mt-4">
            {loading && <Spinner label="Loading prices..." />}
            {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load prices.")} />}
            {!loading && !error && comparison && <PriceTable comparison={comparison} areaName={area?.name} />}
            {!loading && !error && !comparison && (
              <EmptyState title="Select an area to see prices." />
            )}
          </div>
          {product && (
            <p className="mt-6 text-sm">
              <Link to={`/products/${product.id}`} className="font-medium text-emerald-700 hover:underline">
                View full product details →
              </Link>
            </p>
          )}
        </>
      )}
    </div>
  );
}
