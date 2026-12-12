import React, { createContext, useContext, useEffect, useState } from "react";
import apiClient from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("neurocare_token"));
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem("neurocare_user");
    try {
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (token && !user) {
      setLoading(true);
      apiClient
        .get("/auth/me")
        .then((res) => {
          setUser(res.data);
          localStorage.setItem("neurocare_user", JSON.stringify(res.data));
        })
        .catch(() => {
          setToken(null);
          setUser(null);
          localStorage.removeItem("neurocare_token");
          localStorage.removeItem("neurocare_user");
        })
        .finally(() => setLoading(false));
    }
  }, [token, user]);

  const login = async (username, password) => {
    const res = await apiClient.post("/auth/login", { username, password });
    const { access_token, user: userData } = res.data;
    localStorage.setItem("neurocare_token", access_token);
    localStorage.setItem("neurocare_user", JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    return userData;
  };

  const logout = () => {
    localStorage.removeItem("neurocare_token");
    localStorage.removeItem("neurocare_user");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ token, user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
