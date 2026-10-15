// Generic skeleton primitive — a plain pulsing block sized by whatever
// className the caller passes (e.g. "h-3 w-20"). Theme-neutral (cream/leaf
// pages and grocery pages can both use it) rather than hardcoding a color.
export function Skeleton({ className = "" }) {
  return <div className={`animate-pulse rounded bg-cream-200 ${className}`} />;
}

export function CardSkeleton() {
  return (
    <div className="animate-pulse rounded-xl border border-gray-200 bg-white p-4">
      <div className="h-4 w-3/4 rounded bg-gray-200" />
      <div className="mt-2 h-3 w-1/2 rounded bg-gray-100" />
      <div className="mt-4 h-3 w-1/3 rounded bg-gray-100" />
    </div>
  );
}

export function ProductGridSkeleton({ count = 8 }) {
  return (
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4" aria-hidden="true">
      {Array.from({ length: count }).map((_, i) => (
        <CardSkeleton key={i} />
      ))}
    </div>
  );
}

export function TableRowSkeleton() {
  return (
    <div className="flex animate-pulse items-center justify-between border-b border-gray-100 py-3">
      <div className="h-3 w-32 rounded bg-gray-200" />
      <div className="h-3 w-16 rounded bg-gray-200" />
    </div>
  );
}
