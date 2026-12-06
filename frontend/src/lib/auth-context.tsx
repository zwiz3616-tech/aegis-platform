"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiRequest, clearTokens, setTokens } from "./api-client";
import type { TokenResponse, User } from "./types";

interface AuthContextValue {
  user: User | null;
  organizationId: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [organizationId, setOrganizationId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const hasToken = typeof window !== "undefined" && window.localStorage.getItem("aegis_access_token");
    if (!hasToken) {
      setIsLoading(false);
      return;
    }
    apiRequest<User>("/auth/me")
      .then((me) => setUser(me))
      .catch(() => clearTokens())
      .finally(() => setIsLoading(false));
  }, []);

  const login = useCallback(
    async (email: string, password: string) => {
      const resp = await apiRequest<TokenResponse>("/auth/login", {
        method: "POST",
        body: { email, password },
      });
      setTokens(resp.access_token, resp.refresh_token);
      setUser(resp.user);
      setOrganizationId(resp.organization_id);
      router.push("/executive");
    },
    [router]
  );

  const logout = useCallback(() => {
    clearTokens();
    setUser(null);
    setOrganizationId(null);
    router.push("/login");
  }, [router]);

  return (
    <AuthContext.Provider value={{ user, organizationId, isLoading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
