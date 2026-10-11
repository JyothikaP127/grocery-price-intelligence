import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { addItem, createShoppingList, listShoppingLists } from "../services/shoppingLists";
import { ApiError } from "../api/client";

export function AddToListMenu({ productId }) {
  const { status } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [lists, setLists] = useState(null);
  const [newListName, setNewListName] = useState("");
  const [message, setMessage] = useState(null);
  const containerRef = useRef(null);

  useEffect(() => {
    function handleOutsideClick(event) {
      if (containerRef.current && !containerRef.current.contains(event.target)) setOpen(false);
    }
    document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, []);

  async function openMenu() {
    // See FavoriteButton for why "loading" must not be treated the same as
    // "unauthenticated" — it's the brief window right after a hard reload
    // while AuthContext silently re-checks the refresh cookie.
    if (status === "loading") return;
    if (status !== "authenticated") {
      navigate("/login");
      return;
    }
    setOpen(true);
    setMessage(null);
    if (lists === null) {
      try {
        setLists(await listShoppingLists());
      } catch {
        setLists([]);
      }
    }
  }

  async function handleAddTo(listId) {
    try {
      await addItem(listId, productId, 1);
      setMessage({ type: "success", text: "Added to list." });
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setMessage({ type: "info", text: "Already in that list." });
      } else {
        setMessage({ type: "error", text: "Could not add to that list." });
      }
    }
  }

  async function handleCreateAndAdd(event) {
    event.preventDefault();
    const name = newListName.trim();
    if (!name) return;
    try {
      const created = await createShoppingList(name);
      await addItem(created.id, productId, 1);
      setLists((prev) => [{ id: created.id, name: created.name, item_count: 1 }, ...(prev ?? [])]);
      setNewListName("");
      setMessage({ type: "success", text: `Created "${name}" and added.` });
    } catch {
      setMessage({ type: "error", text: "Could not create the list." });
    }
  }

  return (
    <div ref={containerRef} className="relative inline-block">
      <button
        type="button"
        onClick={openMenu}
        className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
      >
        Add to list
      </button>

      {open && (
        <div className="absolute right-0 z-10 mt-2 w-64 rounded-lg border border-gray-200 bg-white p-3 shadow-lg">
          <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">Your lists</p>
          <div className="mt-2 max-h-40 space-y-1 overflow-y-auto">
            {lists === null && <p className="text-sm text-gray-400">Loading...</p>}
            {lists !== null && lists.length === 0 && (
              <p className="text-sm text-gray-400">No lists yet — create one below.</p>
            )}
            {lists?.map((list) => (
              <button
                key={list.id}
                type="button"
                onClick={() => handleAddTo(list.id)}
                className="block w-full rounded-md px-2 py-1.5 text-left text-sm text-gray-700 hover:bg-emerald-50"
              >
                {list.name}
              </button>
            ))}
          </div>
          <form onSubmit={handleCreateAndAdd} className="mt-3 flex gap-1 border-t border-gray-100 pt-2">
            <label htmlFor="new-list-name" className="sr-only">
              New list name
            </label>
            <input
              id="new-list-name"
              type="text"
              value={newListName}
              onChange={(e) => setNewListName(e.target.value)}
              placeholder="New list name"
              className="w-full rounded-md border border-gray-300 px-2 py-1 text-sm focus:border-emerald-500 focus:outline-none"
            />
            <button type="submit" className="rounded-md bg-emerald-600 px-2 py-1 text-sm text-white hover:bg-emerald-700">
              +
            </button>
          </form>
          {message && (
            <p className={`mt-2 text-xs ${message.type === "error" ? "text-red-600" : "text-emerald-700"}`}>
              {message.text}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
