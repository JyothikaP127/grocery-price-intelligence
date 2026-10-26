import { Link, Outlet } from "react-router-dom";
import { Navbar } from "../components/Navbar";
import { BrandLogo } from "../components/BrandLogo";

export function MainLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-cream-50">
      <Navbar />
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-cream-200 bg-cream-100 px-4 py-6 text-center text-xs text-leaf-800/60">
        <div className="mx-auto flex max-w-3xl flex-col items-center gap-2">
          <Link to="/" className="rounded-md" aria-label="CropValue — home">
            <BrandLogo markClassName="h-7 w-7" wordmarkClassName="text-lg" />
          </Link>
          <p className="text-sm font-medium text-brand-forest">
            Real reported mandi prices from Karnataka's APMC markets — explore crops, compare markets and track
            trends.
          </p>
          <p>
            A course project. Mandi prices shown are real reported wholesale data from a third-party source (see
            each page for attribution and freshness) — not a live feed, and not retail/consumer prices.
          </p>
        </div>
      </footer>
    </div>
  );
}
