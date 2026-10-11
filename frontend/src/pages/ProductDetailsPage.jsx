import { Link, useParams } from "react-router-dom";
import { useProduct } from "../hooks/useProduct";
import { usePriceComparison } from "../hooks/usePriceComparison";
import { useArea } from "../context/AreaContext";
import { AreaSelector } from "../components/AreaSelector";
import { PriceTable } from "../components/PriceTable";
import { Spinner } from "../components/Spinner";
import { TableRowSkeleton } from "../components/Skeleton";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { FavoriteButton } from "../components/FavoriteButton";
import { AddToListMenu } from "../components/AddToListMenu";
import { formatQuantity } from "../utils/format";
import { toUserMessage } from "../utils/errorMessage";

export function ProductDetailsPage() {
  const { id } = useParams();
  const productId = Number(id);
  const { product, loading: productLoading, error: productError } = useProduct(productId);
  const { area, areaId, loading: areaLoading } = useArea();
  const {
    comparison,
    loading: comparisonLoading,
    error: comparisonError,
  } = usePriceComparison(productId, areaId);

  if (productLoading) return <Spinner label="Loading product..." />;

  if (productError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16">
        <EmptyState
          title={toUserMessage(productError, "Product not found.")}
          description="It may have been removed, or the link is incorrect."
          action={
            <Link to="/products" className="text-sm font-medium text-emerald-700 hover:underline">
              Browse all products
            </Link>
          }
        />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <nav aria-label="Breadcrumb" className="text-sm text-gray-500">
        <Link to="/products" className="hover:text-emerald-700">
          Products
        </Link>
        {" / "}
        <Link to={`/categories/${product.category.id}`} className="hover:text-emerald-700">
          {product.category.name}
        </Link>
      </nav>

      <div className="mt-2 flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{product.name}</h1>
          <p className="mt-1 text-sm text-gray-500">
            {formatQuantity(product.quantity, product.unit)}
            {product.brand && ` · ${product.brand}`}
            {" · "}
            {product.category.name}
          </p>
          {product.normalized_quantity && (
            <p className="mt-0.5 text-xs text-gray-400">
              Normalized: {formatQuantity(product.normalized_quantity, product.normalized_unit)} (used for
              price-per-kg/litre comparisons)
            </p>
          )}
        </div>
        <div className="flex items-center gap-2">
          <FavoriteButton productId={product.id} className="border border-gray-200" />
          <AddToListMenu productId={product.id} />
        </div>
      </div>

      <div className="mt-8 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white p-4">
        <h2 className="font-semibold text-gray-900">
          Prices in {areaLoading ? "..." : area?.name ?? "your area"}
        </h2>
        <div className="w-48">
          <AreaSelector />
        </div>
      </div>

      <div className="mt-4">
        {(areaLoading || comparisonLoading) && (
          <div className="rounded-xl border border-gray-200 bg-white p-4">
            <TableRowSkeleton />
            <TableRowSkeleton />
            <TableRowSkeleton />
          </div>
        )}

        {!comparisonLoading && comparisonError && (
          <ErrorMessage message={toUserMessage(comparisonError, "Unable to load prices. Please try again.")} />
        )}

        {!comparisonLoading && !comparisonError && comparison && (
          <>
            <PriceTable comparison={comparison} areaName={area?.name} />
            <div className="mt-4 text-right">
              <Link
                to={`/price-history/${product.id}?area_id=${areaId ?? ""}`}
                className="text-sm font-medium text-emerald-700 hover:underline"
              >
                View price history →
              </Link>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
