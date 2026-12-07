export type Money = { amount: number; currency: string };
export type Img = { url: string; public_id?: string | null };
export type Priority = 'must' | 'want' | 'maybe';
export type ThemeMode = 'light' | 'dark' | 'system';

export type User = {
  id: string;
  name: string | null;
  email: string | null;
  avatar: string | null;
  country: string | null;
  currency: string;
  theme: ThemeMode;
  accent: string;
};

export type Board = {
  id: string;
  name: string;
  emoji: string | null;
  position: number;
  public: boolean;
  gift_mode: boolean;
  slug: string | null;
  share_url: string | null;
  item_count: number;
  bought_count: number;
  totals: Record<string, number>;
  previews: string[];
};

export type Item = {
  id: string;
  board_id: string;
  title: string;
  price: Money | null;
  url: string | null;
  store: string | null;
  description: string | null;
  images: Img[];
  priority: Priority;
  notes: string | null;
  status: 'wishlist' | 'bought';
  bought_at: string | null;
};

export type LinkPreview = {
  url: string;
  store: string | null;
  supported: boolean;
  reason: string | null;
  title: string | null;
  image: string | null;
  description: string | null;
  price: { amount: number; currency: string | null } | null;
};

export type Rates = { base: 'USD'; rates: Record<string, number>; approximate: boolean };

export type AuthResponse = { access_token: string; refresh_token: string; is_new: boolean; user: User };
