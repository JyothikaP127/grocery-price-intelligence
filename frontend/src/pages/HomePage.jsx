import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function HomePage() {
  const { user } = useAuth();

  return (
    <div className="mx-auto max-w-2xl px-4 py-16">
      <h1 className="text-2xl font-semibold text-gray-900">
        Welcome{user?.full_name ? `, ${user.full_name}` : ""}.
      </h1>
      <p className="mt-2 text-gray-500">
        You're authenticated. Product search, price comparison, and the rest of the app land in later phases —
        this page is just the Phase 2 authentication foundation.
      </p>
      <Link to="/profile" className="mt-6 inline-block text-sm font-medium text-indigo-600 hover:underline">
        Go to your profile →
      </Link>
    </div>
  );
}
