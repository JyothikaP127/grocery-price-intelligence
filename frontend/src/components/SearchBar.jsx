import { useId, useState } from "react";
import { useNavigate } from "react-router-dom";

// Can appear more than once on a page at once (Navbar + page content) —
// useId() keeps each instance's label/input pairing valid.
export function SearchBar({ initialValue = "", placeholder = "Search for rice, dal, oil...", size = "md" }) {
  const [value, setValue] = useState(initialValue);
  const navigate = useNavigate();
  const inputId = useId();

  function handleSubmit(event) {
    event.preventDefault();
    const params = new URLSearchParams();
    if (value.trim()) params.set("search", value.trim());
    navigate(`/products?${params.toString()}`);
  }

  const sizing = size === "lg" ? "px-5 py-3.5 text-base" : "px-3.5 py-2 text-sm";

  return (
    <form onSubmit={handleSubmit} role="search" className="flex w-full gap-2">
      <label htmlFor={inputId} className="sr-only">
        Search products
      </label>
      <input
        id={inputId}
        data-testid="product-search"
        type="search"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={placeholder}
        className={`w-full rounded-md border border-gray-300 ${sizing} text-gray-900 placeholder:text-gray-400 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500`}
      />
      <button
        type="submit"
        className={`shrink-0 rounded-md bg-emerald-600 font-medium text-white hover:bg-emerald-700 ${sizing}`}
      >
        Search
      </button>
    </form>
  );
}
