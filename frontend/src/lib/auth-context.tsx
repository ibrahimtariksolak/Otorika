"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { api, ApiError } from "@/lib/api";
import type { User } from "@/types";

const TOKEN_KEY = "otorika_token";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  /** Token var ve /auth/me ile doğrulanmış. Menülerde bunu kullanın. */
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, fullName: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const stored = window.localStorage.getItem(TOKEN_KEY);
    if (stored) {
      // localStorage dış bir sistem; ilk render'da okunamaz (SSR'da yok,
      // lazy useState hidrasyon uyuşmazlığı yaratır). Mount'ta bir kez
      // okumak kuralın meşru saydığı "dış sistemle eşitleme".
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setToken(stored);
    } else {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!token) return;
    api
      .me(token)
      .then(setUser)
      .catch((err) => {
        // Oturumu YALNIZCA token gerçekten geçersizse kapat.
        //
        // Eskiden her hata oturumu düşürüyordu: backend bir an kapalıysa,
        // ağ koptuysa ya da CORS takıldıysa kullanıcı sebepsiz yere çıkış
        // yapmış oluyordu. 401/403 dışındaki hatalarda token'ı koruyup
        // sonraki denemeye bırakmak doğru davranış.
        const status = err instanceof ApiError ? err.status : 0;
        if (status === 401 || status === 403) {
          window.localStorage.removeItem(TOKEN_KEY);
          setToken(null);
          setUser(null);
        }
      })
      .finally(() => setLoading(false));
  }, [token]);

  async function login(email: string, password: string) {
    const { access_token } = await api.login({ email, password });
    window.localStorage.setItem(TOKEN_KEY, access_token);
    setToken(access_token);
  }

  async function register(email: string, fullName: string, password: string) {
    await api.register({ email, full_name: fullName, password });
    await login(email, password);
  }

  function logout() {
    window.localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: token !== null && user !== null,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth, AuthProvider içinde kullanılmalı");
  return ctx;
}
