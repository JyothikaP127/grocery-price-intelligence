import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useFavorites } from "../context/FavoritesContext";

export function FavoriteButton({ productId, className = "" }) {
  const { status } = useAuth();
  const navigate = useNavigate();
  const { isFavorite, toggleFavorite } = useFavorites();
  const [pending, setPending] = useState(false);
  const favorited = isFavorite(productId);

  async function handleClick(event) {
    // ProductCard wraps this in a <Link> — don't navigate to the product
    // when the user meant to toggle the favorite.
    event.preventDefault();
    event.stopPropagation();

    // On a hard page reload, AuthContext briefly reports "loading" (it's
    // silently re-checking the httpOnly refresh cookie) even for an
    // already-logged-in user — a click that lands in that window must not
    // be treated as "not authenticated" and bounced to /login. The button
    // is also disabled while loading (see below) so this is a defensive
    // second line, not the only guard.
    if (status === "loading") return;

    if (status !== "authenticated") {
      navigate("/login");
      return;
    }
    setPending(true);
    try {
      await toggleFavorite(productId);
    } catch {
      // toggleFavorite already rolled back optimistic state; nothing else to do.
    } finally {
      setPending(false);
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={pending || status === "loading"}
      aria-pressed={favorited}
      aria-label={favorited ? "Remove from favorites" : "Add to favorites"}
      title={favorited ? "Remove from favorites" : "Add to favorites"}
      className={`rounded-full p-1.5 text-lg leading-none transition-colors ${
        favorited ? "text-rose-600 hover:text-rose-700" : "text-gray-300 hover:text-rose-500"
      } ${className}`}
    >
      {favorited ? "♥" : "♡"}
    </button>
  );
}
