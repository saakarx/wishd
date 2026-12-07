import type { Money } from '../types';

// Keep in sync with backend/app/currencies.py and mobile/src/currency/data.ts
export type CurrencyInfo = { code: string; symbol: string; name: string; locale: string };

export const CURRENCIES: CurrencyInfo[] = [
  { code: 'INR', symbol: '₹', name: 'Indian Rupee', locale: 'en-IN' },
  { code: 'USD', symbol: '$', name: 'US Dollar', locale: 'en-US' },
  { code: 'GBP', symbol: '£', name: 'British Pound', locale: 'en-GB' },
  { code: 'EUR', symbol: '€', name: 'Euro', locale: 'en-IE' },
  { code: 'AUD', symbol: 'A$', name: 'Australian Dollar', locale: 'en-AU' },
  { code: 'CAD', symbol: 'C$', name: 'Canadian Dollar', locale: 'en-CA' },
  { code: 'NZD', symbol: 'NZ$', name: 'New Zealand Dollar', locale: 'en-NZ' },
  { code: 'SGD', symbol: 'S$', name: 'Singapore Dollar', locale: 'en-SG' },
  { code: 'ZAR', symbol: 'R', name: 'South African Rand', locale: 'en-ZA' },
  { code: 'PHP', symbol: '₱', name: 'Philippine Peso', locale: 'en-PH' },
  { code: 'AED', symbol: 'AED', name: 'UAE Dirham', locale: 'en-AE' },
  { code: 'CNY', symbol: '¥', name: 'Chinese Yuan', locale: 'zh-CN' },
];

export const COUNTRIES: Record<string, { name: string; currency: string }> = {
  IN: { name: 'India', currency: 'INR' }, US: { name: 'United States', currency: 'USD' },
  GB: { name: 'United Kingdom', currency: 'GBP' }, AU: { name: 'Australia', currency: 'AUD' },
  CA: { name: 'Canada', currency: 'CAD' }, NZ: { name: 'New Zealand', currency: 'NZD' },
  IE: { name: 'Ireland', currency: 'EUR' }, SG: { name: 'Singapore', currency: 'SGD' },
  ZA: { name: 'South Africa', currency: 'ZAR' }, PH: { name: 'Philippines', currency: 'PHP' },
  DE: { name: 'Germany', currency: 'EUR' }, IT: { name: 'Italy', currency: 'EUR' },
  FR: { name: 'France', currency: 'EUR' }, ES: { name: 'Spain', currency: 'EUR' },
  NL: { name: 'Netherlands', currency: 'EUR' }, PT: { name: 'Portugal', currency: 'EUR' },
  AE: { name: 'United Arab Emirates', currency: 'AED' }, CN: { name: 'China', currency: 'CNY' },
};

export const currencyInfo = (code: string) => CURRENCIES.find((c) => c.code === code) ?? CURRENCIES[1];

// Timezone is a good fallback when the browser language has no region (e.g. plain "en").
const TZ_COUNTRY: Record<string, string> = {
  'Asia/Kolkata': 'IN', 'Asia/Calcutta': 'IN', 'Asia/Dubai': 'AE', 'Asia/Shanghai': 'CN',
  'Europe/London': 'GB', 'Europe/Berlin': 'DE', 'Europe/Rome': 'IT', 'Europe/Paris': 'FR',
  'Europe/Madrid': 'ES', 'Europe/Amsterdam': 'NL', 'Europe/Lisbon': 'PT', 'Europe/Dublin': 'IE',
  'Australia/Sydney': 'AU', 'Australia/Melbourne': 'AU', 'Australia/Perth': 'AU', 'Australia/Brisbane': 'AU',
  'Pacific/Auckland': 'NZ', 'Asia/Singapore': 'SG', 'Africa/Johannesburg': 'ZA', 'Asia/Manila': 'PH',
  'America/New_York': 'US', 'America/Chicago': 'US', 'America/Denver': 'US', 'America/Los_Angeles': 'US',
  'America/Toronto': 'CA', 'America/Vancouver': 'CA',
};

export function detectCountry(): string | null {
  for (const l of navigator.languages ?? [navigator.language]) {
    const m = /[-_]([A-Za-z]{2})$/.exec(l);
    if (m && COUNTRIES[m[1].toUpperCase()]) return m[1].toUpperCase();
  }
  try {
    return TZ_COUNTRY[Intl.DateTimeFormat().resolvedOptions().timeZone] ?? null;
  } catch {
    return null;
  }
}

export const detectCurrency = (): string => COUNTRIES[detectCountry() ?? '']?.currency ?? 'USD';

export function formatMoney(amount: number, code: string): string {
  const info = currencyInfo(code);
  const whole = Math.abs(amount - Math.round(amount)) < 0.005;
  try {
    return new Intl.NumberFormat(info.locale, {
      style: 'currency', currency: info.code,
      minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: whole ? 0 : 2,
    }).format(amount);
  } catch {
    return `${info.symbol}${whole ? Math.round(amount) : amount.toFixed(2)}`;
  }
}

export function convert(amount: number, from: string, to: string, rates?: Record<string, number>): number | null {
  if (from === to) return amount;
  if (!rates || !rates[from] || !rates[to]) return null;
  return (amount / rates[from]) * rates[to];
}

export function fmtMoney(m: Money | null | undefined, to: string, rates?: Record<string, number>): string {
  if (!m) return '';
  const v = convert(m.amount, m.currency, to, rates);
  if (v === null) return formatMoney(m.amount, m.currency);
  return (m.currency === to ? '' : '≈ ') + formatMoney(v, to);
}

export function fmtTotals(totals: Record<string, number>, to: string, rates?: Record<string, number>): string {
  let sum = 0;
  for (const [c, a] of Object.entries(totals)) {
    const v = convert(a, c, to, rates);
    if (v === null) return Object.entries(totals).map(([k, x]) => formatMoney(x, k)).join(' + ');
    sum += v;
  }
  return formatMoney(sum, to);
}
