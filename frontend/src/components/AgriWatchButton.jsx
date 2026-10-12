import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useAgriWatchlist } from "../context/AgriWatchlistContext";

// Same guard pattern as FavoriteButton: a click during AuthContext's
// transient "loading" state (silent refresh-cookie check on page load)
// must not be treated as "not logged in" and bounce an already-logged-in
// user to /login.
export function AgriWatchButton({ watchType, commodityId = null, marketId = null, className = "" }) {
  const { status } = useAuth();
  const navigate = useNavigate();
  const { isWatched, toggleWatch } = useAgriWatchlist();
  const [pending, setPending] = useState(false);
  const watched = isWatched(watchType, commodityId, marketId);

  async function handleClick() {
    if (status === "loading") return;
    if (status !== "authenticated") {
      navigate("/login");
      return;
    }
    setPending(true);
    try {
      await toggleWatch(watchType, commodityId, marketId);
    } catch {
      // toggleWatch already rolled back optimistic state where applicable.
    } finally {
      setPending(false);
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={pending || status === "loading"}
      aria-pressed={watched}
      className={`rounded-md border px-3 py-1.5 text-sm font-medium transition-colors disabled:opacity-50 ${
        watched
          ? "border-emerald-600 bg-emerald-50 text-emerald-700 hover:bg-emerald-100"
          : "border-gray-300 text-gray-700 hover:bg-gray-50"
      } ${className}`}
    >
      {watched ? "★ Watching" : "☆ Watch"}
    </button>
  );
}
