import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiClient } from "../api/client";
import { toUserMessage } from "../utils/errorMessage";
import { useAuth } from "../context/AuthContext";
import { BrandMark } from "../components/BrandLogo";

export function ProfilePage() {
  const { user, logout, refreshProfile } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState(null);

  async function handleSave(event) {
    event.preventDefault();
    setSaving(true);
    setMessage(null);
    try {
      await apiClient.patch("/auth/me", { full_name: fullName || null });
      await refreshProfile();
      setMessage({ type: "success", text: "Saved." });
    } catch (err) {
      setMessage({ type: "error", text: toUserMessage(err, "Could not save.") });
    } finally {
      setSaving(false);
    }
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  if (!user) return null;

  return (
    <div className="mx-auto max-w-md px-4 py-16">
      <div className="flex items-center gap-3">
        <BrandMark className="h-10 w-10" />
        <div>
          <h1 className="text-xl font-semibold text-leaf-900">Your profile</h1>
          <p className="text-sm text-leaf-900/60">Your CropValue account</p>
        </div>
      </div>

      <dl className="mt-6 space-y-2 text-sm">
        <div className="flex justify-between">
          <dt className="text-leaf-900/50">Email</dt>
          <dd className="text-leaf-900">{user.email}</dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-leaf-900/50">Role</dt>
          <dd className="text-leaf-900">{user.role}</dd>
        </div>
      </dl>

      <form onSubmit={handleSave} className="mt-6 space-y-3">
        <div>
          <label htmlFor="profile-full-name" className="mb-1 block text-sm font-medium text-leaf-900/70">
            Display name
          </label>
          <input
            id="profile-full-name"
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="w-full rounded-md border border-cream-300 px-3 py-2 text-sm focus:border-leaf-500 focus:outline-none"
          />
        </div>
        {message && (
          <p className={`text-sm ${message.type === "error" ? "text-red-600" : "text-green-600"}`}>
            {message.text}
          </p>
        )}
        <button
          type="submit"
          disabled={saving}
          className="rounded-md bg-leaf-600 px-4 py-2 text-sm font-medium text-white hover:bg-leaf-700 disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save"}
        </button>
      </form>

      <button
        onClick={handleLogout}
        className="mt-8 text-sm font-medium text-leaf-900/50 hover:text-leaf-900/70"
      >
        Log out
      </button>
    </div>
  );
}
