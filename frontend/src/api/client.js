// Centralized API client. Nothing else in the app should call fetch()
// directly against the backend — this is the one place that knows the
// base URL, attaches the access token, and handles refresh-on-401.
//
// The access token lives ONLY in this module's memory (a plain variable),
// never in localStorage/sessionStorage. The refresh token is an httpOnly
// cookie the browser attaches automatically on same-site requests —
// JavaScript never sees it, which is the entire point.

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

let accessToken = null;
let refreshInFlight = null;
const authChangeListeners = new Set();

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === "string" ? detail : "Request failed");
    this.status = status;
    this.detail = detail;
  }
}

function setAccessToken(token) {
  accessToken = token;
}

function getAccessToken() {
  return accessToken;
}

// Lets AuthContext react when a background request discovers the session
// is gone (e.g. a 401 that refresh couldn't recover from).
function onAuthLost(listener) {
  authChangeListeners.add(listener);
  return () => authChangeListeners.delete(listener);
}

function notifyAuthLost() {
  accessToken = null;
  for (const listener of authChangeListeners) listener();
}

async function parseBody(response) {
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

async function refreshAccessToken() {
  if (refreshInFlight) return refreshInFlight;

  refreshInFlight = (async () => {
    try {
      const response = await fetch(`${BASE_URL}/auth/refresh`, {
        method: "POST",
        credentials: "include",
      });
      if (!response.ok) {
        notifyAuthLost();
        return false;
      }
      const body = await parseBody(response);
      setAccessToken(body.access_token);
      return true;
    } catch {
      notifyAuthLost();
      return false;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

const NO_RETRY_PATHS = new Set(["/auth/refresh", "/auth/login", "/auth/register"]);

async function request(path, { method = "GET", body, _isRetry = false } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;

  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    credentials: "include", // sends the httpOnly refresh cookie on same-site requests
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (response.status === 401 && !_isRetry && !NO_RETRY_PATHS.has(path)) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      return request(path, { method, body, _isRetry: true }); // retry exactly once
    }
  }

  const data = await parseBody(response);

  if (!response.ok) {
    if (response.status === 401) notifyAuthLost();
    throw new ApiError(response.status, data?.detail ?? response.statusText);
  }

  return data;
}

export const apiClient = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: "POST", body }),
  patch: (path, body) => request(path, { method: "PATCH", body }),
  delete: (path) => request(path, { method: "DELETE" }),

  // Auth-specific helpers kept here so every call site shares one
  // implementation of "how login/refresh/logout affect the in-memory token".
  async login(email, password) {
    const data = await request("/auth/login", { method: "POST", body: { email, password } });
    setAccessToken(data.access_token);
    return data.user;
  },

  async register(email, password, fullName) {
    return request("/auth/register", {
      method: "POST",
      body: { email, password, full_name: fullName || null },
    });
  },

  async logout() {
    try {
      await request("/auth/logout", { method: "POST" });
    } finally {
      setAccessToken(null);
    }
  },

  async bootstrap() {
    // Called once on app load: try to turn the httpOnly refresh cookie
    // into a fresh access token without requiring the user to log in again.
    return refreshAccessToken();
  },

  getAccessToken,
  onAuthLost,
};
