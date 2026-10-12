import { Suspense, lazy } from "react";
import { Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { AreaProvider } from "./context/AreaContext";
import { FavoritesProvider } from "./context/FavoritesContext";
import { AgriWatchlistProvider } from "./context/AgriWatchlistContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { MainLayout } from "./layouts/MainLayout";
import { Spinner } from "./components/Spinner";
import { HomePage } from "./pages/HomePage";
import { ProductsPage } from "./pages/ProductsPage";
import { ProductDetailsPage } from "./pages/ProductDetailsPage";
import { CategoryPage } from "./pages/CategoryPage";
import { ComparePage } from "./pages/ComparePage";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ProfilePage } from "./pages/ProfilePage";
import { FavoritesPage } from "./pages/FavoritesPage";
import { ShoppingListsPage } from "./pages/ShoppingListsPage";
import { ShoppingListDetailPage } from "./pages/ShoppingListDetailPage";
import { AgriDashboardPage } from "./pages/AgriDashboardPage";
import { AgriMarketsPage } from "./pages/AgriMarketsPage";
import { AgriMarketDetailPage } from "./pages/AgriMarketDetailPage";
import { AgriCommoditiesPage } from "./pages/AgriCommoditiesPage";
import { AgriCommodityDetailPage } from "./pages/AgriCommodityDetailPage";
import { AgriComparePage } from "./pages/AgriComparePage";
import { AgriWatchlistPage } from "./pages/AgriWatchlistPage";
import { NotFoundPage } from "./pages/NotFoundPage";

// Recharts is the single heaviest dependency in the bundle and is only
// needed on a handful of chart pages — code-split it instead of shipping
// it to every visitor who never opens a price history chart.
const PriceHistoryPage = lazy(() => import("./pages/PriceHistoryPage").then((m) => ({ default: m.PriceHistoryPage })));
const AgriPriceHistoryPage = lazy(() =>
  import("./pages/AgriPriceHistoryPage").then((m) => ({ default: m.AgriPriceHistoryPage })),
);

export default function App() {
  return (
    <AuthProvider>
      <AreaProvider>
        <FavoritesProvider>
          <AgriWatchlistProvider>
            <Routes>
              <Route element={<MainLayout />}>
                {/* Public: browsing and comparison never require an account. */}
                <Route path="/" element={<HomePage />} />
                <Route path="/products" element={<ProductsPage />} />
                <Route path="/products/:id" element={<ProductDetailsPage />} />
                <Route path="/categories/:id" element={<CategoryPage />} />
                <Route path="/compare" element={<ComparePage />} />
                <Route
                  path="/price-history/:id"
                  element={
                    <Suspense fallback={<Spinner label="Loading chart..." />}>
                      <PriceHistoryPage />
                    </Suspense>
                  }
                />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />

                {/* Agricultural Market Intelligence — also public browsing. */}
                <Route path="/agri" element={<AgriDashboardPage />} />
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

                {/* Account-only. */}
                <Route element={<ProtectedRoute />}>
                  <Route path="/profile" element={<ProfilePage />} />
                  <Route path="/favorites" element={<FavoritesPage />} />
                  <Route path="/shopping-lists" element={<ShoppingListsPage />} />
                  <Route path="/shopping-lists/:id" element={<ShoppingListDetailPage />} />
                  <Route path="/agri/watchlist" element={<AgriWatchlistPage />} />
                </Route>

                <Route path="*" element={<NotFoundPage />} />
              </Route>
            </Routes>
          </AgriWatchlistProvider>
        </FavoritesProvider>
      </AreaProvider>
    </AuthProvider>
  );
}
