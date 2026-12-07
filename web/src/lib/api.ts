import type { Img } from '../types';

export const BASE = (import.meta.env.VITE_API_URL ?? 'http://localhost:8000').replace(/\/$/, '');
const KEY = 'wishd.tokens';

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

type Tokens = { access: string; refresh: string };
let tokens: Tokens | null = null;
try {
  tokens = JSON.parse(localStorage.getItem(KEY) ?? 'null');
} catch {
  tokens = null;
}
let refreshing: Promise<boolean> | null = null;
let lost: (() => void) | null = null;

export const hasSession = () => !!tokens?.refresh;
export const onSessionLost = (fn: (() => void) | null): void => { lost = fn; };
export function saveTokens(access: string, refresh: string) {
  tokens = { access, refresh };
  try {
    localStorage.setItem(KEY, JSON.stringify(tokens));
  } catch {
    /* private mode: stay signed in for this tab only */
  }
}
export function clearTokens() {
  tokens = null;
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}

async function doRefresh(): Promise<boolean> {
  if (!tokens?.refresh) return false;
  try {
    const res = await fetch(`${BASE}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: tokens.refresh }),
    });
    if (!res.ok) return false;
    const j = await res.json();
    saveTokens(j.access_token, j.refresh_token);
    return true;
  } catch {
    return false;
  }
}

export async function api<T = unknown>(path: string, o: { method?: string; body?: unknown; auth?: boolean } = {}): Promise<T> {
  const { method = 'GET', body, auth = true } = o;
  const call = () =>
    fetch(`${BASE}${path}`, {
      method,
      headers: {
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(auth && tokens ? { Authorization: `Bearer ${tokens.access}` } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  let res: Response;
  try {
    res = await call();
  } catch {
    throw new ApiError(0, "Can't reach the server. Check your connection.");
  }
  if (res.status === 401 && auth && tokens?.refresh) {
    refreshing = refreshing ?? doRefresh().finally(() => (refreshing = null));
    if (await refreshing) res = await call();
    else {
      clearTokens();
      lost?.();
    }
  }
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  let json: any = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    /* not json */
  }
  if (!res.ok) {
    const d = json?.detail;
    throw new ApiError(res.status, typeof d === 'string' ? d : Array.isArray(d) ? d.map((x: any) => x.msg).join(', ') : 'Something went wrong');
  }
  return json as T;
}

export async function uploadImage(file: File): Promise<Img> {
  const sig = await api<{ upload_url: string; api_key: string; timestamp: number; signature: string; folder: string }>('/uploads/sign', { method: 'POST' });
  const form = new FormData();
  form.append('file', file);
  form.append('api_key', sig.api_key);
  form.append('timestamp', String(sig.timestamp));
  form.append('signature', sig.signature);
  form.append('folder', sig.folder);
  let res: Response;
  try {
    res = await fetch(sig.upload_url, { method: 'POST', body: form });
  } catch {
    throw new ApiError(0, "Couldn't upload the photo. Check your connection.");
  }
  if (!res.ok) throw new ApiError(res.status, "Couldn't upload the photo.");
  const j = await res.json();
  return { url: j.secure_url, public_id: j.public_id };
}

/** Cloudinary on-the-fly resize; other hosts are returned unchanged. */
export function cdn(url: string, w: number, h?: number): string {
  if (!url.includes('res.cloudinary.com') || !url.includes('/upload/')) return url;
  const t = `c_fill,g_auto,f_auto,q_auto,w_${w}${h ? `,h_${h}` : ''}`;
  return url.replace('/upload/', `/upload/${t}/`);
}
