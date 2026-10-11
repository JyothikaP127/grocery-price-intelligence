import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { createShoppingList, deleteShoppingList, listShoppingLists } from "../services/shoppingLists";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { toUserMessage } from "../utils/errorMessage";
import { formatDateTime } from "../utils/format";

export function ShoppingListsPage() {
  const navigate = useNavigate();
  const [lists, setLists] = useState(null);
  const [error, setError] = useState(null);
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);

  function refresh() {
    setError(null);
    listShoppingLists()
      .then(setLists)
      .catch(setError);
  }

  useEffect(refresh, []);

  async function handleCreate(event) {
    event.preventDefault();
    const name = newName.trim();
    if (!name) return;
    setCreating(true);
    try {
      const created = await createShoppingList(name);
      navigate(`/shopping-lists/${created.id}`);
    } catch (err) {
      setError(err);
    } finally {
      setCreating(false);
    }
  }

  async function handleDelete(listId) {
    if (!window.confirm("Delete this shopping list? This cannot be undone.")) return;
    try {
      await deleteShoppingList(listId);
      refresh();
    } catch (err) {
      setError(err);
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-xl font-semibold text-gray-900">My Shopping Lists</h1>

      <form onSubmit={handleCreate} className="mt-4 flex gap-2">
        <label htmlFor="new-shopping-list-name" className="sr-only">
          New list name
        </label>
        <input
          id="new-shopping-list-name"
          type="text"
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          placeholder="New list name (e.g. Weekly groceries)"
          className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={creating}
          className="shrink-0 rounded-md bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
        >
          {creating ? "Creating..." : "Create list"}
        </button>
      </form>

      {error && <ErrorMessage message={toUserMessage(error, "Unable to load shopping lists.")} />}

      {!error && lists === null && <Spinner label="Loading lists..." />}

      {!error && lists !== null && lists.length === 0 && (
        <div className="mt-6">
          <EmptyState title="No shopping lists yet." description="Create one above to start adding products." />
        </div>
      )}

      {!error && lists !== null && lists.length > 0 && (
        <ul className="mt-6 space-y-2">
          {lists.map((list) => (
            <li
              key={list.id}
              className="flex items-center justify-between rounded-xl border border-gray-200 bg-white p-4"
            >
              <Link to={`/shopping-lists/${list.id}`} className="flex-1">
                <p className="font-medium text-gray-900 hover:text-emerald-700">{list.name}</p>
                <p className="mt-0.5 text-xs text-gray-500">
                  {list.item_count} item{list.item_count === 1 ? "" : "s"} · updated {formatDateTime(list.updated_at)}
                </p>
              </Link>
              <button
                type="button"
                onClick={() => handleDelete(list.id)}
                className="ml-3 text-sm text-gray-400 hover:text-red-600"
                aria-label={`Delete ${list.name}`}
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
