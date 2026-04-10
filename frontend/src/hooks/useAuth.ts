// src/hooks/useAuth.ts
import { useState, useEffect, createContext, useContext } from "react";
import { authApi, type User } from "../api/client";

interface AuthCtx {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  loginWithOtp: (email: string, password: string, otpTicket: string) => Promise<void>;
  logout: () => void;
  refresh: () => Promise<void>;
}

export const AuthContext = createContext<AuthCtx>({} as AuthCtx);

export function useAuth() {
  return useContext(AuthContext);
}

export function useAuthProvider(): AuthCtx {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = async () => {
    try {
      const me = await authApi.me();
      setUser(me);
    } catch {
      setUser(null);
    }
  };

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (token) {
      refresh().finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (email: string, password: string) => {
    const { access_token } = await authApi.login(email, password);
    localStorage.setItem("token", access_token);
    await refresh();
  };

  const loginWithOtp = async (email: string, password: string, otpTicket: string) => {
    const { access_token } = await authApi.loginWithOtp(email, password, otpTicket);
    localStorage.setItem("token", access_token);
    await refresh();
  };

  const logout = () => {
    localStorage.removeItem("token");
    setUser(null);
  };

  return { user, loading, login, loginWithOtp, logout, refresh };
}
