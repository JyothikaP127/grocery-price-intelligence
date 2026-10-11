import { useCategories } from "../hooks/useCategories";

export function CategoryPills({ activeCategoryId, onSelect }) {
  const { categories, loading, error } = useCategories();

  if (loading) {
    return (
      <div className="flex gap-2 overflow-x-auto" aria-hidden="true">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="h-8 w-20 shrink-0 animate-pulse rounded-full bg-gray-100" />
        ))}
      </div>
    );
  }

  if (error || categories.length === 0) return null;

  return (
    <div className="flex gap-2 overflow-x-auto pb-1" role="group" aria-label="Filter by category">
      <button
        type="button"
        onClick={() => onSelect(null)}
        aria-pressed={!activeCategoryId}
        className={`shrink-0 rounded-full px-4 py-1.5 text-sm font-medium transition-colors ${
          !activeCategoryId
            ? "bg-emerald-600 text-white"
            : "bg-gray-100 text-gray-700 hover:bg-gray-200"
        }`}
      >
        All
      </button>
      {categories.map((category) => (
        <button
          key={category.id}
          type="button"
          onClick={() => onSelect(category.id)}
          aria-pressed={activeCategoryId === category.id}
          className={`shrink-0 rounded-full px-4 py-1.5 text-sm font-medium transition-colors ${
            activeCategoryId === category.id
              ? "bg-emerald-600 text-white"
              : "bg-gray-100 text-gray-700 hover:bg-gray-200"
          }`}
        >
          {category.name}
        </button>
      ))}
    </div>
  );
}
