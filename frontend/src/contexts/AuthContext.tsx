
import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { AUTH_TOKEN_KEY, AUTH_USER_KEY, schedulixApi } from '../services/api';
import type { AuthUser, UserRole } from '../types';

interface AuthContextValue {
  user: AuthUser | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string, expectedRole: UserRole) => Promise<AuthUser>;
  demoLogin: (role: UserRole) => Promise<AuthUser>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  token: null,
  loading: true,
  login: async () => {
    throw new Error('AuthProvider not mounted');
  },
  demoLogin: async () => {
    throw new Error('AuthProvider not mounted');
  },
  logout: async () => {},
});

export function useAuth(): AuthContextValue {
  return useContext(AuthContext);
}

export function AuthProvider({ children }: { children: React.ReactNode }): React.ReactElement {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(AUTH_TOKEN_KEY));

  const [user, setUser] = useState<AuthUser | null>(() => {
    const raw = localStorage.getItem(AUTH_USER_KEY);
    if (!raw) return null;

    try {
      return JSON.parse(raw) as AuthUser;
    } catch {
      return null;
    }
  });

  const [loading, setLoading] = useState<boolean>(
    Boolean(localStorage.getItem(AUTH_TOKEN_KEY))
  );

  useEffect(() => {
    const storedToken = localStorage.getItem(AUTH_TOKEN_KEY);

    if (!storedToken) {
      setLoading(false);
      return;
    }

    schedulixApi
      .getMe()
      .then((freshUser) => {
        setUser(freshUser);
        localStorage.setItem(AUTH_USER_KEY, JSON.stringify(freshUser));
      })
      .catch(() => {
        localStorage.removeItem(AUTH_TOKEN_KEY);
        localStorage.removeItem(AUTH_USER_KEY);
        setToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const saveSession = useCallback((res: {
    access_token: string;
    user: AuthUser;
  }) => {
    localStorage.setItem(AUTH_TOKEN_KEY, res.access_token);
    localStorage.setItem(AUTH_USER_KEY, JSON.stringify(res.user));
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  }, []);

  const login = useCallback(async (
    email: string,
    password: string,
    expectedRole: UserRole
  ) => {
    const res = await schedulixApi.login({
      email,
      password,
      expected_role: expectedRole,
    });

    return saveSession(res);
  }, [saveSession]);

  const demoLogin = useCallback(async (role: UserRole) => {
    if (role !== 'admin' && role !== 'faculty') {
      throw new Error('Invalid demo account role.');
    }

    const res = await schedulixApi.demoLogin(role);
    return saveSession(res);
  }, [saveSession]);

  const logout = useCallback(async () => {
    try {
      if (localStorage.getItem(AUTH_TOKEN_KEY)) {
        await schedulixApi.logout();
      }
    } catch {
      // Ignore network/expiry errors on logout.
    } finally {
      localStorage.removeItem(AUTH_TOKEN_KEY);
      localStorage.removeItem(AUTH_USER_KEY);
      setToken(null);
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, token, loading, login, demoLogin, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}
