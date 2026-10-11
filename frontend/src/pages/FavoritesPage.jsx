import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listFavorites } from "../services/favorites";
import { useFavorites } from "../context/FavoritesContext";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { FavoriteButton } from "../components/FavoriteButton";
import { formatQuantity } from "../utils/format";
import { toUserMessage } from "../utils/errorMessage";

export function FavoritesPage() {
  const { isFavorite } = useFavorites();
  const [favorites, setFavorites] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    listFavorites()
      .then((data) => !cancelled && setFavorites(data))
      .catch((err) => !cancelled && setError(err));
    return () => {
      cancelled = true;
    };
  }, []);

  // Removing a favorite elsewhere (e.g. a heart icon on this very page)
  // updates FavoritesContext immediately; drop it from this page's list too
  // without waiting for a refetch.
  const visible = favorites?.filter((f) => isFavorite(f.product_id)) ?? null;

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="text-xl font-semibold text-gray-900">My Favorites</h1>

      {error && <ErrorMessage message={toUserMessage(error, "Unable to load favorites.")} />}

      {!error && visible === null && <Spinner label="Loading favorites..." />}

      {!error && visible !== null && visible.length === 0 && (
        <EmptyState
          title="No favorites yet."
          description="Save products you buy often so you can find them quickly."
          action={
            <Link to="/products" className="text-sm font-medium text-emerald-700 hover:underline">
              Browse products
            </Link>
          }
        />
      )}

      {!error && visible !== null && visible.length > 0 && (
        <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
          {visible.map((favorite) => (
            <div key={favorite.product_id} className="relative rounded-xl border border-gray-200 bg-white p-4">
              <FavoriteButton productId={favorite.product_id} className="absolute right-2 top-2" />
              <Link to={`/products/${favorite.product_id}`} className="block pr-6">
                <p className="font-medium text-gray-900 hover:text-emerald-700">{favorite.product.name}</p>
                <p className="mt-1 text-sm text-gray-500">
                  {formatQuantity(favorite.product.quantity, favorite.product.unit)}
                </p>
                {favorite.product.brand && <p className="mt-1 text-xs text-gray-400">{favorite.product.brand}</p>}
              </Link>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
