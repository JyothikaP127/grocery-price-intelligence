import { Suspense, lazy } from "react";
import { Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { AreaProvider } from "./context/AreaContext";
import { FavoritesProvider } from "./context/FavoritesContext";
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
import { NotFoundPage } from "./pages/NotFoundPage";

// Recharts is the single heaviest dependency in the bundle and is only
// needed on this one page — code-split it instead of shipping it to every
// visitor who never opens a price history chart.
const PriceHistoryPage = lazy(() => import("./pages/PriceHistoryPage").then((m) => ({ default: m.PriceHistoryPage })));

export default function App() {
  return (
    <AuthProvider>
      <AreaProvider>
        <FavoritesProvider>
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

              {/* Account-only. */}
              <Route element={<ProtectedRoute />}>
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="/favorites" element={<FavoritesPage />} />
                <Route path="/shopping-lists" element={<ShoppingListsPage />} />
                <Route path="/shopping-lists/:id" element={<ShoppingListDetailPage />} />
              </Route>

              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Routes>
        </FavoritesProvider>
      </AreaProvider>
    </AuthProvider>
  );
}
