import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { BrandLogo } from "./BrandLogo";

const navLinkClass = ({ isActive }) =>
  `rounded-md px-3 py-2 text-sm font-medium ${
    isActive ? "bg-leaf-100 text-leaf-800" : "text-leaf-900/70 hover:bg-cream-100 hover:text-leaf-900"
  }`;

export function Navbar() {
  const { status, user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  async function handleLogout() {
    await logout();
    setMobileOpen(false);
    navigate("/login");
  }

  return (
    <header className="border-b border-cream-200 bg-cream-50/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3">
        <Link to="/" className="flex shrink-0 items-center rounded-md" aria-label="CropValue — home">
          <BrandLogo markClassName="h-8 w-8 sm:h-9 sm:w-9" wordmarkClassName="text-xl sm:text-2xl" />
        </Link>

        <nav className="hidden items-center gap-1 md:flex" aria-label="Primary">
          <NavLink to="/" className={navLinkClass} end>
            Dashboard
          </NavLink>
          <NavLink to="/agri/markets" className={navLinkClass}>
            Markets
          </NavLink>
          <NavLink to="/agri/commodities" className={navLinkClass}>
            Commodities
          </NavLink>
          <NavLink to="/agri/compare" className={navLinkClass}>
            Compare
          </NavLink>
          {status === "authenticated" && (
            <NavLink to="/agri/watchlist" className={navLinkClass}>
              Watchlist
            </NavLink>
          )}
        </nav>

        <div className="hidden flex-1 md:block" />

        <div className="hidden shrink-0 items-center gap-2 md:flex">
          {status === "authenticated" ? (
            <>
              <Link to="/profile" className="text-sm font-medium text-leaf-900/80 hover:text-leaf-900">
                {user?.full_name || user?.email}
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="rounded-md border border-leaf-200 px-3 py-1.5 text-sm font-medium text-leaf-800 hover:bg-leaf-50"
              >
                Log out
              </button>
            </>
          ) : (
            <Link
              to="/login"
              className="rounded-md bg-leaf-600 px-3 py-1.5 text-sm font-medium text-white shadow-sm hover:bg-leaf-700"
            >
              Log in
            </Link>
          )}
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((v) => !v)}
          className="ml-auto rounded-md p-2 text-leaf-800 hover:bg-cream-100 md:hidden"
          aria-expanded={mobileOpen}
          aria-label="Toggle menu"
        >
          <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true">
            {mobileOpen ? (
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            ) : (
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
            )}
          </svg>
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-cream-200 bg-cream-50 px-4 py-4 md:hidden">
          <div className="space-y-3">
            <nav className="flex flex-col gap-1" aria-label="Primary">
              <NavLink to="/" className={navLinkClass} end onClick={() => setMobileOpen(false)}>
                Dashboard
              </NavLink>
              <NavLink to="/agri/markets" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                Markets
              </NavLink>
              <NavLink to="/agri/commodities" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                Commodities
              </NavLink>
              <NavLink to="/agri/compare" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                Compare
              </NavLink>
              {status === "authenticated" && (
                <NavLink to="/agri/watchlist" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                  Watchlist
                </NavLink>
              )}
            </nav>
            {status === "authenticated" ? (
              <div className="flex items-center justify-between border-t border-cream-200 pt-3">
                <Link to="/profile" className="text-sm font-medium text-leaf-900/80" onClick={() => setMobileOpen(false)}>
                  {user?.full_name || user?.email}
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="rounded-md border border-leaf-200 px-3 py-1.5 text-sm font-medium text-leaf-800"
                >
                  Log out
                </button>
              </div>
            ) : (
              <Link
                to="/login"
                onClick={() => setMobileOpen(false)}
                className="block rounded-md bg-leaf-600 px-3 py-2 text-center text-sm font-medium text-white"
              >
                Log in
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
