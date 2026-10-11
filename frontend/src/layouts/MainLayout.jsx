import { Outlet } from "react-router-dom";
import { Navbar } from "../components/Navbar";

export function MainLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-gray-50">
      <Navbar />
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-gray-200 bg-white px-4 py-4 text-center text-xs text-gray-400">
        Grocery Price Intelligence Platform — a course project. All prices shown are curated demo data, not
        live market data.
      </footer>
    </div>
  );
}
