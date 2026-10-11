import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { apiClient } from "../api/client";

const AuthContext = createContext(null);

// loading -> attempting silent refresh on initial app load
// authenticated -> user is set
// unauthenticated -> no valid session; show login
export function AuthProvider({ children }) {
  const [status, setStatus] = useState("loading");
  const [user, setUser] = useState(null);
  const bootstrapped = useRef(false);

  useEffect(() => {
    if (bootstrapped.current) return;
    bootstrapped.current = true;

    (async () => {
      const refreshed = await apiClient.bootstrap();
      if (!refreshed) {
        setStatus("unauthenticated");
        return;
      }
      try {
        const me = await apiClient.get("/auth/me");
        setUser(me);
        setStatus("authenticated");
      } catch {
        setStatus("unauthenticated");
      }
    })();
  }, []);

  useEffect(() => {
    // If a background request's refresh attempt fails later (session
    // expired/revoked while the app was open), fall back to logged-out.
    return apiClient.onAuthLost(() => {
      setUser(null);
      setStatus("unauthenticated");
    });
  }, []);

  const login = useCallback(async (email, password) => {
    const loggedInUser = await apiClient.login(email, password);
    setUser(loggedInUser);
    setStatus("authenticated");
    return loggedInUser;
  }, []);

  const register = useCallback(async (email, password, fullName) => {
    return apiClient.register(email, password, fullName);
  }, []);

  const logout = useCallback(async () => {
    await apiClient.logout();
    setUser(null);
    setStatus("unauthenticated");
  }, []);

  const refreshProfile = useCallback(async () => {
    const me = await apiClient.get("/auth/me");
    setUser(me);
    return me;
  }, []);

  return (
    <AuthContext.Provider value={{ status, user, login, register, logout, refreshProfile }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}
