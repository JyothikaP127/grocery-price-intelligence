import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { SearchBar } from "../components/SearchBar";
import { CategoryPills } from "../components/CategoryPills";
import { ProductGrid } from "../components/ProductGrid";
import { ProductGridSkeleton } from "../components/Skeleton";
import { EmptyState } from "../components/EmptyState";
import { ErrorMessage } from "../components/ErrorMessage";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { searchProducts } from "../services/catalog";
import { toUserMessage } from "../utils/errorMessage";

const PAGE_SIZE = 24;

export function ProductsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const search = searchParams.get("search") ?? "";
  const categoryId = searchParams.get("category_id") ? Number(searchParams.get("category_id")) : null;
  const debouncedSearch = useDebouncedValue(search, 300);

  const [products, setProducts] = useState([]);
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    setOffset(0);

    searchProducts({ search: debouncedSearch, categoryId, offset: 0, limit: PAGE_SIZE })
      .then((data) => {
        if (cancelled) return;
        setProducts(data);
        setHasMore(data.length === PAGE_SIZE);
      })
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));

    return () => {
      cancelled = true;
    };
  }, [debouncedSearch, categoryId]);

  function handleCategorySelect(id) {
    const next = new URLSearchParams(searchParams);
    if (id) next.set("category_id", String(id));
    else next.delete("category_id");
    setSearchParams(next);
  }

  async function loadMore() {
    setLoadingMore(true);
    try {
      const nextOffset = offset + PAGE_SIZE;
      const data = await searchProducts({ search: debouncedSearch, categoryId, offset: nextOffset, limit: PAGE_SIZE });
      setProducts((prev) => [...prev, ...data]);
      setOffset(nextOffset);
      setHasMore(data.length === PAGE_SIZE);
    } catch (err) {
      setError(err);
    } finally {
      setLoadingMore(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <h1 className="text-xl font-semibold text-gray-900">Browse groceries</h1>

      <div className="mt-4 max-w-xl">
        <SearchBar initialValue={search} />
      </div>

      <div className="mt-4">
        <CategoryPills activeCategoryId={categoryId} onSelect={handleCategorySelect} />
      </div>

      <div className="mt-6">
        {loading && <ProductGridSkeleton count={PAGE_SIZE} />}

        {!loading && error && (
          <ErrorMessage
            message={toUserMessage(error, "Unable to load products.")}
            onRetry={() => setSearchParams(new URLSearchParams(searchParams))}
          />
        )}

        {!loading && !error && products.length === 0 && (
          <EmptyState
            title={search ? `No products matched "${search}".` : "No products found."}
            description="Try a different search term or category."
          />
        )}

        {!loading && !error && products.length > 0 && (
          <>
            <ProductGrid products={products} />
            {hasMore && (
              <div className="mt-6 flex justify-center">
                <button
                  type="button"
                  onClick={loadMore}
                  disabled={loadingMore}
                  className="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-white disabled:opacity-50"
                >
                  {loadingMore ? "Loading..." : "Load more"}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
