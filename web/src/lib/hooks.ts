import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import type { Board, Img, Item, LinkPreview, Money, Priority, Rates } from '../types';
import { api } from './api';
import { useAuth } from './auth';
import { fmtMoney, fmtTotals } from './currency';

export const useBoards = () => useQuery({ queryKey: ['boards'], queryFn: () => api<Board[]>('/boards') });
export const useBoard = (id: string) => useQuery({ queryKey: ['board', id], queryFn: () => api<Board>(`/boards/${id}`), enabled: !!id });
export const useBoardItems = (id: string, status: 'wishlist' | 'bought') =>
  useQuery({ queryKey: ['items', id, status], queryFn: () => api<Item[]>(`/boards/${id}/items?status=${status}`), enabled: !!id });
export const useItem = (id: string) => useQuery({ queryKey: ['item', id], queryFn: () => api<Item>(`/items/${id}`), enabled: !!id });
export const useSearch = (q: string) =>
  useQuery({ queryKey: ['search', q], queryFn: () => api<Item[]>(`/items?q=${encodeURIComponent(q)}`), enabled: q.trim().length > 0 });
export const useRates = () =>
  useQuery({ queryKey: ['rates'], queryFn: () => api<Rates>('/currency/rates', { auth: false }), staleTime: 6 * 3600_000 });

export function useMoney() {
  const { user } = useAuth();
  const { data } = useRates();
  const cur = user?.currency ?? 'USD';
  return { cur, fmt: (m: Money | null | undefined) => fmtMoney(m, cur, data?.rates), totals: (t: Record<string, number>) => fmtTotals(t, cur, data?.rates) };
}

export type ItemInput = {
  board_id: string; title: string; price: Money | null; url: string | null; description: string | null;
  images: Img[]; priority: Priority; notes: string | null;
};

function useRefresh() {
  const qc = useQueryClient();
  return () => ['boards', 'board', 'items', 'item', 'search'].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
}

export function useCreateBoard() {
  const done = useRefresh();
  return useMutation({ mutationFn: (b: { name: string; emoji?: string | null }) => api<Board>('/boards', { method: 'POST', body: b }), onSuccess: done });
}
export function usePatchBoard(id: string) {
  const done = useRefresh();
  return useMutation({
    mutationFn: (b: { name?: string; emoji?: string | null; public?: boolean; gift_mode?: boolean }) => api<Board>(`/boards/${id}`, { method: 'PATCH', body: b }),
    onSuccess: done,
  });
}
export function useDeleteBoard() {
  const done = useRefresh();
  return useMutation({ mutationFn: (id: string) => api(`/boards/${id}`, { method: 'DELETE' }), onSuccess: done });
}
export function useCreateItem() {
  const done = useRefresh();
  return useMutation({ mutationFn: (i: ItemInput) => api<Item>('/items', { method: 'POST', body: i }), onSuccess: done });
}
export function usePatchItem(id: string) {
  const done = useRefresh();
  return useMutation({ mutationFn: (i: Partial<ItemInput>) => api<Item>(`/items/${id}`, { method: 'PATCH', body: i }), onSuccess: done });
}
export function useBought() {
  const done = useRefresh();
  return useMutation({ mutationFn: (v: { id: string; bought: boolean }) => api<Item>(`/items/${v.id}/bought`, { method: 'POST', body: { bought: v.bought } }), onSuccess: done });
}
export function useDeleteItem() {
  const done = useRefresh();
  return useMutation({ mutationFn: (id: string) => api(`/items/${id}`, { method: 'DELETE' }), onSuccess: done });
}
export const fetchPreview = (url: string) => api<LinkPreview>('/links/preview', { method: 'POST', body: { url } });
