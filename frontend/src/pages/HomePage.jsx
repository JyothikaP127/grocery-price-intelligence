import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { SearchBar } from "../components/SearchBar";
import { AreaSelector } from "../components/AreaSelector";
import { ProductGrid } from "../components/ProductGrid";
import { ProductGridSkeleton } from "../components/Skeleton";
import { ErrorMessage } from "../components/ErrorMessage";
import { DemoDataBanner } from "../components/DemoDataBanner";
import { useCategories } from "../hooks/useCategories";
import { useArea } from "../context/AreaContext";
import { searchProducts } from "../services/catalog";
import { toUserMessage } from "../utils/errorMessage";

const HOW_IT_WORKS = [
  { title: "Search", body: "Look up a grocery item by name — rice, dal, cooking oil, whatever's on your list." },
  { title: "Compare", body: "See the price for that exact product, from every source we have data for, in your area." },
  { title: "Pick the cheapest", body: "The lowest available price is clearly flagged, with the difference shown." },
];

export function HomePage() {
  const { categories } = useCategories();
  const { area } = useArea();
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    searchProducts({ limit: 8 })
      .then((data) => !cancelled && setProducts(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div>
      <section className="bg-emerald-700 px-4 py-14 text-white">
        <div className="mx-auto max-w-3xl text-center">
          <h1 className="text-3xl font-bold sm:text-4xl">Compare grocery prices around Bengaluru</h1>
          <p className="mt-3 text-emerald-50">
            Find the lowest available price for everyday groceries, compared across price sources in your area.
          </p>
          <div className="mt-8 flex flex-col gap-3 rounded-xl bg-white p-3 text-left shadow-lg sm:flex-row">
            <div className="flex-1">
              <SearchBar size="lg" />
            </div>
            <div className="sm:w-48">
              <AreaSelector label="Choose an area" className="h-full [&>select]:h-full" />
            </div>
          </div>
          <p className="mt-3 text-xs text-emerald-100">
            Prices shown are curated demo data for this project, not live market prices.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-10">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500">Popular categories</h2>
        <div className="mt-3 flex flex-wrap gap-2">
          {categories.map((category) => (
            <Link
              key={category.id}
              to={`/categories/${category.id}`}
              className="rounded-full border border-gray-200 bg-white px-4 py-1.5 text-sm font-medium text-gray-700 hover:border-emerald-300 hover:text-emerald-700"
            >
              {category.name}
            </Link>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-6">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
            A few things to get you started
          </h2>
          <Link to="/products" className="text-sm font-medium text-emerald-700 hover:underline">
            Browse all products →
          </Link>
        </div>
        <div className="mt-3">
          {loading && <ProductGridSkeleton count={8} />}
          {error && <ErrorMessage message={toUserMessage(error, "Unable to load products.")} />}
          {!loading && !error && <ProductGrid products={products} />}
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-10">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500">How it works</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          {HOW_IT_WORKS.map((step, i) => (
            <div key={step.title} className="rounded-xl border border-gray-200 bg-white p-5">
              <span className="text-xs font-semibold text-emerald-600">Step {i + 1}</span>
              <h3 className="mt-1 font-semibold text-gray-900">{step.title}</h3>
              <p className="mt-1 text-sm text-gray-500">{step.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 pb-12">
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
          <p className="text-sm font-medium text-amber-900">About the data on this site</p>
          <p className="mt-1 text-sm text-amber-800">
            This project uses a synthetic, curated dataset built for demonstration purposes — product names,
            price sources, and historical prices are illustrative, not scraped from or verified against any
            real retailer. {area ? `You're currently viewing prices for ${area.name}.` : ""}
          </p>
          <DemoDataBanner className="mt-2 text-amber-700" />
        </div>
      </section>
    </div>
  );
}
