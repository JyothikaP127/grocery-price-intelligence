export function EmptyState({ title, description, action }) {
  return (
    <div className="rounded-xl border border-dashed border-cream-300 bg-cream-100/60 px-6 py-12 text-center">
      <p className="text-sm font-medium text-leaf-900/80">{title}</p>
      {description && <p className="mt-1 text-sm text-leaf-900/50">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
