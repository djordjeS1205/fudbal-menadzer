import { createContext, useContext, useEffect, useState } from "react";
import { api, getToken, setToken } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [manager, setManager] = useState(null);
  const [loading, setLoading] = useState(Boolean(getToken()));

  async function loadManager() {
    try {
      setManager(await api("/auth/me"));
    } catch (error) {
      if (error.status === 401) {
        setToken(null);
      }
      setManager(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (getToken()) {
      loadManager();
    }
  }, []);

  async function login(username, password) {
    const data = await api("/auth/login", { method: "POST", form: { username, password } });
    setToken(data.access_token);
    setManager(await api("/auth/me"));
  }

  async function register(username, password) {
    await api("/auth/register", { method: "POST", body: { username, password } });
    await login(username, password);
  }

  function logout() {
    setToken(null);
    setManager(null);
  }

  const value = { manager, loading, login, register, logout, refresh: loadManager };
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}