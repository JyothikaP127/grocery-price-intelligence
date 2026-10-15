import { Outlet } from "react-router-dom";
import { Navbar } from "../components/Navbar";

export function MainLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-cream-50">
      <Navbar />
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-cream-200 bg-cream-100 px-4 py-4 text-center text-xs text-leaf-800/60">
        A course project. Mandi prices shown are real reported wholesale data from a third-party source (see
        each page for attribution and freshness) — not a live feed, and not retail/consumer prices.
      </footer>
    </div>
  );
}
