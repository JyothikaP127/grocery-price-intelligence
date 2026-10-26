import { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { AgriWatchlistProvider } from "./context/AgriWatchlistContext";
import { AgriDashboardSummaryProvider } from "./context/AgriDashboardSummaryContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { MainLayout } from "./layouts/MainLayout";
import { Spinner } from "./components/Spinner";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ProfilePage } from "./pages/ProfilePage";
import { AgriDashboardPage } from "./pages/AgriDashboardPage";
import { AgriMarketsPage } from "./pages/AgriMarketsPage";
import { AgriMarketDetailPage } from "./pages/AgriMarketDetailPage";
import { AgriCommoditiesPage } from "./pages/AgriCommoditiesPage";
import { AgriCommodityDetailPage } from "./pages/AgriCommodityDetailPage";
import { AgriComparePage } from "./pages/AgriComparePage";
import { AgriWatchlistPage } from "./pages/AgriWatchlistPage";
import { NotFoundPage } from "./pages/NotFoundPage";

// Recharts is the single heaviest dependency in the bundle and is only
// needed on the chart page — code-split it instead of shipping it to every
// visitor who never opens a price history chart.
const AgriPriceHistoryPage = lazy(() =>
  import("./pages/AgriPriceHistoryPage").then((m) => ({ default: m.AgriPriceHistoryPage })),
);

// Phase 8: the site is now agriculture-only. The former grocery platform's
// routes are preserved as redirects (not deleted) so old bookmarks/links
// land somewhere useful instead of a dead end; the grocery pages/components
// themselves, and all grocery backend data, remain in the repo untouched.
const LEGACY_GROCERY_PATHS = [
  "/products",
  "/products/:id",
  "/categories/:id",
  "/compare",
  "/price-history/:id",
  "/favorites",
  "/shopping-lists",
  "/shopping-lists/:id",
];

export default function App() {
  return (
    <AuthProvider>
      <AgriDashboardSummaryProvider>
        <AgriWatchlistProvider>
          <Routes>
            <Route element={<MainLayout />}>
              {/* The CropValue agricultural market site is the entire public site. */}
              <Route path="/" element={<AgriDashboardPage />} />
              <Route path="/agri" element={<Navigate to="/" replace />} />
              <Route path="/agri/markets" element={<AgriMarketsPage />} />
              <Route path="/agri/markets/:id" element={<AgriMarketDetailPage />} />
              <Route path="/agri/commodities" element={<AgriCommoditiesPage />} />
              <Route path="/agri/commodities/:id" element={<AgriCommodityDetailPage />} />
              <Route path="/agri/compare" element={<AgriComparePage />} />
              <Route
                path="/agri/history"
                element={
                  <Suspense fallback={<Spinner label="Loading chart..." />}>
                    <AgriPriceHistoryPage />
                  </Suspense>
                }
              />

              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              {/* Account-only. */}
              <Route element={<ProtectedRoute />}>
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/agri/watchlist" element={<AgriWatchlistPage />} />
              </Route>

              {/* Legacy grocery URLs redirect to the agri homepage. */}
              {LEGACY_GROCERY_PATHS.map((path) => (
                <Route key={path} path={path} element={<Navigate to="/" replace />} />
              ))}

              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Routes>
        </AgriWatchlistProvider>
      </AgriDashboardSummaryProvider>
    </AuthProvider>
  );
}
