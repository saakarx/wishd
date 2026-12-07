import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import type { ThemeMode } from '../types';

export const ACCENT_PRESETS = [
  { name: 'Lime', value: '#C6F432' },
  { name: 'Violet', value: '#8B5CF6' },
  { name: 'Electric blue', value: '#3B82F6' },
  { name: 'Hot pink', value: '#FF4FA3' },
  { name: 'Orange', value: '#FF7A1A' },
  { name: 'Mint', value: '#34D399' },
];
export const DEFAULT_ACCENT = ACCENT_PRESETS[0].value;
export const isHex = (v: string) => /^#[0-9a-fA-F]{6}$/.test(v);

function onAccent(hex: string): string {
  const n = parseInt(hex.slice(1), 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.55 ? '#0B0B10' : '#FFFFFF';
}

type Ctx = { mode: ThemeMode; accent: string; setMode: (m: ThemeMode) => void; setAccent: (a: string) => void; apply: (m?: ThemeMode | null, a?: string | null) => void };
const C = createContext<Ctx>(null as unknown as Ctx);
export const useTheme = () => useContext(C);

function read<T>(k: string, d: T): T {
  try {
    const v = localStorage.getItem(k);
    return v ? (v as unknown as T) : d;
  } catch {
    return d;
  }
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [mode, setModeS] = useState<ThemeMode>(read('wishd.mode', 'system') as ThemeMode);
  const [accent, setAccentS] = useState<string>(read('wishd.accent', DEFAULT_ACCENT));
  const [sys, setSys] = useState(() => window.matchMedia('(prefers-color-scheme: dark)').matches);

  useEffect(() => {
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const f = (e: MediaQueryListEvent) => setSys(e.matches);
    mq.addEventListener('change', f);
    return () => mq.removeEventListener('change', f);
  }, []);

  const dark = mode === 'system' ? sys : mode === 'dark';
  useEffect(() => {
    const r = document.documentElement;
    r.dataset.theme = dark ? 'dark' : 'light';
    r.style.setProperty('--accent', accent);
    r.style.setProperty('--on-accent', onAccent(accent));
    r.style.setProperty('--accent-soft', `${accent}26`);
    r.style.setProperty('--accent-line', `${accent}66`);
    document.querySelector('meta[name=theme-color]')?.setAttribute('content', dark ? '#0B0B10' : '#F3F3F6');
  }, [dark, accent]);

  const v = useMemo<Ctx>(() => {
    const setMode = (m: ThemeMode) => {
      setModeS(m);
      try { localStorage.setItem('wishd.mode', m); } catch { /* ignore */ }
    };
    const setAccent = (a: string) => {
      if (!isHex(a)) return;
      setAccentS(a);
      try { localStorage.setItem('wishd.accent', a); } catch { /* ignore */ }
    };
    return { mode, accent, setMode, setAccent, apply: (m, a) => { if (m) setMode(m); if (a) setAccent(a); } };
  }, [mode, accent]);

  return <C.Provider value={v}>{children}</C.Provider>;
}
