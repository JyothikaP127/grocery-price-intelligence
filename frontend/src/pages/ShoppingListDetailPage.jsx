import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useArea } from "../context/AreaContext";
import { AreaSelector } from "../components/AreaSelector";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { EstimateSummary } from "../components/EstimateSummary";
import { BasketCompareView } from "../components/BasketCompareView";
import { toUserMessage } from "../utils/errorMessage";
import { searchProducts } from "../services/catalog";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import {
  addItem,
  compareShoppingList,
  deleteShoppingList,
  estimateShoppingList,
  getShoppingList,
  removeItem,
  renameShoppingList,
  updateItemQuantity,
} from "../services/shoppingLists";
import { ApiError } from "../api/client";

export function ShoppingListDetailPage() {
  const { id } = useParams();
  const listId = Number(id);
  const navigate = useNavigate();
  const { areaId, area, loading: areaLoading } = useArea();

  const [list, setList] = useState(null);
  const [listError, setListError] = useState(null);

  const [renaming, setRenaming] = useState(false);
  const [nameDraft, setNameDraft] = useState("");

  const [productQuery, setProductQuery] = useState("");
  const debouncedQuery = useDebouncedValue(productQuery, 300);
  const [searchResults, setSearchResults] = useState([]);
  const [addError, setAddError] = useState(null);

  const [estimate, setEstimate] = useState(null);
  const [estimateError, setEstimateError] = useState(null);
  const [estimateLoading, setEstimateLoading] = useState(false);

  const [compare, setCompare] = useState(null);
  const [compareError, setCompareError] = useState(null);
  const [compareLoading, setCompareLoading] = useState(false);

  function refreshList() {
    setListError(null);
    getShoppingList(listId)
      .then((data) => {
        setList(data);
        setNameDraft(data.name);
      })
      .catch(setListError);
  }

  useEffect(refreshList, [listId]);

  useEffect(() => {
    if (!list || !areaId) {
      setEstimate(null);
      return;
    }
    setEstimateLoading(true);
    setEstimateError(null);
    estimateShoppingList(listId, areaId)
      .then(setEstimate)
      .catch(setEstimateError)
      .finally(() => setEstimateLoading(false));
  }, [list, areaId, listId]);

  useEffect(() => {
    if (!debouncedQuery.trim()) {
      setSearchResults([]);
      return;
    }
    let cancelled = false;
    searchProducts({ search: debouncedQuery, limit: 6 })
      .then((data) => !cancelled && setSearchResults(data))
      .catch(() => !cancelled && setSearchResults([]));
    return () => {
      cancelled = true;
    };
  }, [debouncedQuery]);

  async function handleRename(event) {
    event.preventDefault();
    const name = nameDraft.trim();
    if (!name) return;
    try {
      await renameShoppingList(listId, name);
      setRenaming(false);
      refreshList();
    } catch (err) {
      setListError(err);
    }
  }

  async function handleDeleteList() {
    if (!window.confirm("Delete this shopping list? This cannot be undone.")) return;
    try {
      await deleteShoppingList(listId);
      navigate("/shopping-lists", { replace: true });
    } catch (err) {
      setListError(err);
    }
  }

  async function handleAddProduct(productId) {
    setAddError(null);
    try {
      await addItem(listId, productId, 1);
      setProductQuery("");
      setSearchResults([]);
      refreshList();
    } catch (err) {
      setAddError(
        err instanceof ApiError && err.status === 409
          ? "That product is already on this list."
          : toUserMessage(err, "Could not add that product."),
      );
    }
  }

  async function handleQuantityChange(itemId, quantity) {
    if (!(quantity > 0)) return;
    try {
      await updateItemQuantity(listId, itemId, quantity);
      refreshList();
    } catch (err) {
      setListError(err);
    }
  }

  async function handleRemoveItem(itemId) {
    try {
      await removeItem(listId, itemId);
      refreshList();
    } catch (err) {
      setListError(err);
    }
  }

  async function handleCompare() {
    if (!areaId) return;
    setCompareLoading(true);
    setCompareError(null);
    try {
      setCompare(await compareShoppingList(listId, areaId));
    } catch (err) {
      setCompareError(err);
    } finally {
      setCompareLoading(false);
    }
  }

  if (listError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16">
        <EmptyState
          title={toUserMessage(listError, "Shopping list not found.")}
          action={
            <Link to="/shopping-lists" className="text-sm font-medium text-emerald-700 hover:underline">
              Back to your lists
            </Link>
          }
        />
      </div>
    );
  }

  if (!list) return <Spinner label="Loading list..." />;

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <Link to="/shopping-lists" className="text-sm text-gray-500 hover:text-emerald-700">
        ← My Shopping Lists
      </Link>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        {renaming ? (
          <form onSubmit={handleRename} className="flex gap-2">
            <label htmlFor="list-name" className="sr-only">
              List name
            </label>
            <input
              id="list-name"
              value={nameDraft}
              onChange={(e) => setNameDraft(e.target.value)}
              autoFocus
              className="rounded-md border border-gray-300 px-3 py-1.5 text-xl font-bold focus:border-emerald-500 focus:outline-none"
            />
            <button type="submit" className="rounded-md bg-emerald-600 px-3 py-1.5 text-sm text-white">
              Save
            </button>
            <button type="button" onClick={() => setRenaming(false)} className="rounded-md border px-3 py-1.5 text-sm">
              Cancel
            </button>
          </form>
        ) : (
          <h1 className="text-2xl font-bold text-gray-900">
            {list.name}{" "}
            <button
              type="button"
              onClick={() => setRenaming(true)}
              className="ml-1 text-sm font-normal text-gray-400 hover:text-emerald-700"
            >
              rename
            </button>
          </h1>
        )}
        <button type="button" onClick={handleDeleteList} className="text-sm text-gray-400 hover:text-red-600">
          Delete list
        </button>
      </div>

      {/* Add product */}
      <div className="mt-6 rounded-xl border border-gray-200 bg-white p-4">
        <label htmlFor="add-product-search" className="text-sm font-medium text-gray-700">
          Add a product
        </label>
        <input
          id="add-product-search"
          type="search"
          value={productQuery}
          onChange={(e) => setProductQuery(e.target.value)}
          placeholder="Search for rice, dal, oil..."
          className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
        />
        {addError && <p className="mt-1 text-sm text-red-600">{addError}</p>}
        {searchResults.length > 0 && (
          <ul className="mt-2 divide-y divide-gray-100 rounded-md border border-gray-100">
            {searchResults.map((product) => (
              <li key={product.id} className="flex items-center justify-between px-3 py-2">
                <span className="text-sm text-gray-800">
                  {product.name}{" "}
                  <span className="text-xs text-gray-400">
                    ({product.quantity} {product.unit}
                    {product.brand ? ` · ${product.brand}` : ""})
                  </span>
                </span>
                <button
                  type="button"
                  onClick={() => handleAddProduct(product.id)}
                  className="rounded-md bg-emerald-600 px-2 py-1 text-xs font-medium text-white hover:bg-emerald-700"
                >
                  Add
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Items */}
      <div className="mt-4">
        {list.items.length === 0 ? (
          <EmptyState title="This list has no products yet." description="Search above to add some." />
        ) : (
          <ul className="divide-y divide-gray-100 rounded-xl border border-gray-200 bg-white">
            {list.items.map((item) => (
              <li key={item.id} className="flex items-center justify-between gap-3 px-4 py-3">
                <div>
                  <p className="text-sm font-medium text-gray-900">{item.product.name}</p>
                  <p className="text-xs text-gray-500">
                    {item.product.quantity} {item.product.unit}
                    {item.product.brand && ` · ${item.product.brand}`}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <label htmlFor={`qty-${item.id}`} className="sr-only">
                    Quantity for {item.product.name}
                  </label>
                  <input
                    key={`${item.id}-${item.quantity}`}
                    id={`qty-${item.id}`}
                    type="number"
                    min="1"
                    step="1"
                    defaultValue={Number(item.quantity)}
                    onBlur={(e) => handleQuantityChange(item.id, Number(e.target.value))}
                    className="w-16 rounded-md border border-gray-300 px-2 py-1 text-sm focus:border-emerald-500 focus:outline-none"
                  />
                  <span className="text-xs text-gray-400">packages</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveItem(item.id)}
                    className="text-sm text-gray-400 hover:text-red-600"
                    aria-label={`Remove ${item.product.name}`}
                  >
                    Remove
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Area + estimate */}
      <div className="mt-8 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white p-4">
        <h2 className="font-semibold text-gray-900">Estimate for {areaLoading ? "..." : area?.name ?? "your area"}</h2>
        <div className="w-48">
          <AreaSelector />
        </div>
      </div>

      <div className="mt-4">
        {!areaId && <EmptyState title="Select an area above to see an estimated total." />}
        {areaId && estimateLoading && <Spinner label="Calculating estimate..." />}
        {areaId && !estimateLoading && estimateError && (
          <ErrorMessage message={toUserMessage(estimateError, "Unable to calculate the estimate.")} />
        )}
        {areaId && !estimateLoading && !estimateError && <EstimateSummary estimate={estimate} />}
      </div>

      {/* Basket comparison */}
      {list.items.length > 0 && (
        <div className="mt-8">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-gray-900">Compare across sources</h2>
            <button
              type="button"
              onClick={handleCompare}
              disabled={!areaId || compareLoading}
              className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
            >
              {compareLoading ? "Comparing..." : "Compare sources"}
            </button>
          </div>
          <div className="mt-4">
            {compareError && <ErrorMessage message={toUserMessage(compareError, "Unable to compare sources.")} />}
            {compare && <BasketCompareView compare={compare} />}
          </div>
        </div>
      )}
    </div>
  );
}
