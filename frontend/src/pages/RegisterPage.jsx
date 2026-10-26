import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toUserMessage } from "../utils/errorMessage";
import { useAuth } from "../context/AuthContext";
import { BrandMark, BrandWordmark } from "../components/BrandLogo";

export function RegisterPage() {
  const { register, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register(email, password, fullName);
      await login(email, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(toUserMessage(err, "Could not create your account. Please try again."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex items-center justify-center px-4 py-16">
      <div className="w-full max-w-sm rounded-xl border border-cream-200 bg-white p-8 shadow-sm">
        <div className="mb-5 flex flex-col items-center gap-2 text-center">
          <BrandMark className="h-12 w-12" />
          <p className="text-sm text-leaf-900/60">
            Join <BrandWordmark className="text-sm" /> to keep a watchlist of crops and markets.
          </p>
        </div>
        <h1 className="mb-6 text-xl font-semibold text-leaf-900">Create an account</h1>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="register-name" className="mb-1 block text-sm font-medium text-leaf-900/70">
              Name
            </label>
            <input
              id="register-name"
              type="text"
              autoComplete="name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full rounded-md border border-cream-300 px-3 py-2 text-sm focus:border-leaf-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="register-email" className="mb-1 block text-sm font-medium text-leaf-900/70">
              Email
            </label>
            <input
              id="register-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-md border border-cream-300 px-3 py-2 text-sm focus:border-leaf-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="register-password" className="mb-1 block text-sm font-medium text-leaf-900/70">
              Password
            </label>
            <input
              id="register-password"
              type="password"
              required
              minLength={8}
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-md border border-cream-300 px-3 py-2 text-sm focus:border-leaf-500 focus:outline-none"
            />
            <p className="mt-1 text-xs text-leaf-900/40">At least 8 characters.</p>
          </div>
          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}
          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-md bg-leaf-600 px-4 py-2 text-sm font-medium text-white hover:bg-leaf-700 disabled:opacity-50"
          >
            {submitting ? "Creating account..." : "Register"}
          </button>
        </form>
        <p className="mt-4 text-center text-sm text-leaf-900/50">
          Already have an account?{" "}
          <Link to="/login" className="font-medium text-leaf-700 hover:underline">
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}
