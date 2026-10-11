import { Link, Navigate, useParams } from "react-router-dom";
import { useCategories } from "../hooks/useCategories";
import { Spinner } from "../components/Spinner";
import { EmptyState } from "../components/EmptyState";

// Thin by design: category browsing re-uses ProductsPage's search/filter UI
// rather than duplicating it. This page's only job is to validate the id
// and hand off to /products?category_id=... (or explain if it's invalid).
export function CategoryPage() {
  const { id } = useParams();
  const { categories, loading } = useCategories();

  if (loading) return <Spinner label="Loading category..." />;

  const category = categories.find((c) => String(c.id) === id);

  if (!category) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16">
        <EmptyState
          title="Category not found."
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

  return <Navigate to={`/products?category_id=${category.id}`} replace />;
}
