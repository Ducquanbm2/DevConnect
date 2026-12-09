"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { TOKEN_STORAGE_KEY, apiClient } from "@/lib/api";
import type { ApiResponse, User } from "@/types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: {
    email: string;
    username: string;
    password: string;
    full_name?: string;
  }) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<User | null>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function sanitizeNextPath(nextParam: string | null | undefined): string {
  if (!nextParam) return "/";
  const trimmed = nextParam.trim();
  if (!trimmed.startsWith("/") || trimmed.startsWith("//") || trimmed.includes("\\")) {
    return "/";
  }
  return trimmed;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const refreshUser = useCallback(async (): Promise<User | null> => {
    const token = typeof window !== "undefined" ? localStorage.getItem(TOKEN_STORAGE_KEY) : null;
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const res = await apiClient.get<ApiResponse<User>>("/users/me");
      setUser(res.data.data);
      return res.data.data;
    } catch {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    const init = async () => {
      const token = localStorage.getItem(TOKEN_STORAGE_KEY);
      if (!token) {
        if (active) {
          setUser(null);
          setLoading(false);
        }
        return;
      }
      try {
        const res = await apiClient.get<ApiResponse<User>>("/users/me");
        if (active) setUser(res.data.data);
      } catch {
        localStorage.removeItem(TOKEN_STORAGE_KEY);
        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    };
    void init();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email: string, password: string): Promise<User> => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setUser(null);
    const res = await apiClient.post<ApiResponse<{ access_token: string; user: User }>>(
      "/auth/login",
      { email, password }
    );
    localStorage.setItem(TOKEN_STORAGE_KEY, res.data.data.access_token);
    setUser(res.data.data.user);
    return res.data.data.user;
  }, []);

  const register = useCallback(
    async (payload: {
      email: string;
      username: string;
      password: string;
      full_name?: string;
    }): Promise<User> => {
      const res = await apiClient.post<ApiResponse<User>>("/auth/register", payload);
      return res.data.data;
    },
    []
  );

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
