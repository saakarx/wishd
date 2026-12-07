import { useQueryClient } from '@tanstack/react-query';
import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { AuthResponse, User } from '../types';
import { api, ApiError, clearTokens, hasSession, onSessionLost, saveTokens } from './api';
import { detectCountry } from './currency';
import { useTheme } from './theme';

type Status = 'loading' | 'out' | 'in';
type Ctx = {
  status: Status;
  user: User | null;
  signInWithGoogle: (idToken: string) => Promise<void>;
  signInWithApple: (identityToken: string, name?: string | null, nonce?: string) => Promise<void>;
  signOut: () => void;
  deleteAccount: () => Promise<void>;
  updateUser: (patch: Partial<Pick<User, 'name' | 'country' | 'currency' | 'theme' | 'accent'>>) => Promise<void>;
};
const C = createContext<Ctx>(null as unknown as Ctx);
export const useAuth = () => useContext(C);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<Status>(hasSession() ? 'loading' : 'out');
  const [user, setUser] = useState<User | null>(null);
  const qc = useQueryClient();
  const theme = useTheme();

  const out = useCallback(() => {
    clearTokens();
    setUser(null);
    setStatus('out');
    qc.clear();
  }, [qc]);

  useEffect(() => {
    onSessionLost(out);
    return () => onSessionLost(null);
  }, [out]);

  useEffect(() => {
    if (!hasSession()) return;
    api<User>('/me')
      .then((u) => {
        setUser(u);
        theme.apply(u.theme, u.accent);
        setStatus('in');
      })
      .catch((e) => {
        if (e instanceof ApiError && e.status === 0) setStatus('out');
        else out();
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const finish = useCallback(
    (r: AuthResponse) => {
      saveTokens(r.access_token, r.refresh_token);
      setUser(r.user);
      theme.apply(r.user.theme, r.user.accent);
      setStatus('in');
    },
    [theme],
  );

  const v = useMemo<Ctx>(
    () => ({
      status,
      user,
      signInWithGoogle: async (id_token) => finish(await api<AuthResponse>('/auth/google', { method: 'POST', auth: false, body: { id_token, country: detectCountry() } })),
      signInWithApple: async (identity_token, name, nonce) =>
        finish(await api<AuthResponse>('/auth/apple', { method: 'POST', auth: false, body: { identity_token, name: name || null, nonce, country: detectCountry() } })),
      signOut: out,
      deleteAccount: async () => {
        await api('/me', { method: 'DELETE' });
        out();
      },
      updateUser: async (patch) => setUser(await api<User>('/me', { method: 'PATCH', body: patch })),
    }),
    [status, user, finish, out],
  );
  return <C.Provider value={v}>{children}</C.Provider>;
}
